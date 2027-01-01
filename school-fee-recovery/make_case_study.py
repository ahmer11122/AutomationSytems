#!/usr/bin/env python3
"""Build SCHOOL-FEE-CASE-STUDY.html on Mike's template.

Keeps the template's head/CSS/fonts/logo/JS and section structure exactly;
replaces all content with School Fee Recovery and embeds real screenshots.
Research figures are vendor-reported and labelled as such, never our
results. Sample students labelled Sample; every fee amount comes from
the school, and a missing amount holds the voucher. Drive video link inserted.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "SCHOOL-FEE-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/11AqReZcoBaZsScjCZSNbttxayy6t2EcW/view?usp=sharing"

tpl = TPL.read_text()
head = tpl[: tpl.index("</style>")]
head = head.replace(
    'content="House Cleaning Revenue Recovery: a UX and automation case study by Ahmer Ali."',
    'content="School Fee Recovery: a fee voucher, reminder ladder and payment verification automation case study for Pakistani private schools and academies, by Ahmer Ali."')
head = head.replace("<title>House Cleaning Revenue Recovery</title>",
                    "<title>School Fee Recovery — Ahmer Ali</title>")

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
            'var order = ["voucher","e1","validate","e2","amount","e3","message","e4","alert","e5","waiting","e6","reply","e7","reminder","e8","verify","e9","payment","e10","receipt","e11","db","e12","dash"];', js, flags=re.S)
js = re.sub(r'var says = \{.*?\};',
            'var says = { voucher: "Fee voucher arrived from the school", validate: "Validating number and scoring priority", amount: "Amount check: every line set by the school", message: "Voucher sent with full breakdown", alert: "Office alerted: arrears voucher", waiting: "Waiting on the parent, reminders scheduled", reply: "Reply handled: 1, 2, 3 or HUMAN", reminder: "Reminder ladder: D-3, due day, D+3, D+10", verify: "Paid claim: office verifies the money", payment: "Office records the payment", receipt: "Receipt sent with balance left", db: "Saved to the database", dash: "Dashboard updated" };', js, flags=re.S)
js = re.sub(r'/\* Dashboard: simulate an enquiry \*/.*?/\* Data model', '/* Data model', js, flags=re.S)
js = js.replace('"Run an enquiry"', '"Run a voucher"')
js = js.replace('/* Workflow: run one enquiry through */', '/* Workflow: run one voucher through */')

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
<h1 class="c-title"><span>School Fee</span> <span>Recovery</span></h1>
<p class="c-sub">Clear vouchers. Verified receipts.</p>
<svg class="c-scribble" viewBox="0 0 392 26" fill="none" aria-hidden="true"><path d="M4 19C92 10 232 6 386 14M70 9c70-5 140-6 205-2M128 22c70-6 150-8 232-2" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>
<a class="video-cta c-video" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",15)}Watch the system run</a>
<dl class="c-meta"><div class="lead"><dt>Designed and built by</dt><dd>Ahmer Ali</dd></div>
<div><dt>Industry</dt><dd>Private schools and academies</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Platform</dt><dd>n8n automation</dd></div></dl>
<div class="c-dots"></div>
<div class="c-stage"><div class="shot">{img("screenshots/dashboard-desktop.png","School Fee Recovery office dashboard, overview")}</div></div>
<div class="cursor c-cursor"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5 20.5 10l-7.2 2.3L11 19.5z" stroke-linejoin="round"/></svg><b>Ahmer Ali</b></div>
<div class="c-alert alert">{ico("flame",20,"ico ico-ink")}<div><b>Arrears voucher — watch for payment</b><span>Ahmed Raza (Sample), Class 6-A. Rs 11,000 total, arrears Rs 3,000, score 80.</span></div></div>
</div></section>''')

# ---------- 02 overview ----------
pipe = [("book","Voucher ready","School sets every fee amount",0),("zap","Validated + scored","Arrears and due date set priority",1),
        ("msg","Voucher sent","Breakdown, total, payment options",1),("check","Reply 1, 2 or 3","Paid, need time, wrong amount",1),
        ("bell","Reminder ladder","D-3, due day, D+3, D+10",1),("shield","Office verifies","Money never auto-confirmed",1),
        ("receipt","Receipt + balance","Arrears carry to next voucher",1)]
pipe_html = "".join(f'<li>{ico(i,28,"ico sys" if s else "ico human")}<b>{b}</b><span>{t}</span></li>' for i,b,t,s in pipe)
S.append(f'''<section class="board" id="overview"><div class="wrap">
{head_block("A recovery system for the fee that sits unpaid past the challan date",
 "The voucher goes home in a school bag, the due date passes quietly, and the office starts chasing parents one phone call at a time — while payments arrive as cash, bank transfers, JazzCash and Easypaisa that nobody reconciles in one place. This system sends one clear WhatsApp voucher per student: every fee line the school set, sibling discount, previous balance carried forward, total, due date, and the payment options the school itself configured. Five easy replies follow: 1 paid, 2 need time, 3 amount looks wrong, HUMAN, STOP. A reminder ladder keeps gentle pressure on unpaid fees, and money is never confirmed by a reply — the office verifies first, then the receipt goes out with the balance left.")}
<ul class="pipe">{pipe_html}</ul>
<div class="legend"><span><i style="background:var(--lime)"></i>Handled by the system</span><span><i style="background:var(--white);border:1px solid var(--line-2)"></i>School or parent moment</span></div>
<div class="cols3">
<div><h3 class="h3">Project</h3><dl class="facts">
<div><dt>Client type</dt><dd>Pakistani private school or academy</dd></div>
<div><dt>Works on</dt><dd>Fee vouchers, reminders, parent replies, receipts</dd></div>
<div><dt>Market</dt><dd>Pakistan</dd></div>
<div><dt>Goal</dt><dd>Stop losing fees to silence and scattered records</dd></div></dl></div>
<div><h3 class="h3">Responsibilities</h3>
<div class="person"><span class="mono-av">AA</span><b>Ahmer Ali</b></div>
{ticks(["Business research and workflow mapping","System build in n8n (16 nodes, 4 webhooks)","Priority scoring and message copy","Office dashboard and UI design","Connection, launch and office handover"])}</div>
<div><h3 class="h3">Tools</h3><ul class="tools">
<li>{ic("zap",17)}n8n</li><li>{ic("msg",17)}WhatsApp Business API</li>
<li>{ic("cash",17)}JazzCash / Easypaisa / bank / cash</li><li>{ic("shield",17)}Payment verification</li>
<li>{ic("db",17)}Database</li><li>{ic("chart",17)}Office dashboard</li></ul></div>
</div></div>{foot("Overview","02")}</section>''')

# ---------- 03 problem ----------
moments = [
 ("1st of month","Fee challans are printed and sent home in school bags. Some never reach a parent; the ones that do show a total with no breakdown.",
  "Fee challan for this month is in the bag.","out","Voucher unseen, unexplained"),
 ("10th, due date","The due date passes. The office has no single list of who has paid — cash at the counter, bank slips, JazzCash and Easypaisa screenshots in different chats.",
  "I paid by JazzCash last week, did you not get it?","in","Payments scattered, unreconciled"),
 ("15th","The clerk starts calling parents from an Excel sheet. Some numbers are wrong, some parents say they already paid, and every call takes minutes the office does not have.",
  "Nobody told us the transport fee changed.","in","Chasing by phone, disputes rising"),
 ("Month end","Salaries are due and a slice of the month’s fees is still trapped in unpaid vouchers. Arrears are copied by hand into next month’s challans — when they are remembered at all.",
  "We will clear it next month, inshaAllah.","in","Cash trapped, arrears lost"),
]
mom_html = ""
for time, where, bubble, side, status in moments:
    mom_html += (f'<div class="moment"><time>{time}</time><i></i><div class="box">'
                 f'<p class="where">{where}</p><p class="bubble{" out" if side=="out" else ""}">{bubble}</p>'
                 f'<p class="status">{ic("x",15)}{status}</p></div></div>')
goals = [("See the full breakdown","Every fee line, discount and previous balance in one message"),
         ("Pay the way parents already pay","JazzCash, Easypaisa, bank or cash — only options the school sets"),
         ("Reminders without phone calls","D-3, due day, D+3, D+10, stopping the moment they should"),
         ("Never confirm money on a reply","“Paid” means verify first; receipt only after the office records it"),
         ("Arrears that cannot be forgotten","Balance left carries into the next voucher automatically")]
goals_html = "".join(f"<li>{ico(i,18)}<span><b>{b}</b>{t}</span></li>" for i,(b,t) in zip(
    ["list","cash","bell","shield","undo"], goals))
S.append(f'''<section class="board mist" id="problem"><div class="wrap">
{head_block("The school was not short of students. It was short of fees collected on time.",
 "Fee recovery leaks at every step: the challan never reaches the parent, the total is not explained, the payment lands in one of four channels nobody reconciles, and the follow-up depends on a clerk with a phone and an Excel sheet. Each leak looks small — one unseen challan, one unmatched JazzCash payment, one arrears line forgotten — until salaries are due and the money is still sitting in unpaid vouchers.")}
<div class="day">{mom_html}</div>
<p class="note" style="margin-top:16px">An illustrative month, used to frame the problem. The pattern is what the research below measures.</p>
<div class="goals"><h3 class="h3">Goals, without adding office staff</h3><ul>{goals_html}</ul></div>
</div>{foot("The problem","03")}</section>''')

# ---------- 04 research ----------
def visits(pct):
    on = round(52 * pct / 100)
    return '<div class="visits" aria-hidden="true">' + "".join(
        f'<i class="{"on" if k < on else ""}"></i>' for k in range(52)) + "</div>"
insights = [
 ("cash","The money arrives four ways, and reconciles nowhere",
  "DIGIS describes the daily reality in Pakistani schools: manual challans, fragmented payment channels — cash, bank, JazzCash, Easypaisa — and Excel tracking, with a claimed quarterly defaulter rate around 25%. When a parent says “I paid”, the office has to hunt through four places to believe them. That is why this system records the channel on every office-verified payment, and why a parent reply alone never confirms money."),
 ("bell","Most late fees are friction, not refusal",
  "TaleemSuite’s interviews with schools in Punjab and Sindh put over 60% of late payments down to operational friction: the challan not seen, the amount not understood, no easy way to pay or ask for time. Their reported 42-day average recovery cycle, with recovery chance dropping by more than half beyond 60 days, is the case for early, gentle reminders — before the fee goes stale, not after. Published WhatsApp fee-reminder practice (WA.Expert in India; Kliovo Edu in Pakistan) follows the same shape: remind before the due date, on the day, and in steps after it."),
 ("pause","Pressure works only when it can stop",
  "A reminder that keeps arriving after payment, during a genuine amount dispute, or after a parent has opted out destroys the trust the school needs for next month’s fee. Kliovo Edu and RollCall both document the controls that keep fee messaging welcome: partial payments with a clear outstanding balance, arrears carried into the next voucher, sibling discount, and a late fine that is configurable, off by default, and waivable by the owner. This system builds those controls in as rules, not settings someone must remember."),
]
ins_html = "".join(f"<li>{ico(i,20)}<div><h3 class=\"h3\">{b}</h3><p>{t}</p></div></li>" for i,b,t in insights)
S.append(f'''<section class="board" id="research"><div class="wrap">
{head_block("Vendor-reported numbers, labelled as exactly that",
 "Before building, we studied how Pakistani private schools actually collect fees and where the money gets stuck. The figures below are vendor-reported by the companies named, from their own published material — they are not Ahmer Ali results, and no recovery claim is made for this system from them. In the live system the school sets every fee amount itself; a missing amount holds the voucher, and no amount is ever invented.")}
<div class="research"><div class="rates">
<article class="rate main"><h3>Fees unpaid past the due date</h3>
<p>TaleemSuite’s 2026 guide reports an average private school or coaching academy default rate of 12–22% of fees still unpaid past the challan due date, with 15.4% average arrears past the 10th. Vendor-reported figures, not our results.</p>
<div class="amount">12–22%</div>{visits(22)}
<p class="vcap">Vendor-reported range (TaleemSuite, 2026). Dots show the top of the reported range. Source below.</p></article>
<article class="rate"><h3>Cash trapped each month</h3>
<p>The same guide reports over Rs 180,000 trapped monthly for a 400-student school at Rs 3,000 tuition — money the school has earned but cannot use for salaries — alongside Rs 10,000–18,000 a month spent on SMS packages parents skim. Vendor-reported, not our claim.</p>
<div class="amount">Rs 180k+</div>{visits(40)}
<p class="vcap">Vendor-reported monthly trapped fees at that school size (TaleemSuite, 2026). Source below.</p></article>
</div><div><ul class="insights">{ins_html}</ul>
<p class="sources src">Research sources (vendor-reported figures labelled as such): TaleemSuite, 2026 fee-defaulter guide (taleemsuite.com); DIGIS, Pakistani schools fee defaulters (digis.pk); WA.Expert, WhatsApp fee reminders, India (wa.expert) — vendor-reported on-time payment 38–42% to 78–84% and overdue accounts −44% are their benchmarks, not our claim; Kliovo Edu fee features (kliovo.com); RollCall school fee management (rollcall.danixsoft.com). Open-source reference: Fedena school management, Apache 2.0 (github.com/projectfedena/fedena).</p>
</div></div></div>{foot("Market research","04")}</section>''')

# ---------- 05 persona ----------
S.append(f'''<section class="board mist" id="persona"><div class="wrap">
{head_block("Designed for the owner whose office is one clerk and a register",
 "They run admissions, teachers, transport and parents — and at month end they discover how much of the fee actually arrived. Fee chasing is not a department; it is whoever can be spared to make calls, working from a sheet that is already out of date.")}
<div class="persona">
<div class="panel who"><span class="avatar">{ic("book",44)}</span><h3>The school owner</h3><dl>
<div><dt>Business</dt><dd>Private school or academy</dd></div>
<div><dt>Team</dt><dd>Owner/principal, one office clerk</dd></div>
<div><dt>Works from</dt><dd>The school office, between parents</dd></div>
<div><dt>Income from</dt><dd>Monthly fees, collected on time</dd></div>
<div><dt>Pain</dt><dd>Unpaid vouchers, unreconciled payments</dd></div></dl>
<p class="note" style="margin-top:16px">A proto-persona built from research, not a real individual.</p></div>
<div class="panel story"><h3 class="h3">Their month</h3>
<p>Challans go out at the start of the month and the first payments trickle in — cash at the counter, a bank slip, JazzCash and Easypaisa screenshots forwarded on WhatsApp. Each one has to be matched to a student by hand, and the Excel sheet is only as true as the last person who updated it.</p>
<p>After the due date the calls begin. Some parents genuinely need time and would say so if asked kindly; some dispute an amount nobody explained; some already paid and are annoyed to be chased. Every call is a small negotiation the office was never staffed to run hundreds of times.</p>
<p>By month end, arrears are copied into next month’s challans from memory and goodwill. Whatever is missed is simply lost, and the same chase starts again.</p>
<blockquote>“We will clear it next month, inshaAllah.”</blockquote></div>
<div class="wants"><div class="panel"><h3 class="h3">Goals</h3>
{ticks(["Fees in before salaries are due","One true list of who has paid","Parents who ask for time early","Arrears that carry themselves"])}</div>
<div class="panel"><h3 class="h3">Frustrations</h3>
{ticks(["Challans lost in school bags","Payments scattered over four channels","Chasing parents who already paid","Excel sheets nobody trusts"], off=True)}</div></div>
</div></div>{foot("Persona","05")}</section>''')

# ---------- 06 journey ----------
stages = [
 ("Voucher","A total with no breakdown","The challan shows one number. Transport, exam fee, discount and last month’s balance are invisible, so the amount itself becomes the argument.",
  "“Now I can see every line.”","One WhatsApp voucher: each fee line, sibling discount, arrears carried, total, due date, payment options the school set."),
 ("Reminder","Silence, then phone calls","Nothing until the due date is long past, then a clerk calls parent by parent from a sheet that may already be wrong.",
  "“Thanks, paying today.”","A ladder at D-3, due day, D+3 and D+10 — suppressed when paid, opted out, already sent, or paused by a dispute."),
 ("Parent reply","Every answer is a phone call","Paid, need time, wrong amount — each one needs a conversation, and the outcome lives in the clerk’s memory.",
  "“Reply 2, I need time.”","Reply 1 paid, 2 installment request, 3 wrong amount, HUMAN for the office, STOP to opt out. Unclear replies are clarified, never guessed."),
 ("Verification","“I paid” taken on trust","Payments are marked from screenshots and memory; receipts go out, or do not, with no single record behind them.",
  "“Receipt received, shukriya.”","A paid claim raises an office verification task only. The receipt is sent after the office checks the money and records amount and channel."),
 ("Balance","Arrears copied by hand","Part payments and leftover balances are remembered, mis-copied or quietly dropped when next month’s challans are made.",
  "“Balance is clear, plan agreed.”","Balance left is stated on the receipt and carries into the next voucher; installment splits go to the office for approval."),
]
labels = ["Stage","Before: the leak","Parent, with the system","The system does","Experience"]
j = '<div class="journey"><div class="j-col j-labels" style="grid-column:1">' + "".join(f"<div>{l}</div>" for l in labels) + "</div>"
for col, (name, leak_b, leak, feels, does) in enumerate(stages, start=2):
    j += (f'<div class="j-col" style="grid-column:{col}"><div class="j-stage">{ic("check",17)}{name}</div>'
          f'<div class="j-before"><span class="k">Before</span><b>{leak_b}</b>{leak}</div>'
          f'<div class="j-feels"><span class="k">Parent feels</span>{feels}</div>'
          f'<div class="j-after"><span class="k">The system does</span>{does}</div>'
          f'<div class="j-curve"></div></div>')
curve = ('<div class="curve"><svg viewBox="0 0 1000 124" preserveAspectRatio="none" role="img" '
 'aria-label="Qualitative experience curve: low and falling before, higher with the system">'
 '<polyline points="100,62 300,76 500,100 700,88 900,94" fill="none" stroke="#9AA59C" stroke-width="2" stroke-dasharray="6 6" vector-effect="non-scaling-stroke"/>'
 '<polyline points="100,34 300,24 500,40 700,28 900,12" fill="none" stroke="#A5D300" stroke-width="4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>')
j += curve + "</div>"
S.append(f'''<section class="board" id="journey"><div class="wrap">
{head_block("Five stages, and a leak in every one",
 "The journey map puts each pain point next to the moment it happens, then gives the system a single job at that moment: explain the amount, remind gently, make replying easy, verify before receipting, and never lose a balance.")}
{j}
<div class="j-foot"><span><b>Across every stage:</b> the truth about who paid lived in four channels and one memory.</span>
<span>Curve is qualitative. Solid: with the system. Dashed: before.</span></div>
</div>{foot("Journey map","06")}</section>''')

# ---------- 07 process ----------
phases = [
 ("Research","Studied how fees actually get stuck — unseen challans, unexplained totals, four payment channels, Excel reconciliation — using vendor-reported figures labelled as such.",
  ["Fee-defaulter research","Reminder-ladder practice","Open-source school systems"]),
 ("Map","Traced every path a voucher can take, and marked where fees, trust and arrears leaked.",
  ["Voucher journey","Reply paths 1 / 2 / 3","Verification rule"]),
 ("Build","Turned the map into one n8n workflow across four webhooks: voucher, reminder, parent reply and office payment.",
  ["n8n workflow, 16 nodes","Priority scoring","Reminder suppression rules"]),
 ("Connect","Wired it to the school’s messaging number and the fee flow the office already runs.",
  ["Voucher intake","WhatsApp Business API","Office dashboard"]),
 ("Launch","Handed over with one rule: verify what the dashboard flags, fix what it holds, let the rest run.",
  ["Office handover","Verification tasks","Dashboard running"]),
]
ph_html = "".join(f'<li><div class="dot">{ico(i,20)}</div><h3 class="h3">{b}</h3><p>{t}</p><ul>'
                  + "".join(f"<li>{x}</li>" for x in xs) + "</ul></li>"
                  for i,(b,t,xs) in zip(["search","pin","zap","msg","check"], phases))
rail = [("Voucher ready","Voucher sent","Breakdown, total, options, replies"),
        ("Same minute","Office alerted","Hot, warm or standard, with reasons"),
        ("D-3 to D+10","Reminder ladder","Each step suppressed when it should be"),
        ("Parent replies","Claim or request filed","Paid claim, installment, dispute"),
        ("Amount disputed","Reminders paused","Urgent office task, same-day recheck"),
        ("Office verifies","Payment recorded","Amount and channel, full or partial"),
        ("Receipt","Balance stated","Arrears carry to the next voucher")]
rail_html = "".join(f"<li><time>{t}</time><i></i><b>{b}</b><span>{s}</span></li>" for t,b,s in rail)
S.append(f'''<section class="board mist" id="process"><div class="wrap">
{head_block("Built inside the business first, then in software",
 "Five phases took the project from research notes to a running system with a clear handover rule for the office.")}
<ol class="phases" style="list-style:none">{ph_html}</ol>
<div class="timing"><div class="timing-head"><h3 class="h3">What happens to a voucher, every single time</h3>
<span class="note">A missing fee amount holds the voucher and raises an office task — no amount is guessed. A parent replying “paid” never confirms money; the receipt follows office verification only.</span></div>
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
for label, top in [("Voucher",172),("Reply",310),("Payment",452),("Store",584)]:
    flow += f'<span class="lane" style="top:{top}px">{label}</span>'
for top in (246,394,530):
    flow += f'<div class="rule" style="top:{top}px"></div>'
flow += node("voucher",144,148,"book","Voucher intake","School sets every amount")
flow += node("validate",368,148,"zap","Validate + score","Number, arrears, due date")
flow += node("amount",592,148,"cash","Amount check","Missing amount holds voucher")
flow += node("message",816,148,"msg","Voucher message","Breakdown, total, options")
flow += node("alert",1040,148,"flame","Office alert","Hot, warm or standard",hot=True)
flow += node("waiting",1040,272,"clock","Waiting payment","Reminder ladder scheduled")
flow += ('<div class="group" data-step="reply" style="left:144px;top:272px;width:632px;height:96px">'
         '<div><b>Reply 1</b><span>Paid claim, office verifies</span></div>'
         '<div><b>Reply 2</b><span>Installment request, office approves</span></div>'
         '<div><b>Reply 3</b><span>Wrong amount, reminders paused</span></div></div>')
flow += node("reminder",144,428,"bell","Reminder ladder","D-3, due day, D+3, D+10")
flow += node("verify",368,428,"shield","Verify payment","Cash, bank, JazzCash, Easypaisa")
flow += node("payment",592,428,"cash","Record payment","Office only, full or partial")
flow += node("receipt",816,428,"receipt","Receipt + balance","Arrears carry forward")
flow += '<span class="elabel" style="left:1142px;top:236px">Sent</span>'
flow += '<span class="elabel" style="left:790px;top:296px">Reply</span>'
flow += '<span class="elabel" style="left:256px;top:403px">After reply</span>'
flow += (f'<div class="dbar" data-step="db" style="left:144px;top:560px;width:856px;height:68px">{ic("db",18)}<b>Database</b>'
         '<code>vouchers</code><code>office_tasks</code><code>events</code><code>receipts</code><code>students</code><code>parents</code></div>')
flow += node("dash",1040,560,"chart","Office dashboard","Reads from it")
S.append(f'''<section class="board" id="workflow"><div class="wrap">
{head_block("One workflow, from voucher to verified receipt",
 "Four lanes keep it readable: voucher, reply, payment, and store everything the dashboard needs. Sixteen n8n nodes across four webhooks — school-voucher, school-reminder, school-parent-reply and school-payment — hold the rules, so no voucher, reminder or receipt depends on memory.")}
<div class="canvas-shell"><div class="canvas-bar"><b>School Fee Recovery workflow</b>
<div style="display:flex;align-items:center;gap:14px"><span class="note" id="flowStatus" aria-live="polite"></span>
<button type="button" class="btn btn-primary btn-sm no-print" id="runFlow">{ic("play",14)}<span>Run a voucher</span></button></div></div>
<div class="scroller" data-fit="1246" data-min=".62"><div class="fit-inner" style="--pz:1;width:1246px"><div class="flow">{flow}</div></div></div></div>
<p class="note" style="margin-top:14px">Workflow diagram of the built system. HUMAN hands the chat to the office; a complaint alerts the school owner and pauses reminders; exact STOP opts the parent out; an unclear reply gets a clarification question, never a guessed payment. Reminder copy never threatens the child, and the D+10 step raises an office call task instead of stronger words.</p>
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

chat1 = ( msg("sys","Assalamualaikum Muhammad Raza, Sample City School fee voucher for Ahmed Raza (Class 6-A), January 2027:<br>- Tuition fee: Rs 6,500<br>- Transport: Rs 2,000<br>- Sibling discount: -Rs 500<br>- Previous balance carried forward: Rs 3,000<br>Total payable: Rs 11,000. Due date: 2027-01-04.", "09:12", .1)
 + msg("sys","Pay by: JazzCash 0300-1234567 | Easypaisa 0345-7654321 | Cash at school office.", "09:12", .3)
 + f'<div class="quick" data-d style="--d:.45s"><i class="p">1 · Paid</i><i>2 · Need time</i><i>3 · Wrong amount</i></div>'
 + msg("sys","Reply <b>1</b> if paid, <b>2</b> if you need time (installment request), <b>3</b> if the amount looks wrong, HUMAN to talk to the school office, or STOP to opt out.", "09:12", .6))
chat2 = ( stamp("3 days before due date",.1)
 + msg("sys","Assalamualaikum, a gentle reminder from Sample City School: fee for Ahmed Raza (Class 6-A) is due in 3 days. Balance payable: Rs 11,000, due date 2027-01-04.<br>Pay by: JazzCash 0300-1234567 | Easypaisa 0345-7654321 | Cash at school office.", "10:00", .3)
 + msg("in","1", "10:24", .45)
 + msg("sys","Shukriya. The school office will verify your payment against its records and send your receipt once it is confirmed. If you paid by JazzCash, Easypaisa or bank, please share the transaction ID here to help the office match it.", "10:24", .6))
chat3 = ( msg("sys","Receipt RCPT-201: Sample City School received Rs 5,000 by Cash at school office for Ahmed Raza (Class 6-A). Balance left: Rs 6,000. This balance will carry forward to the next voucher if it is not paid before then.", "11:05", .1)
 + msg("in","2", "11:20", .3)
 + msg("sys","No problem, the school office has your installment request (Rs 3,000 + Rs 3,000) and will confirm the plan and dates with you. Please wait for office confirmation before paying the first part.", "11:20", .45))
S.append(f'''<section class="board mist" id="customer"><div class="wrap">
{head_block("The parent answers in one reply",
 "One message thread carries the parent from voucher to receipt. Every message explains its own reply options, and there is always a HUMAN door. Message copy below follows the built workflow and the recorded run, on a sample student.")}
<div class="phones">
{phone("09:12","Sample City School","Fee voucher",chat1,"Every line explained","Tuition, transport, sibling discount and arrears — total in writing, options the school set.")}
{phone("10:00","Sample City School","Reminder, then paid claim",chat2,"“Paid” means verify first","Reply 1 raises an office verification task. No receipt, no confirmed money, until the office checks.")}
{phone("11:05","Sample City School","Receipt, then installment",chat3,"Balance always stated","Rs 5,000 recorded by the office, Rs 6,000 left, and a Rs 3,000 + Rs 3,000 plan for office approval.")}
</div></div>{foot("Parent screens","09")}</section>''')

# ---------- 10 owner ----------
lock_alerts = "".join(
    f'<div class="alert">{ico(i,17,"ico ico-ink")}<div><b>{b}</b><span>{s}</span>'
    f'<span class="acts"><span class="btn btn-primary btn-sm">{a}</span></span></div></div>'
    for i,b,s,a in [("shield","Verify payment claim","Ahmed Raza (Sample), Class 6-A. Parent says Rs 5,000 paid by cash. Receipt only after verification.","Verify"),
                    ("pause","Amount dispute — reminders paused","Fatima Noor (Sample), Class 4-B. Parent says the amount is wrong. Recheck the voucher today.","Review")])
intent = [
 ("flame","Hot","Arrears carried into the voucher, a larger balance, or a due date within days. These are watched first, because last month’s unpaid fee is the one most likely to go stale — the dashboard puts them at the top with a task.","Watch, then call"),
 ("bell","Warm","A real balance with nothing carried over. The voucher and reminder ladder run as normal, and the office sees the score and its reasons on the row.","Voucher sent, monitored"),
 ("check","Standard","Small, early vouchers — and any voucher the school has not fully priced. A missing fee amount holds the voucher and raises a task instead of sending a number nobody set.","Held until priced"),
]
intent_html = "".join(f'<li>{ico(i,18)}<div><b>{b}</b><p>{t}</p><span class="badge badge-lime">{badge}</span></div></li>'
                      for i,b,t,badge in intent)
S.append(f'''<section class="board" id="owner"><div class="wrap">
{head_block("The office is interrupted only when it matters",
 "Routine vouchers, reminders and receipts run quietly. A paid claim to verify, an amount dispute or a fee ten days overdue arrives as one clear task with the next action attached.")}
<div class="owner">
<figure class="phone-col"><div class="phone"><div class="screen lock">
<div class="status-bar"><span>10:24</span><span class="island"></span><span class="sig">{ic("chart",13)}{ic("zap",13)}</span></div>
<div class="clock">10:24</div><p class="date">Thursday</p>
<div class="stack">{lock_alerts}</div></div></div>
<figcaption><b>Only real tasks alert</b><span>Verifications and disputes, nothing routine.</span></figcaption></figure>
<figure class="phone-col"><div class="phone-shot">{img("screenshots/dashboard-mobile.png","Office dashboard on mobile")}</div>
<figcaption><b>The dashboard, on a phone</b><span>Real screenshot: awaiting payment, collected, overdue, paid claims to verify, disputes paused, open tasks.</span></figcaption></figure>
<div class="intent"><h3>How priority decides what happens</h3>
<p>Every voucher is scored from signals the school can actually observe: arrears carried in, the balance size, and how close the due date is. The score and its reasons travel with the voucher, so the office sees why, not just a number.</p>
<ul>{intent_html}</ul>
<p class="note">Design rule: if everything is urgent, the office learns to ignore alerts. Only disputes, complaints and ten-day overdue fees reach a person at once; the rest wait as tasks.</p></div>
</div></div>{foot("Office screens","10")}</section>''')

# ---------- 11 dashboard ----------
S.append(f'''<section class="board mist" id="dashboard"><div class="wrap">
{head_block("Every student, every balance, one screen",
 "Built to be read in seconds between parents at the counter: awaiting payment and outstanding amount, collected, overdue, paid claims to verify, disputes paused, and open tasks. Screenshots below are the real dashboard, seeded with sample students so every stage is visible.")}
<div class="dash-actions"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the system run</a></div>
<div class="shot">{img("screenshots/dashboard-desktop.png","Office dashboard overview with vouchers by status")}</div>
<div class="shot-cap"><span><b>Overview.</b> Awaiting payment, collected, overdue, paid claims to verify, disputes paused, open tasks — then vouchers by status and what needs attention, including a held voucher whose school amount is missing.</span><span>Real screenshot</span></div>
<ol class="pin-legend">
<li><i>1</i><span><b>Needs attention</b>Disputes, paid claims and held vouchers first, with the next action on the row.</span></li>
<li><i>2</i><span><b>Priority with reasons</b>Score, band and why — arrears carried, balance, due date — before the office calls.</span></li>
<li><i>3</i><span><b>Balance that carries</b>Part payments state the balance left; it carries into the next voucher automatically.</span></li>
</ol>
<div class="shot-grid"><div>
<div class="shot">{img("screenshots/dashboard-students.png","Students list with priorities, fee lines and statuses")}</div>
<div class="shot-cap"><span><b>Students.</b> Hot, warm and standard in one list: fee lines, discount and arrears on every row, reminders sent noted, and “Held — fix first” where a school amount is missing and no amount was guessed.</span><span>Real screenshot</span></div>
</div><div>
<div class="shot">{img("screenshots/dashboard-overdue.png","Overdue vouchers, longest first")}</div>
<div class="shot-cap"><span><b>Overdue.</b> Unpaid vouchers past their due date, longest overdue first, with days overdue on every row.</span><span>Real screenshot</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/02-voucher-sent.png","Voucher sent for Ahmed Raza (Sample), hot, Rs 11,000")}</div>
<div class="shot-cap"><span><b>Voucher sent.</b> In the recorded run, Ahmed Raza’s (Sample) Class 6-A voucher lands as FEE-201, hot, score 80, Rs 11,000 — tuition Rs 6,500, transport Rs 2,000, sibling discount −Rs 500, arrears Rs 3,000.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/04-paid-claim-verify.png","Verification task: parent says paid, office to verify before any receipt")}</div>
<div class="shot-cap"><span><b>Paid claim.</b> Reply 1 raises a verification task in Tasks. Money is not confirmed and no receipt is sent until the office records the payment.</span><span>From the recorded run</span></div>
</div></div>
<div class="shot-grid"><div>
<div class="shot">{img("simulation-frames/05-receipt-balance.png","Office-recorded payment with receipt and balance left")}</div>
<div class="shot-cap"><span><b>Receipt with balance.</b> The office records Rs 5,000 cash; receipt RCPT-201 goes out stating balance left Rs 6,000, carrying forward if unpaid.</span><span>From the recorded run</span></div>
</div><div>
<div class="shot">{img("simulation-frames/06-installment-request.png","Installment request on the dashboard overview")}</div>
<div class="shot-cap"><span><b>Installment request.</b> Reply 2 proposes Rs 3,000 + Rs 3,000 for office approval — nothing is approved until the office agrees dates with the parent.</span><span>From the recorded run</span></div>
</div></div>
</div>{foot("Dashboard","11")}</section>''')

# ---------- 12 data ----------
def tbl(name, sub, x, y, fields):
    lis = "".join(f'<li class="{"fk" if fk else ""}">{n}<em>{t}</em></li>' for n,t,fk in fields)
    return (f'<div class="tbl" data-t="{name}" style="left:{x}px;top:{y}px" tabindex="0">'
            f'<header><b>{name}</b><span>{sub}</span></header><ul>{lis}</ul></div>')
model = ('<svg viewBox="0 0 1248 660" aria-hidden="true">'
 '<path class="rel" data-rel="vouchers office_tasks" d="M272 120H488"/>'
 '<path class="rel" data-rel="vouchers receipts" d="M760 120H976"/>'
 '<path class="rel" data-rel="vouchers events" d="M136 244V380"/></svg>')
model += tbl("vouchers","Every fee voucher, staged",0,0,
 [("id","uuid",0),("student","text",0),("parent_phone","text",0),("total_pkr","numeric",0),("balance_pkr","numeric",0),("due_date","date",0),("status","enum",0)])
model += tbl("office_tasks","What the office must do",488,0,
 [("id","uuid",0),("voucher_id","fk",1),("type","enum",0),("priority","enum",0),("status","enum",0),("created_at","timestamp",0)])
model += tbl("receipts","Issued after verification",976,0,
 [("id","uuid",0),("voucher_id","fk",1),("amount_pkr","numeric",0),("channel","enum",0),("balance_left_pkr","numeric",0),("issued_at","timestamp",0)])
model += tbl("events","Audit trail, Activity tab only",0,380,
 [("id","uuid",0),("voucher_id","fk",1),("action","text",0),("actor","enum",0),("detail","text",0),("created_at","timestamp",0)])
model += tbl("students","One record per student",488,380,
 [("id","uuid",0),("name","text",0),("class","text",0),("arrears_pkr","numeric",0),("credit_pkr","numeric",0),("since","date",0)])
model += tbl("parents","One record per phone",976,380,
 [("id","uuid",0),("phone","text",0),("name","text",0),("opted_out","bool",0),("reminders_paused","bool",0),("since","date",0)])
for text,x,y in [("creates",380,96),("receipted in",868,96),("logged in",136,312)]:
    model += f'<span class="rel-l" style="left:{x}px;top:{y}px">{text}</span>'
S.append(f'''<section class="board" id="data"><div class="wrap">
{head_block("Designed to write down every rupee as it moves",
 "Linked tables sit under the workflow and feed the office dashboard, so no voucher, claim or payment lives only in a chat thread — and a receipt can only be issued against an office-recorded payment, never against a parent’s reply.")}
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
<div class="row-w"><span class="btn btn-primary btn-sm">Verify payment</span><span class="btn btn-line btn-sm">Call parent</span><span class="btn btn-ghost btn-sm">Fix voucher first</span></div>
<div class="row-w"><span class="badge badge-hot">{ic("flame",12)}Arrears voucher</span><span class="badge badge-lime">Receipt sent</span><span class="badge">Sample</span></div>
<div class="input">{ic("search",15)}Search students, classes, phone numbers</div>
<div class="ds-duo"><div class="kpi"><span>Overdue {ic("clock",14)}</span><b>2</b><small>Rs 11,500 overdue (Sample)</small></div>
<div class="alert">{ico("shield",17,"ico ico-ink")}<div><b>Verify payment claim</b><span>Rs 5,000 said paid by cash.</span></div></div></div>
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
 ("Sending the voucher","A challan in a school bag, one unexplained total","One WhatsApp voucher with every line, discount, arrears and total"),
 ("Payment options","Parents guess how to pay, office hunts screenshots","Only the school’s own JazzCash / Easypaisa / bank / cash options, on every message"),
 ("Reminding","Silence, then clerk phone calls from Excel","D-3, due day, D+3, D+10 ladder, suppressed when paid, opted out or disputed"),
 ("“I have paid”","Taken on trust, marked from memory","Verification task first; receipt only after the office records the money"),
 ("Needing time","An awkward call, or silent default","Reply 2 sends an installment split to the office for approval"),
 ("Wrong amount","Argument at the counter, reminders keep coming","Reply 3 pauses reminders and raises an urgent same-day recheck"),
 ("Balances and arrears","Copied by hand, sometimes lost","Balance stated on the receipt, carried into the next voucher automatically"),
]
ba = '<div class="ba"><div class="ba-row"><div>Where it leaked</div><div class="b">Before: challans, Excel and phone calls</div><div class="a">With School Fee Recovery</div></div>'
for a,b,c in rows:
    ba += (f'<div class="ba-row"><div>{a}</div><div class="b">{ic("x",16)}{b}</div>'
           f'<div class="a">{ic("check",16)}{c}</div></div>')
ba += "</div>"
S.append(f'''<section class="board" id="results"><div class="wrap">
{head_block("Same students, same fees, fewer unpaid vouchers",
 "What changes for the school and the parent once the system runs underneath the month. In the recorded run, Ahmed Raza’s (Sample) Class 6-A voucher FEE-201 goes out at Rs 11,000 with the full breakdown — tuition Rs 6,500, transport Rs 2,000, sibling discount −Rs 500, arrears carried Rs 3,000 — scored hot at 80; the D-3 reminder follows with amount and payment options; a reply of 1 raises an office verification task with money explicitly not confirmed; the office records Rs 5,000 cash and receipt RCPT-201 goes out stating balance left Rs 6,000; a reply of 2 then proposes a Rs 3,000 + Rs 3,000 installment plan for office approval — the dashboard updating at each step.")}
{ba}
<p style="margin-top:28px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">{ic("play",16)}Watch the full run</a></p>
</div>{foot("Before and after","14")}</section>''')

# ---------- 15 takeaways ----------
take = [
 ("Explain the amount, and half the argument disappears","A voucher that shows every line, the discount and last month’s balance answers the parent’s first question before they have to ask it — and a missing school amount holds the voucher instead of sending a guess."),
 ("Remind early, gently, and know when to stop","D-3, due day, D+3, D+10 keeps the fee present while recovery is still likely, and suppression on payment, opt-out, dispute or a repeated step keeps that pressure welcome."),
 ("A reply is a claim, never money","“Paid” starts verification; it does not end it. The receipt parents trust is issued only against an office-recorded payment with its channel noted, so cash, bank, JazzCash and Easypaisa reconcile in one record."),
 ("Balances must carry themselves","Part payments, installment plans and arrears only work if the balance left is stated every time and moves into the next voucher on its own. Memory is where arrears go to die."),
]
take_html = "".join(f"<li><h3>{b}</h3><p>{t}</p></li>" for b,t in take)
metrics = [("clock","Days to collect","From voucher sent to balance cleared, per class"),
 ("check","Paid by due date","Share of vouchers cleared on or before the due date"),
 ("undo","Arrears recovered","Carried balances cleared instead of rolling again"),
 ("shield","Claims verified same day","Paid claims checked and receipted without a chase"),
 ("bell","Reminders that stopped correctly","Suppressed on payment, dispute and opt-out, every time")]
met_html = "".join(f"<li>{ico(i,18)}<div><b>{b}</b><span>{t}</span></div></li>" for i,b,t in metrics)
S.append(f'''<section class="board mist" id="takeaways"><div class="wrap">
{head_block("What this changes, and what to measure next",
 "Five numbers will show whether recovery is working once the system has run in a real school for a few months.")}
<div class="take"><ul>{take_html}</ul>
<div><div class="measure"><h3 class="h3">Success metrics to track</h3><ul>{met_html}</ul></div>
<div class="next"><h3>Next</h3><p>Connect the school’s WhatsApp Business API number with approved voucher, reminder and receipt templates, load the school’s real fee structure and payment options so every amount is set by the school, and point the fee flow at the four webhooks. The system sits beside the school’s existing records as its voucher, reminder and verification layer — the same explain-remind-verify pattern fits any business that bills the same customers every month.</p></div>
</div></div></div>{foot("Takeaways","15")}</section>''')

# ---------- 16 thanks ----------
S.append(f'''<section class="board thanks" id="thanks"><div class="wrap">
<div class="brand"><div><b>Ahmer Ali</b></div></div>
<h2>Thank you for viewing</h2>
<p>Losing fees to unseen challans and unreconciled payments? If your school bills the same parents every month, this system was built for you.</p>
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
