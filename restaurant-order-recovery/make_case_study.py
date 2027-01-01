#!/usr/bin/env python3
"""Build RESTAURANT-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with Restaurant WhatsApp Order Recovery and embeds real screenshots.
Sources: automation-research-restaurant-2026-12-30.md + DOCUMENTATION.md.
Nothing invented; sample customer/menu labelled Sample.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "RESTAURANT-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1Q43r7TJfDclh3dBiW3j1ocrDO0oiisla/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="Restaurant WhatsApp Order Recovery: a WhatsApp ordering, fake-order guard and owner dashboard automation case study for restaurants, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>Restaurant WhatsApp Order Recovery — Ahmer Ali</title>")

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
            'var says = { book: "Order arrived", validate: "Checking phone, address and items", plan: "Totalling with delivery fee", confirm: "Confirmation sent on WhatsApp", wait: "Kitchen ticket printed", hot: "First-time cash order: held for a call", reply: "Guard decides the path", backfill: "Status updates to the customer", visit: "Preparing in the kitchen", outcome: "Out for delivery", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run an order"')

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
<h1 class="c-title"><span>Restaurant WhatsApp</span> <span>Order Recovery</span></h1>
<p class="c-sub">Every order written down.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Restaurants and takeaways</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","Restaurant owner dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("shield",20,"ico ico-ink")}<div><b>First-time cash order — held</b><span>One confirmation call before cooking. Nothing fake reaches the kitchen.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("msg","Order arrives","WhatsApp, structured",0),("shield","Checked vs menu","Phone, address, items, totals",1),
        ("check","Guard decides","Kitchen, hold, or ask",1),("list","Kitchen ticket","One order number everywhere",1),
        ("bell","Customer updated","Preparing, out, delivered",1),("phone","Staff called in","Only held or incomplete",1),
        ("truck","Delivered","Recorded for next time",0)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("An order system for the rush hour",
 "A small restaurant does not lose orders because the food is bad. It loses them between 6 and 9pm, when the same person is packing, taking cash and answering the rider — and the phone keeps ringing. This system takes the order properly, checks every item against the menu, holds risky cash orders for one confirmation call, and puts a clean kitchen ticket and a live dashboard in front of the owner, every single time.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Restaurant or customer moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Restaurant or takeaway</dd></div>
<div><dt>Orders on</dt><dd>WhatsApp and phone</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop losing orders at rush hour</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (10 nodes)","Fake-order guard and message copy","Owner dashboard and UI design","Connection, launch and staff handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("list",17)}Menu config</li><li>{ic("store",17)}Kitchen ticket (KOT)</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Owner dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("Fri 19:10","Three orders on the counter. The phone rings while packing.",
  "Two zinger burgers, one fries…","in","Heard once, in kitchen noise"),
 ("Fri 19:24","A WhatsApp order arrives as five short messages and a voice note.",
  "Address is in the third message.","in","Order split across the chat"),
 ("Fri 19:40","A first-time cash order is cooked, packed and sent with the rider.",
  "Nobody answers at the door.","in","Refused at the door, food wasted"),
 ("Fri 21:05","The rush ends. Nobody can say how many orders came in tonight.",
  "Chats scrolled away hours ago.","in","No record, no customer list"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Capture in writing","Even when nobody can pick up"),("Check before cooking","Menu, address, totals by system"),
         ("Guard the cash","One call for risky orders"),("One live screen","Kitchen, holds, deliveries"),
         ("Remember customers","Every order builds the record")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["msg","shield","phone","chart","db"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The rush is where orders die",
 "Ask any small restaurant owner when orders go wrong and the answer is never a quiet Tuesday. It is Friday evening, when order intake — the front door of the business — runs on one person's memory, a paper pad and a scrolling chat, exactly when the business is busiest. A missed call leaves no record at all; the customer simply orders from the place that answered.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative Friday evening, used to frame the problem. The pattern is what the research below describes.</p>
<div class="goals"><h3 class="h3">Goals, without hiring a call centre</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
insights = [
 ("clock","Peak-hour collision",
  "Between roughly 6 and 9pm the same staff pack orders, handle cash and answer riders. Every ringing phone competes with work already paid for, and a missed call leaves no order record to recover later (Kliovo; Tezzu)."),
 ("msg","Free text breaks orders",
  "Voice notes, split messages and old menu photos mean items, quantities, addresses and prices are re-typed by hand under pressure. That manual step is where wrong-item and wrong-address errors are born (Tezzu)."),
 ("shield","Cash needs a guard, and a human door",
  "With no payment before cooking, first-time and large cash-on-delivery orders carry the fake-order risk. Builders who have put WhatsApp ordering into real restaurants — including a Karachi pizza restaurant — use one confirmation call before the kitchen starts, and always leave a clear way to reach a person (Mohammad Burhanuddin)."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Research before building",
 "We studied how small restaurants actually take orders today — phone-first counters, WhatsApp chat ordering, and the published experience of builders who have put WhatsApp ordering into real restaurants. Two design rules came straight out of it: the order must arrive structured so the system does the checking and the maths, and automation must always leave a clear door to a human.")}
<div class="research"><div class="rates">
<article class="rate"><h3>The peak window</h3>
<p>The hours when phone and WhatsApp orders collide with packing, cash and riders — and when a missed call leaves nothing behind.</p>
<div class="amount">6–9pm</div>
<p class="vcap">Peak ordering window in the research below</p></article>
<article class="rate main"><h3>The guard</h3>
<p>One quick confirmation call before cooking, only for first-time or large cash orders. Regular and prepaid orders go straight through.</p>
<div class="amount">1 call</div>
<p class="vcap">Before the kitchen starts, not after</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Sources: kliovo.com (real cost of phone orders); tezzu.in (WhatsApp ordering vs phone orders; reducing order errors); mohammadburhanuddin.com (WhatsApp ordering build for a Karachi pizza restaurant). Figures and claims on those pages are their publishers'; the workflow problems are what this system is built on.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner who is every department",
 "Cook when the kitchen is short, cashier at the counter, dispatcher for the rider, and the person who answers WhatsApp — all in the same hour.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("store",44)}</span><h3>The owner-operator</h3><dl>
<div><dt>Business</dt><dd>Neighbourhood restaurant or takeaway</dd></div>
<div><dt>Team</dt><dd>Small kitchen plus a rider</dd></div>
<div><dt>Works from</dt><dd>Counter, phone and WhatsApp</dd></div>
<div><dt>Orders from</dt><dd>WhatsApp, calls, walk-ins</dd></div>
<div><dt>Pain</dt><dd>Lost, wrong and fake orders</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their Friday evening</h3>
<p>Orders arrive all evening, mostly on WhatsApp and the phone. Each one is heard once, written on a pad, and the chat moves on. Checking what is still cooking means scrolling back through threads or shouting into the kitchen.</p>
<p>Then a first-time cash order comes back refused at the door — cooked, packed and carried across town for nothing. Staff learn to distrust every new number, which slows down genuine first-time customers too.</p>
<p>Answering everything personally would help, but that is exactly what the rush makes impossible.</p>
<blockquote>“Orders should not depend on whether I heard the phone ring.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Every order captured in writing","Risky cash confirmed before cooking","One screen for the whole evening","A customer record that grows"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Orders buried in chat threads","Wrong items from half-heard calls","Fake orders refused at the door","No idea how many orders came in"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Order","Heard once, written on a pad","A wrong item or half an address is only discovered at the customer's door.",
  "“Order received, thank you.”","Takes the order structured: items, quantities, address, payment method."),
 ("Check","Re-typed by hand under pressure","Old menu prices and split messages turn into wrong totals and remakes.",
  "“Checked and totalled for you.”","Validates phone, address and every item against the menu; calculates delivery fee and total."),
 ("Guard","Suspicion of every new number","Fake cash orders are cooked first and questioned later, if at all.",
  "“One quick call, then we cook.”","First-time or large cash orders are held for one confirmation call before cooking."),
 ("Kitchen","Shouted across the counter","No single ticket, no order number — everyone is talking about a different order.",
  "“In the kitchen now.”","One clean kitchen ticket with the same order number on the confirmation and dashboard."),
 ("Delivery","Customer calls to ask where it is","No updates means more calls in the middle of the rush.",
  "“Out for delivery, keep your phone nearby.”","Accepted, preparing, out for delivery, delivered — one clear message at each step."),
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
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: capture it structured, check it, guard the cash, ticket it, update the customer.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the owner was the order system, and the rush made that impossible.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied how small restaurants take orders at rush hour, where errors are born, and how builders guard cash orders.",
  ["Rush-hour workflow","Error points","Fake-order guard"]),
 ("Map","Traced every path an order can take — kitchen, hold, needs details, delivery — and marked where orders leaked.",
  ["Order journey","Leak points","Guard paths"]),
 ("Build","Turned the map into one n8n workflow: intake, menu validation, fake-order guard, kitchen ticket, status updates.",
  ["n8n workflow, 10 nodes","Menu validation","Kitchen ticket"]),
 ("Connect","Wired it to the restaurant's WhatsApp ordering and the counter screen the owner already watches.",
  ["Order intake","WhatsApp Business API","Owner dashboard"]),
 ("Launch","Handed over with one rule: call what the dashboard holds, answer what it flags, let the rest run.",
  ["Staff handover","Hold calls","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("0 min","Order checked","Phone, address, items, totals"),("0 min","Guard decides","Kitchen, hold, or ask for details"),
        ("Before cooking","Confirmation call","First-time or large cash only"),("Kitchen","Ticket issued","One order number everywhere"),
        ("Preparing","Customer updated","One clear message per step"),
        ("Out for delivery","Rider on the way","Keep your phone nearby"),
        ("Any time","HUMAN or STOP","Person reached, or opted out exactly")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the counter.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to an order, every single time</h3>
<span class="note">Nothing half-written reaches the kitchen: an incomplete order gets the exact missing list back, with a HUMAN option.</span></div>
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
for label, top in [("Order",172),("Decide",310),("Deliver",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("book",144,148,"msg","Order arrives","WhatsApp, structured")
flow += node("validate",368,148,"shield","Validate vs menu","Phone, address, items")
flow += node("plan",592,148,"cash","Totals + delivery","Minimum, fee, free above")
flow += node("confirm",816,148,"check","Customer confirmation","Order number, total, ETA")
flow += node("wait",1040,148,"list","Kitchen ticket","Clean KOT for the kitchen")
flow += node("hot",592,36,"phone","Hold for a call","First-time or large cash",hot=True)
flow += ('<div class="group" data-step="reply" style="left:592px;top:272px;width:632px;height:96px">'
         '<div><b>Needs details</b><span>Exact missing list sent back</span></div>'
         '<div><b>Held for call</b><span>Confirmed by voice first</span></div>'
         '<div><b>Straight to kitchen</b><span>Regular or prepaid order</span></div></div>')
flow += node("backfill",144,428,"bell","Status updates","One message per step")
flow += node("visit",368,428,"store","Preparing","Kitchen working the ticket")
flow += node("outcome",592,428,"truck","Out for delivery","Then delivered, recorded")
flow += '<span class="elabel" style="left:694px;top:118px">Risky cash</span>'
flow += '<span class="elabel" style="left:1142px;top:236px">Decide</span>'
flow += '<span class="elabel" style="left:256px;top:311px">Released, so delivery opens</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>orders</code><code>order_items</code><code>customers</code><code>events</code></div>')
flow += node("dash",1040,560,"chart","Owner dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from message to delivered",
 "Four lanes keep it readable: order, decide, deliver, and store everything the dashboard needs. Ten n8n nodes hold the rules — menu validation, the fake-order guard, the kitchen ticket and status updates — so no step depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>Restaurant WhatsApp Order Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run an order</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. An unknown status is rejected, never guessed; exact STOP opts the customer out; every customer message carries a HUMAN option.</p>
</div>{foot("Workflow","08")}</section>''')

# ---------- 09 customer screens ----------
def phone(time, title, sub, chat, cap_b, cap_s):
    return (f'<figure class="phone-col"><div class="phone"><div class="screen">'
            f'<div class="status-bar"><span>{time}</span><span class="island"></span>'
            f'<span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>'
            f'<div class="chat-head">{ico("store",17)}<div><b>{title}</b><span>{sub}</span></div></div>'
            f'<div class="chat anim">{chat}</div>'
            f'<div class="composer"><span>Message</span><i>{ic("msg",14)}</i></div>'
            f'</div></div><figcaption><b>{cap_b}</b><span>{cap_s}</span></figcaption></figure>')
def msg(side, text, time, d):
    return f'<p class="msg {side}" data-d style="--d:{d}s">{text}<time>{time}</time></p>'
def stamp(text, d):
    return f'<span class="stamp" data-d style="--d:{d}s">{text}</span>'

chat1 = ( msg("in","2 chicken burgers and 1 cold drink. House 12, Street 3. Cash on delivery.","19:10",.1)
 + msg("sys","Hi Ali, order confirmed! <b>ORD-101</b><br>2 x Chicken Burger (Sample) = PKR 900<br>1 x Cold Drink 345ml (Sample) = PKR 120<br>Total: PKR 1,170 (COD). Estimated delivery: about 45 minutes. Need a person? Reply HUMAN.","19:10",.3)
 + stamp("In the kitchen",.5)
 + msg("sys","Order ORD-101 is being prepared","19:18",.65))
chat2 = ( msg("in","1 zinger burger, Flat 4, Block B. Cash.","19:24",.1)
 + msg("sys","Hi Sara, your order <b>ORD-102</b> (PKR 700, COD) is received. For first/large cash orders we make one quick confirmation call before cooking — please keep your phone nearby. Need a person? Reply HUMAN.","19:24",.3)
 + stamp("Confirmation call done",.5)
 + msg("sys","Thank you, confirmed on the call. Your order is now in the kitchen.","19:27",.65))
chat3 = (stamp("Delivery",0)
 + msg("sys","Order ORD-101 is out for delivery — please keep your phone nearby","19:41",.15)
 + msg("in","HUMAN","19:44",.35)
 + msg("sys","A staff member is replying here now. Please keep your phone nearby.","19:44",.5)
 + stamp("Delivered",.65)
 + msg("sys","Order ORD-101 is delivered. Thank you for ordering with us!","19:52",.8))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The customer always knows where the order is",
 "One WhatsApp thread carries the order from confirmation to the door. Every message carries the order number, and there is always a HUMAN door. Message copy below follows the built workflow, on a sample customer and sample menu.")}
<div class="phones">
{phone("19:18","Your Restaurant","Order confirmation",chat1,"Confirmed in seconds","Checked against the menu, totalled, ticketed — no re-typing.")}
{phone("19:27","Your Restaurant","Held, then released",chat2,"Risky cash confirmed first","One call before cooking, so fake orders cost a phone call, not a meal.")}
{phone("19:52","Your Restaurant","Delivery updates",chat3,"No need to call and ask","Preparing, out for delivery, delivered — and HUMAN any time.")}
</div></div>{foot("Customer screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("phone","On hold — call to confirm","First-time cash order, PKR 700. Before cooking.","Call"),
                    ("shield","Needs details","Order missing a full delivery address.","View")])
intent = [
 ("phone","Held for a call","First-time or large cash-on-delivery orders wait for one staff confirmation call before the kitchen starts. The alert carries the name, number, order and total, so the call takes seconds.","Staff call first"),
 ("check","Straight to kitchen","Regular customers and prepaid orders pass the guard at once: confirmation to the customer, clean ticket to the kitchen, no counter time spent.","System handles it"),
 ("shield","Needs details","An incomplete order never reaches the kitchen. The customer gets the exact missing list — address, item, quantity — and a HUMAN option, and the dashboard shows it waiting.","Customer asked, not guessed"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("Staff are interrupted only when it matters",
 "Routine orders run quietly. A held cash order or an incomplete order arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>19:24</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">19:24</div><p class="date">Friday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Held and incomplete orders, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Owner dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: orders, holds to call, kitchen, delivery, order value.</span></figcaption></figure>
<div class="intent"><h3>How the guard decides what happens</h3>
<p>Every order is checked the same way: a valid Pakistan mobile number, a full delivery address, items that exist on the menu, sane quantities, and the minimum order. Then payment decides the path — cash from a new or large order is confirmed by voice before food is cooked; everything else flows.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, staff learn to ignore alerts. Only held and incomplete orders reach a person.</p></div>
</div></div>{foot("Owner screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("The whole evening, one screen",
 "Built to be read in seconds at the counter: how many orders, what is held for a call, what is in the kitchen, what is out with the rider. Screenshots below are the real dashboard, seeded with sample orders so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Owner dashboard overview with orders by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Orders, on hold to call first, in kitchen, out for delivery, delivered, order value.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Orders by status</b>Every order has a visible stage, from needs details and on hold to delivered.</span></li>
<li><i>2</i><span><b>Needs attention</b>Held and incomplete orders first, with the reason and the next action on the row.</span></li>
<li><i>3</i><span><b>One order number</b>The same number on the kitchen ticket, the customer confirmation and the dashboard row.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-orders.png","All orders with items, statuses and totals")}</div>
<div class="shot-cap"><span><b>Orders.</b> The full evening with items, payment, status and sample labels, one hairline row per order.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("simulation-frames/02-order-held.png","First-time cash order held for a confirmation call")}</div>
<div class="shot-cap"><span><b>Order held.</b> A first-time cash order lands in Needs attention with the call alert attached, before any cooking.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/03-order-preparing.png","Order released to the kitchen and preparing")}</div>
<div class="shot-cap"><span><b>Released and preparing.</b> After the confirmation call the order moves to the kitchen and the counts update.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/04-out-for-delivery.png","Order out for delivery on the overview")}</div>
<div class="shot-cap"><span><b>Out for delivery.</b> The rider step is visible on the overview while the customer gets the same update on WhatsApp.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="orders order_items" d="M272 120H488"/>'
 '<path class="rel" data-rel="orders customers" d="M760 120H976"/>'
 '<path class="rel" data-rel="orders events" d="M136 244V380"/></svg>')
model += tbl("orders","Every order, checked and staged",0,0,
 [("id","uuid",0),("order_number","text",0),("customer_phone","text",0),("payment","enum",0),("total","int",0),("status","enum",0)])
model += tbl("order_items","What the kitchen cooks",488,0,
 [("id","uuid",0),("order_id","fk",1),("item","enum",0),("qty","int",0),("unit_price","int",0),("line_total","int",0)])
model += tbl("customers","History per phone number",976,0,
 [("id","uuid",0),("phone","text",0),("name","text",0),("orders_count","int",0),("is_first_order","bool",0),("opted_out","bool",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("order_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("menu_items","The real menu, priced once",488,380,
 [("id","uuid",0),("name","text",0),("price","int",0),("available","bool",0),("min_order","int",0),("delivery_fee","int",0)])
model += tbl("staff_alerts","What staff must do",976,380,
 [("id","uuid",0),("order_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
for text,x,y in [("contains",380,96),("placed by",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every order as it happens",
 "Linked tables sit under the workflow and feed the owner dashboard, so no order lives only in a chat thread — and customer history is ready to tell a first-time order from a regular.")}
<div class="scroller" data-fit="1248" data-min=".62"><div class="fit-inner" style="--pz:1;width:1248px">
<div class="model">{model}</div></div></div>
<p class="note" style="margin-top:14px">Database schema design. Highlighted fields are links between tables. Hover or focus a table to trace its links. Activity lives only in the Activity tab, never duplicated elsewhere.</p>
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
<div class="row-w"><span class="btn btn-primary btn-sm">Release to kitchen</span><span class="btn btn-line btn-sm">Start preparing</span><span class="btn btn-ghost btn-sm">Cancel</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("shield",12)}On hold — call</span><span class="badge badge-lime">In kitchen</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search orders, customers, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>On hold {ic("phone",14)}</span><b>2</b><small>Call before cooking</small></div>
<div class="alert">{ico("phone",17,"ico ico-ink")}<div><b>On hold — call</b><span>First-time cash order. Confirm by voice.</span></div></div></div>
</div></div>
<div class="foundations">
<div class="panel"><h3>Spacing</h3><div class="spacing">{"".join(f'<div><i style="width:{v}px;height:{v}px"></i>{v}</div>' for v in (4,8,12,16,24,32,48,64))}</div></div>
<div class="panel"><h3>Corner radius</h3><div class="radii">{"".join(f'<div><i style="border-radius:{v}px"></i>{v}</div>' for v in (8,12,20))}</div></div>
<div class="panel"><h3>Rules</h3><ul class="rules">
<li>{ic("check",15)}A hold is inverted ink, not a second accent</li>
<li>{ic("check",15)}Hairline borders first, soft depth only to lift</li>
<li>{ic("check",15)}Lime is a fill; text on white uses deep lime</li></ul></div>
</div></div>{foot("Design system","13")}</section>''')

# ---------- 14 results ----------
rows = [
 ("Rush-hour orders","Missed calls leave no record at all","Captured structured, even when nobody can pick up"),
 ("Order accuracy","Half-heard items, wrong quantities, old prices","Checked against the menu and totalled by the system"),
 ("Fake cash orders","Cooked, packed, refused at the door","Held for one confirmation call before cooking"),
 ("Incomplete orders","Half an address discovered by the rider","Exact missing list sent back; nothing guessed"),
 ("Kitchen communication","Shouted orders, no single ticket","One clean kitchen ticket, one order number"),
 ("Customer updates","Customers call to ask where it is","Preparing, out for delivery, delivered — automatically"),
 ("Owner visibility","Paper pad plus scrolling chats","One dashboard: holds, kitchen, delivery, order value"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: pad and memory</div><div class="a">With Restaurant WhatsApp Order Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same restaurant, same rush, fewer lost orders",
 "What changes for the owner, the kitchen and the customer once the system runs underneath the work. The recorded run below shows a first-time cash order held for a confirmation call, released to the kitchen, preparing, then out for delivery — with the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("Capture beats memory","An order written down structured at 7pm is worth more than a perfect memory at 9pm. Intake is the front door; it should run like a system."),
 ("Check before the kitchen","Menu, address and totals verified by the system means the kitchen only ever cooks orders that are real, complete and correctly priced."),
 ("Guard cash, welcome regulars","One call for first-time and large cash orders stops fake orders costing food, without slowing down the customers who order every week."),
 ("The restaurant remembers","Every order builds a customer record the restaurant owns — who ordered, what, and whether they are new — ready for the next rush and the next offer."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("msg","Orders captured","WhatsApp orders recorded, of all orders taken"),
 ("shield","Holds cleared","Held cash orders confirmed by call before cooking"),
 ("x","Refused at the door","Cooked orders refused on delivery"),
 ("clock","Confirmation time","From order received to customer confirmation"),
 ("chart","Repeat customers","Orders from numbers with a previous order")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether order recovery is working once the system has run on a restaurant's real menu for a few weeks.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the restaurant's WhatsApp Business number, load its real menu and delivery rules, and run the system on the live counter. The same capture-check-guard pattern fits any business that takes orders by chat.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing orders at rush hour? If your restaurant takes orders on WhatsApp, this system was built for you.</p>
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
