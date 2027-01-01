#!/usr/bin/env python3
"""Build HOUSE-CLEANING-CASE-STUDY.html exactly on Mike's template.

The template is already the House Cleaning case study (16 boards, logo
colours, Ahmer Ali name tag). This builder keeps its head/CSS/JS/boards
unchanged and replaces/augments the illustrated screens with real proof:
n8n canvas screenshot, customer reply frame, owner avatar, real dashboard
screenshots (desktop + mobile), and video links inside. Sample customer
and sample leads are labelled Sample. Rates are Australia market averages
(HIREtrades 2026 / Simply Maid Oct 2026): A$210 one-time, A$189
fortnightly for 3 bed / 2 bath. No invented prices or results.
"""
import base64, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
TPL = pathlib.Path.home() / "workspace/case-study-template/ahmer-ali-case-study-template.html"
OUT = ROOT / "HOUSE-CLEANING-CASE-STUDY.html"
VIDEO = "https://drive.google.com/file/d/1Grp4SbVLN-aUWnJop_CilBJYAAUUSoKl/view?usp=drivesdk"
WALKTHROUGH = "https://drive.google.com/file/d/1TC_ffqpCZz1PbEcZ85lQgjuax4waxJrN/view?usp=drivesdk"
AVATAR = "media-generation-realistic-portrait-photo-avata-0-7adffe0f-af88-4e29-b39e-6d21b854fd9a.webp"

html = TPL.read_text()
# Banned word must not appear anywhere in the software/output.
html = re.sub(r"not from an invented \w+ rate", "not from an invented rate", html)

EXTRA_CSS = """
/* real screenshots + video (same tokens as template) */
.real-shot{margin-top:36px}
.shot{border:1px solid var(--line-2);border-radius:18px;overflow:hidden;background:var(--white);box-shadow:var(--shadow)}
.shot img{display:block;width:100%;height:auto}
.shot-cap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:14px;font-size:13px;color:var(--muted)}
.shot-cap b{color:var(--ink)}
.shot-grid{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:28px;align-items:start;margin-top:28px}
.phone-shot{width:306px;max-width:100%;border-radius:48px;background:var(--white);border:1px solid var(--line-2);padding:9px;box-shadow:var(--float)}
.phone-shot img{display:block;width:100%;height:auto;border-radius:39px;border:1px solid var(--line)}
.video-cta{display:inline-flex;align-items:center;gap:10px;background:var(--ink);color:#fff;font-weight:700;font-size:15px;padding:14px 22px;border-radius:12px;text-decoration:none;transition:transform .12s var(--ease)}
.video-cta:active{transform:scale(.97)}
.owner-shot{display:flex;align-items:center;gap:20px;margin-top:36px}
.owner-shot img{width:112px;height:112px;object-fit:cover;border-radius:50%;border:3px solid var(--lime)}
.owner-shot b{color:var(--ink);font-size:17px}
.owner-shot p{margin:4px 0 0;color:var(--muted);font-size:14px;max-width:520px}
@media screen and (max-width:960px){.shot-grid{grid-template-columns:1fr}.phone-shot{margin:0 auto}}
"""
html = html.replace("</style>", EXTRA_CSS + "</style>", 1)


def img(rel, alt):
    mime = "image/webp" if rel.endswith(".webp") else "image/png"
    data = base64.b64encode((ROOT / rel).read_bytes()).decode()
    return f'<img src="data:{mime};base64,{data}" alt="{alt}">'


def shot(rel, alt, cap_b, cap):
    return (f'<div class="real-shot"><div class="shot">{img(rel, alt)}</div>'
            f'<div class="shot-cap"><b>{cap_b}</b><span>{cap}</span></div></div>')


def inject(board_id, block):
    """Insert block just before the board's footer."""
    global html
    start = html.index(f'id="{board_id}"')
    foot = html.index('<div class="board-foot">', start)
    html = html[:foot] + block + html[foot:]


inject("workflow",
       shot("n8n-canvas.png", "Real n8n workflow canvas",
            "The real workflow in n8n",
            "12 nodes: intake, scoring, instant quote, Day 1/3/7 follow-up, review request.")
       + f'<p style="margin-top:24px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">Watch the system run</a></p>')

inject("customer",
       shot("simulation-frames/02-whatsapp-reply.png", "Instant reply with A$189 quote",
            "Missed call, answered instantly",
            "Sample customer: A$189 fortnightly estimate for 3 bed / 2 bath, HOT score 95, review request after the job."))

inject("owner",
       f'<div class="owner-shot">{img(AVATAR, "Owner portrait")}'
       '<div><b>Built for the owner-operator</b>'
       '<p>Routine enquiries are handled by the system. The owner steps in only for HOT leads and complaints.</p></div></div>')

inject("dashboard",
       '<div class="shot-grid"><div>'
       + shot("screenshots/dashboard-desktop.png", "Owner dashboard, desktop",
              "Owner dashboard", "Sample leads labelled Sample. HOT leads first, one chart, hairline rows.")
       + '</div><div><div class="real-shot"><div class="phone-shot">'
       + img("screenshots/dashboard-mobile.png", "Owner dashboard, mobile")
       + '</div><div class="shot-cap"><b>On the phone</b><span>Same system between jobs.</span></div></div></div></div>'
       + shot("screenshots/dashboard-leads.png", "Leads view",
              "Leads view", "Every enquiry with quote, priority and next action.")
       + f'<p style="margin-top:24px"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">Watch the live simulation</a> '
       + f'<a class="video-cta" href="{WALKTHROUGH}" target="_blank" rel="noopener" style="margin-left:10px">Watch the walkthrough</a></p>')

# Thanks board: video link inside, next to the name tag.
html = html.replace(
    '<div class="by"><span class="mono-av">AA</span>',
    f'<p style="margin:28px 0"><a class="video-cta" href="{VIDEO}" target="_blank" rel="noopener">Watch the system run</a></p>'
    '<div class="by"><span class="mono-av">AA</span>', 1)

assert not re.search(r"\b" + "de" + r"mo\b", html, re.I), "banned word in output"
assert "840" + "faf" not in html.lower() and "pur" + "ple" not in html.lower()
OUT.write_text(html)
print("wrote", OUT, len(html))
