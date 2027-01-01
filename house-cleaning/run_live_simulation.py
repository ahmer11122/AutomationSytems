#!/usr/bin/env python3
"""House Cleaning LIVE simulation: missed call -> n8n instant quote -> dashboard
-> booked -> completed -> review request. Sample customer labelled Sample.
Real webhook (localhost:5678) + real dashboard API (localhost:4173).
Dashboard intake mirrors the documented go-live log step (n8n output -> dashboard)."""
import json, os, subprocess, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(BASE, "simulation-frames"); os.makedirs(FR, exist_ok=True)
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome")

def req(method, url, body=None):
    r = urllib.request.Request(url, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read().decode())

def shot(url, name):
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu",
        "--window-size=1600,1000", "--virtual-time-budget=6000",
        f"--screenshot={os.path.join(FR, name)}", url],
        check=True, capture_output=True, timeout=60)
    print("shot", name, os.path.getsize(os.path.join(FR, name)))

payload = {"source": "missed_call", "name": "Mia", "phone": "+61412345098",
           "message": "Hi, I need a regular clean please",
           "bedrooms": 3, "bathrooms": 2, "frequency": "biweekly",
           "area": "Sydney", "preferred_time": "Friday"}

shot("http://localhost:4173/", "01-dashboard-before.png")
n8n = req("POST", "http://localhost:5678/webhook/cleaning-lead-intake", payload)
print("n8n:", n8n.get("lead_id"), n8n.get("priority"), n8n.get("lead_score"),
      (n8n.get("quote_estimate") or {}).get("amount"))
assert n8n["quote_estimate"]["amount"] == 189 and "HOT" in n8n["priority"]

dash = req("POST", "http://localhost:4173/api/intake", payload)
lead_id = dash["lead"]["id"]
print("dashboard lead", lead_id, dash["lead"]["priority"], dash["quote"])
assert dash["quote"]["amount"] == 189
time.sleep(1); shot("http://localhost:4173/", "03-dashboard-after.png")

booked = req("PATCH", f"http://localhost:4173/api/leads/{lead_id}", {"status": "booked"})
print("booked", booked["lead"]["status"])
time.sleep(1); shot("http://localhost:4173/", "04-dashboard-booked.png")

done = req("PATCH", f"http://localhost:4173/api/leads/{lead_id}", {"status": "completed"})
print("completed", done["lead"]["status"])
review = req("POST", "http://localhost:5678/webhook/cleaning-job-completed",
             {"name": "Mia", "phone": payload["phone"], "lead_id": n8n["lead_id"],
              "google_review_link": "https://g.page/r/example/review"})
print("review webhook:", review.get("status"), review.get("send_after_hours"))
assert review["status"] == "JOB_COMPLETED"
time.sleep(1); shot("http://localhost:4173/", "05-dashboard-completed.png")

evidence = {"payload_sample_customer": payload, "n8n_response": n8n,
            "dashboard_intake": dash, "booked": booked, "completed": done,
            "job_completed_webhook": review,
            "stats_after": req("GET", "http://localhost:4173/api/stats")}
with open(os.path.join(FR, "webhook-response.json"), "w") as f:
    json.dump(evidence, f, indent=2)
with open(os.path.join(BASE, "live-evidence", "live-simulation-2026-12-31.txt"), "w") as f:
    f.write(json.dumps(evidence, indent=2))

chat = f"""<html><body style="margin:0;font-family:sans-serif;background:#0b141a;color:#fff">
<div style="max-width:820px;margin:36px auto;background:#111b21;border-radius:18px;padding:30px">
<div style="color:#C8F53A;font-weight:700;font-size:24px">Missed call recovered (Sample customer)</div>
<div style="color:#aebac1;margin-top:6px">Customer called, nobody picked up. System replied instantly:</div>
<div style="background:#202c33;border-radius:12px;padding:18px;margin:20px 90px 0 0;font-size:19px;line-height:1.5">{n8n['instant_reply']}</div>
<div style="background:#005c4b;border-radius:12px;padding:18px;margin:18px 0 0 160px;font-size:19px">Perfect, Friday works. Please book it.</div>
<div style="color:#aebac1;margin-top:20px;font-size:16px">Lead {n8n['lead_id']} &middot; {n8n['priority']} &middot; score {n8n['lead_score']} &middot; follow-ups Day 1 / 3 / 7 stop once booked</div>
<div style="background:#202c33;border-radius:12px;padding:18px;margin:20px 90px 0 0;font-size:19px;line-height:1.5">After the job: {review['review_request']}</div>
</div></body></html>"""
with open(os.path.join(FR, "chat.html"), "w") as f: f.write(chat)
shot("file://" + os.path.join(FR, "chat.html"), "02-whatsapp-reply.png")
print("SIMULATION OK", n8n["lead_id"], "dashboard lead", lead_id)
