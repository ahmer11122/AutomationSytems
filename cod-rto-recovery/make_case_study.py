#!/usr/bin/env python3
"""Build COD-RTO-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with COD RTO Recovery and embeds real screenshots.
Sources: research note 2026-12-31 + DOCUMENTATION.md. Nothing invented.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
if not TPL.exists():
    TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "COD-RTO-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1DTCfrZW7GG3cvrVfBLqbp8wm5fMK5541/view?usp=drivesdk"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="COD RTO Recovery: a WhatsApp confirmation and dispatch-gate automation case study for Pakistani online stores, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>COD RTO Recovery — Ahmer Ali</title>")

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
            'var order = ["order","e1","validate","e2","gate","e5","hot","e3","confirm","e4","wait","e6","reply","e7","courier","e8","cash","e9","ndr","e10","delivered","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { order: "Order arrived", validate: "Validating and scoring risk", gate: "Held at the dispatch gate", hot: "High risk: staff call created", confirm: "Confirmation sent on WhatsApp", wait: "Waiting for reply 1, 2 or 3", reply: "Reply handled", courier: "Released to courier", cash: "Cash-ready message sent", ndr: "Failed attempt: recovery sent", delivered: "Delivered, history recorded", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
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
<h1 class="c-title"><span>COD RTO</span> <span>Recovery</span></h1>
<p class="c-sub">Confirm on WhatsApp. Then dispatch.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>E-commerce (COD)</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","COD RTO Recovery owner dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>High risk — call before packing</b><span>2 past refusals, 3 orders in 2 hours. Held at the gate.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("store","Order arrives","Shopify or WooCommerce",0),("shield","Risk scored","History, address, value",1),
        ("package","Held at gate","Nothing packs yet",1),("msg","WhatsApp confirm","Reply 1, 2 or 3",1),
        ("truck","Dispatch released","Only when confirmed",1),("undo","Delivery recovery","Same day, in chat",1),
        ("star","Delivered","History saved, review asked",0)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A dispatch gate for cash-on-delivery stores",
 "Most Pakistani orders are paid at the door. The parcel that comes back undelivered costs courier charges both ways and ties up stock. This system confirms every COD order on WhatsApp before anything is packed — so a cancel costs nothing, and only confirmed orders travel.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>Store or customer moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Small online store, COD-heavy</dd></div>
<div><dt>Sells on</dt><dd>Shopify, WooCommerce, Instagram</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop paying courier charges on parcels nobody confirmed</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (13 nodes)","Risk scoring and message copy","Owner dashboard and UI design","Connection, launch and staff handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("store",17)}Shopify / WooCommerce</li><li>{ic("truck",17)}Courier API</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Owner dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("11:04","An order lands from an ad. No confirmation is asked.",
  "Order placed. Cash on delivery.","out","Nobody checks it is real"),
 ("17:30","Packing time. Every order goes out, confirmed or not.",
  "Parcel handed to the courier.","out","Courier charges start here"),
 ("Day 3","The rider is at the door. The phone is off, or the order is refused.",
  "Sir, I did not order this.","in","First failed attempt"),
 ("Day 6","The parcel comes back. Stock was tied up for a week.",
  "Returned to origin (RTO).","in","Charges both ways, no sale"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("Confirm first","Before packing, not after"),("Cancel free","A no before dispatch costs nothing"),
         ("Score risk","Repeat refusers get a call"),("Recover fast","Failed attempt fixed same day"),
         ("Remember","Every outcome feeds the next order")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["msg","cash","shield","undo","db"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The store was not losing sales. It was shipping unconfirmed orders.",
 "Cash on delivery means the customer commits nothing at checkout. Impulse orders, fake orders, wrong addresses and switched-off phones all look the same in the order list — and every one of them is packed and shipped at the store's cost. The leak is not demand. The leak is dispatching before anyone has said yes.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative order, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without adding admin to the store's day</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("shield","Returns are common, and the range is wide",
  "No audited national RTO rate exists, so the figures are reported as ranges: an 18–20% national-average claim, 25–35% for unoptimised Shopify and Instagram sellers, and under 15% for well-run stores (QWQER playbook). Other industry guides report 20–30% on average (dropshipping.pk) and a 25–40% baseline with roughly Rs 850 or more in direct logistics loss per returned parcel (Kliovo, platform-typical figure)."),
 ("search","The causes are known, and the first one is fixable",
  "Ranked by the same sources: unconfirmed and impulse orders first, then fake orders and repeat refusers, customers unreachable at delivery, and incomplete addresses. Around 8–10% of COD orders are reported fake, prank or impulse (QWQER). Every one of those is visible before dispatch — if the store asks."),
 ("msg","Confirmation within minutes is the highest-impact fix",
  "The playbooks agree: a WhatsApp confirmation sent within minutes of the order, a follow-up after two hours, unconfirmed orders held, and a staff call before the dispatch cut-off. A failed delivery then gets a same-day recovery message — retry tomorrow, fix the address, or cancel — instead of silently becoming a return."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Cash on delivery is the market. Confirmation is the fix.",
 "Before building, we studied how Pakistani stores actually sell and where COD parcels are lost. Every figure below is sourced and labelled; the system itself prices nothing — order totals always come from the store's own order.")}
<div class="research"><div class="rates">
<article class="rate"><h3>Paid cash on delivery</h3>
<p>Share of online buyers in Pakistan who paid cash on delivery, ahead of Easypaisa (15%), cards (7%) and bank transfer (4%).</p>
<div class="amount">60%</div>{visits(60)}
<p class="vcap">Gallup &amp; Gilani Pakistan, fieldwork 17 Nov–2 Dec 2025, n=961</p></article>
<article class="rate main"><h3>COD orders cancelled</h3>
<p>Cancellation on cash-on-delivery orders in one large retailer's first-party data, against 2.8% on prepaid — a 13x commitment gap. COD was 94.5% of its orders.</p>
<div class="amount">37.3%</div>{visits(37.3)}
<p class="vcap">OrderNation, about 170,000 orders, Jun 2025–May 2026</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Sources: Gallup &amp; Gilani Pakistan via monohausco.com; OrderNation, State of Online Shopping Pakistan 2026; QWQER RTO playbook; dropshipping.pk COD guide; Kliovo RTO statistics. Ranges are industry-reported, not audited national figures.</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner who still packs the parcels",
 "They run the store, answer the chats, print the labels and argue with the courier. Orders are not the problem. Paying to ship orders nobody confirmed is.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("store",44)}</span><h3>The store owner</h3><dl>
<div><dt>Business</dt><dd>Online store, COD-heavy</dd></div>
<div><dt>Team</dt><dd>Owner plus a small packing team</dd></div>
<div><dt>Works from</dt><dd>Phone and a packing table</dd></div>
<div><dt>Orders from</dt><dd>Shopify, Instagram, WhatsApp</dd></div>
<div><dt>Pain</dt><dd>Returned parcels, courier bills</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their week</h3>
<p>Orders arrive all day from ads and Instagram. Packing happens in one rush before the courier cut-off, so there is no time to call anyone — everything ships.</p>
<p>Three days later the returns start. A refused parcel here, a wrong address there, a phone that never answers. Each one has already cost courier charges in both directions, and the stock inside was unavailable to sell for a week.</p>
<p>Calling every customer by hand would fix much of it, but that is hours of dialling for orders that mostly confirm in one tap.</p>
<blockquote>“The parcel came back. The courier bill stayed.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Ship only confirmed orders","Catch repeat refusers before packing","Fix failed deliveries the same day","See every order's stage at a glance"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Impulse and fake orders look real","Addresses missing house numbers","Rider cannot reach the customer","Returns discovered days too late"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Order","Ships unchecked","Impulse, fake and real orders are packed together; nothing separates them.",
  "“Thanks, my order is in.”","Validates the order, scores RTO risk from history, address and value."),
 ("Confirmation","Nobody asks","The first time anyone checks intent is at the customer's door, days later.",
  "“One tap and it is confirmed.”","WhatsApp within minutes: exact amount and address, reply 1 confirm, 2 cancel, 3 fix address. Reminder after two hours."),
 ("Dispatch","Everything travels","Unconfirmed parcels leave with the confirmed ones and start costing money.",
  "“It is on its way.”","The gate releases only confirmed orders. A cancel here restocks at zero courier cost. High risk gets a staff call first."),
 ("Delivery","Silent failure","A missed attempt sits in the courier system until the parcel is sent back.",
  "“Retry tomorrow, please.”","Cash-ready message before arrival; first failed attempt gets same-day recovery options in chat."),
 ("After delivery","Nothing is learned","Refusals are forgotten, so the same number orders again next week.",
  "“Delivered. Happy to review.”","Outcome recorded against the number, review asked, second failed attempt escalated to a staff call before return."),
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
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: confirm before dispatch, recover before return, remember for next time.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the owner was the confirmation department, and there was no time.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied how Pakistani COD stores sell, why parcels return, and which fix the playbooks rank first.",
  ["COD and RTO figures","Return causes","Confirmation playbooks"]),
 ("Map","Traced every path an order can take — confirm, cancel, fix, fail, return — and marked where money leaked.",
  ["Order journey","Leak points","Reply paths 1 / 2 / 3"]),
 ("Build","Turned the map into one n8n workflow: intake, risk score, dispatch gate, reply handling, courier events.",
  ["n8n workflow, 13 nodes","Risk scoring","Dispatch gate"]),
 ("Connect","Wired it to the store, the WhatsApp number and the courier the store already uses.",
  ["Store order webhook","WhatsApp Business API","Courier status events"]),
 ("Launch","Handed over with one rule: pack only what the dashboard shows as confirmed, call only what it flags.",
  ["Owner handover","Staff call tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("0 min","Confirmation sent","The moment the order lands"),("T+2h","Reminder","If still unconfirmed"),
        ("Reply 1","Dispatch released","Packing can start"),("Reply 2","Cancelled free","Restock, no courier cost"),
        ("On the way","Cash-ready message","Exact amount, before arrival"),
        ("Attempt fails","Same-day recovery","Retry, fix address, or cancel"),
        ("Delivered","History + review","Feeds the next risk score")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the packing table.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to an order, every single time</h3>
<span class="note">Unconfirmed orders never reach the courier. A second failed attempt goes to a person before return.</span></div>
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
 '<path class="edge" data-step="e10" d="M776 462H816" marker-end="url(#ar)"/>'
 '<path class="edge dash-e" data-step="e11" d="M236 496V560"/><path class="edge dash-e" data-step="e11" d="M460 496V560"/>'
 '<path class="edge dash-e" data-step="e11" d="M684 496V560"/><path class="edge dash-e" data-step="e11" d="M908 496V560"/>'
 '<path class="edge" data-step="e12" d="M1000 594H1040" marker-end="url(#ar)"/></svg>')
flow = edges
for label, top in [("Confirm",172),("Reply",310),("Deliver",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("order",144,148,"store","Order arrives","Shopify or WooCommerce")
flow += node("validate",368,148,"shield","Validate + risk","Phone, address, history")
flow += node("gate",592,148,"package","Dispatch gate","Held until confirmed")
flow += node("confirm",816,148,"msg","WhatsApp confirm","Exact amount + address")
flow += node("wait",1040,148,"clock","Wait for reply","Reminder after 2 hours")
flow += node("hot",592,36,"phone","Staff call alert","High risk only",hot=True)
flow += ('<div class="group" data-step="reply" style="left:592px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Release dispatch</span></div>'
         '<div><b>Reply 2</b><span>Cancel + restock, free</span></div>'
         '<div><b>Reply 3</b><span>Fix address, re-confirm</span></div></div>')
flow += node("courier",144,428,"truck","Courier booked","Confirmed orders only")
flow += node("cash",368,428,"cash","Cash-ready message","Exact amount to keep ready")
flow += node("ndr",592,428,"undo","Attempt failed?","Same-day recovery in chat")
flow += node("delivered",816,428,"star","Delivered","History saved, review asked")
flow += '<span class="elabel" style="left:694px;top:118px">High risk</span>'
flow += '<span class="elabel" style="left:1142px;top:236px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:311px">Confirmed, so dispatch opens</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>orders</code><code>customers</code><code>confirmations</code><code>courier_events</code>'
         '<code>tasks</code><code>activity</code></div>')
flow += node("dash",1040,560,"chart","Owner dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from order to delivered",
 "Four lanes keep it readable: confirm, reply, deliver, and store everything the dashboard needs. Thirteen n8n nodes hold the rules — the gate, the risk score, replies 1 / 2 / 3, and courier recovery — so no step depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>COD RTO Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run an order</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. Unclear replies get a clarification question, never a guess; exact STOP opts the customer out; HUMAN hands the chat to staff.</p>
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

chat1 = ( msg("sys","Assalam o alaikum Mahnoor, thanks for your order. Please confirm before we dispatch.", "11:04", .1)
 + f'<div class="quote-card" data-d style="--d:.25s"><span>1 x Embroidered kurti · Lahore</span><b>PKR 4,299</b><span>Cash on delivery, at your door</span></div>'
 + msg("sys","Reply <b>1</b> to confirm, <b>2</b> to cancel, <b>3</b> to fix your address.", "11:04", .4)
 + f'<div class="quick" data-d style="--d:.55s"><i class="p">1 · Confirm</i><i>2 · Cancel</i><i>3 · Fix address</i></div>'
 + msg("in","1", "11:06", .75)
 + msg("sys","Confirmed, thank you. Packing now; courier today.", "11:06", .9))
chat2 = ( msg("sys","Reply <b>1</b> to confirm, <b>2</b> to cancel, <b>3</b> to fix your address.", "11:04", .1)
 + msg("in","3", "11:09", .3)
 + msg("sys","No problem. Please send your correct full address, with house number and street.", "11:09", .45)
 + msg("in","House 14, Street 5, DHA, Lahore", "11:12", .65)
 + msg("sys","Updated. Reply <b>1</b> to confirm this address.", "11:12", .8)
 + msg("in","1", "11:13", .95)
 + msg("sys","Confirmed. Dispatch released.", "11:13", 1.1))
chat3 = (stamp("Delivery day",0)
 + msg("sys","Your parcel is out for delivery today. Please keep <b>PKR 4,299</b> ready for the rider.", "9:02", .1)
 + stamp("Attempt failed",.3)
 + msg("sys","The rider could not reach you today. Reply <b>1</b> to retry tomorrow, <b>3</b> to fix your address, or <b>2</b> to cancel.", "14:20", .45)
 + msg("in","1, retry tomorrow morning", "14:26", .65)
 + msg("sys","Done. Retry tomorrow morning; we will message first.", "14:26", .8)
 + stamp("Delivered",.95)
 + msg("sys","Delivered, thank you. A quick review helps our store.", "11:40", 1.1))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The customer confirms in one tap",
 "One WhatsApp thread carries the order from checkout to the door. The amount and address shown are the store's own order details, and every reply has a clear next step. Message copy below follows the built workflow, on a sample order.")}
<div class="phones">
{phone("11:04","Your Store","Order confirmation",chat1,"Confirm before dispatch","Exact amount, one-tap reply, held until they answer.")}
{phone("11:13","Your Store","Address fix",chat2,"Fix the address, then re-confirm","A corrected address is confirmed again before anything ships.")}
{phone("14:26","Your Store","Delivery recovery",chat3,"Failed attempt, recovered same day","Retry, fix or cancel in chat — before it becomes a return.")}
</div></div>{foot("Customer screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("phone","High risk — call before packing","2 past refusals, 3 orders in 2 hours","Call"),
                    ("undo","Delivery failed — recovering","Retry requested for tomorrow morning","View order")])
intent = [
 ("flame","High risk","Past refusals, burst orders from one number, or a weak address. The order is held and a staff call is created; staff are told not to pack until confirmed.","Held + staff call"),
 ("shield","Medium risk","Some warning signs, nothing decisive. Confirmation runs as normal, with the reminder after two hours, and the reasons stay visible on the order.","Confirm + reminder"),
 ("check","Low risk","Clean address, normal value, delivered history. The confirmation message alone carries it, and a reply of 1 releases dispatch at once.","System handles it"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("Staff are interrupted only when it matters",
 "Routine confirmations run quietly. A high-risk order or a failing delivery arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>11:04</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">11:04</div><p class="date">Tuesday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>High risk and failed deliveries, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Owner dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: awaiting confirmation, high risk held, confirmed value, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How risk decides what happens</h3>
<p>Every order is scored 0–100 from signals the store can actually observe: past refused deliveries, a short or incomplete address, several orders from one number in a short window, and value well above the store average. Delivered history lowers the score. The reasons travel with the order, so staff see why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, staff learn to ignore alerts. Only high risk and a second failed attempt reach a person.</p></div>
</div></div>{foot("Owner screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every order, every stage, one screen",
 "Built to be read in seconds at the packing table: what is awaiting confirmation, what is high risk, what value is confirmed, and which tasks need a person. Screenshots below are the real dashboard, seeded with sample orders so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Owner dashboard overview with orders by stage")}</div>
<div class="shot-cap"><span><b>Overview.</b> Orders today, awaiting confirmation, high risk held, confirmed value in PKR, return rate, open tasks.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Orders by stage</b>Every open order has a visible stage, from awaiting confirmation to delivered or cancelled before dispatch.</span></li>
<li><i>2</i><span><b>Needs attention</b>High-risk held orders and failed deliveries, with the reason and the next action on the row.</span></li>
<li><i>3</i><span><b>Risk with reasons</b>Score, level and why — past refusals, burst orders, weak address — before anyone packs.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-order-held.png","Orders list with a new order held awaiting confirmation")}</div>
<div class="shot-cap"><span><b>Orders.</b> A new order held at the gate, awaiting confirmation, beside confirmed, out-for-delivery and recovering orders.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/05-ndr-recovery.png","Overview after a failed delivery attempt enters recovery")}</div>
<div class="shot-cap"><span><b>Recovery.</b> After a failed attempt the order moves to delivery-failed recovering and confirmed value updates.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="orders customers" d="M272 120H488"/>'
 '<path class="rel" data-rel="orders confirmations" d="M760 120H976"/>'
 '<path class="rel" data-rel="orders courier_events" d="M136 244V380"/>'
 '<path class="rel" data-rel="orders tasks" d="M624 244V380"/>'
 '<path class="rel" data-rel="orders activity" d="M1112 244V380"/></svg>')
model += tbl("orders","Every order, held or released",0,0,
 [("id","uuid",0),("customer_id","fk",1),("total_pkr","money",0),("payment","enum",0),("risk_score","int",0),("status","enum",0)])
model += tbl("customers","History per phone number",488,0,
 [("id","uuid",0),("phone","text",0),("delivered_count","int",0),("refused_count","int",0),("opted_out","bool",0),("since","date",0)])
model += tbl("confirmations","The 1 / 2 / 3 thread",976,0,
 [("id","uuid",0),("order_id","fk",1),("sent_at","timestamp",0),("reminder_at","timestamp",0),("reply","enum",0),("dedup_key","text",0)])
model += tbl("courier_events","Attempts, delivery, return",0,380,
 [("id","uuid",0),("order_id","fk",1),("event","enum",0),("attempt","int",0),("received_at","timestamp",0),("handled","bool",0)])
model += tbl("tasks","What staff must do",488,380,
 [("id","uuid",0),("order_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("activity","Audit trail, Activity tab only",976,380,
 [("id","uuid",0),("order_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
for text,x,y in [("belongs to",380,96),("confirmed by",868,96),("tracked by",136,312),("history scores",624,312),("logged in",1112,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every order as it happens",
 "Six linked tables sit under the workflow and feed the owner dashboard, so no order lives only in a chat thread — and refused or delivered history is ready to score the next order from the same number.")}
<div class="scroller" data-fit="1248" data-min=".62"><div class="fit-inner" style="--pz:1;width:1248px">
<div class="model">{model}</div></div></div>
<p class="note" style="margin-top:14px">Database schema design. Highlighted fields are links between tables. Hover or focus a table to trace its links.</p>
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
<div class="row-w"><span class="btn btn-primary btn-sm">Confirm on call</span><span class="btn btn-line btn-sm">Retry delivery</span><span class="btn btn-ghost btn-sm">Cancel</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}High risk</span><span class="badge badge-lime">Awaiting confirmation</span><span class="badge">Delivered</span></div>
<div class="input">{ic("search",15)}Search orders, cities, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>Awaiting confirmation {ic("clock",14)}</span><b>3</b><small>Held at the gate</small></div>
<div class="alert">{ico("phone",17,"ico ico-ink")}<div><b>High risk — call</b><span>2 past refusals. Do not pack yet.</span></div></div></div>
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
 ("Unconfirmed orders","Packed and shipped with the rest","Held at the gate until the customer replies 1"),
 ("Cancels","Discovered at the door, courier already paid","Reply 2 cancels before dispatch; restock at zero courier cost"),
 ("Wrong addresses","Found by the rider, parcel returns","Reply 3 fixes the address, then re-confirms before dispatch"),
 ("Repeat refusers","Forgotten; they order again next week","Refusal history raises the risk score and creates a staff call"),
 ("Failed delivery","Sits silently until it becomes a return","Same-day recovery in chat; second failure goes to a person"),
 ("Order visibility","Chats, memory and courier portals","One dashboard: stage, risk, value and tasks per order"),
 ("Staff time","Calling everyone, or calling no one","Only high risk and failing deliveries reach a person"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: ship everything</div><div class="a">With COD RTO Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same store, same orders, fewer parcels coming back",
 "What changes for the owner, the packing team and the customer once the gate runs underneath the work. The recorded run below shows an order held, confirmed, sent out, recovered after a failed attempt, and delivered — with the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("No parcel travels unconfirmed","The dispatch gate is the whole idea: a yes before packing is worth more than any argument at the door."),
 ("A cancel became free","Reply 2 before dispatch costs nothing and restocks instantly. The most expensive cancel is the one discovered by the rider."),
 ("Failure gets a same-day answer","A failed attempt is a message, not a return. Retry, fix or cancel happens in chat while the parcel is still nearby."),
 ("The store remembers","Delivered and refused outcomes feed the next risk score, so the system gets sharper with every order it handles."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("msg","Confirmation rate","Orders confirmed before dispatch, of all COD orders"),
 ("cash","Cancels before dispatch","Caught free at the gate, instead of at the door"),
 ("undo","Return (RTO) rate","Parcels returned, of all dispatched orders"),
 ("truck","Recovery rate","Failed attempts delivered after same-day recovery"),
 ("chart","Return cost per order","Courier charges on returns, spread over all orders")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether recovery is working once the system has run on a store's real orders for a few weeks.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the store's WhatsApp Business number and courier account, then run the gate on live orders. The same confirm-before-dispatch pattern fits any business that pays before the customer commits.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Shipping orders nobody confirmed? If your store runs on cash on delivery, this system was built for you.</p>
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
