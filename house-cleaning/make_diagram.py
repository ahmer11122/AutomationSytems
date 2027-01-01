#!/usr/bin/env python3
"""Workflow diagram in a laptop frame. Honest label: system diagram (n8n canvas shot pending local n8n fix)."""
from PIL import Image, ImageDraw, ImageFont
W, H = 1600, 1000
img = Image.new("RGB", (W, H), (238, 241, 245)); d = ImageDraw.Draw(img)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(p, s): return ImageFont.truetype(p, s)
# laptop frame
d.rounded_rectangle([70, 60, W-70, H-110], 28, fill=(20, 24, 32))
d.rounded_rectangle([95, 85, W-95, H-135], 18, fill=(250, 250, 248))
d.polygon([(W//2-260, H-110), (W//2+260, H-110), (W//2+330, H-55), (W//2-330, H-55)], fill=(60, 66, 78))
d.text((130, 115), "House Cleaning Revenue Recovery — Ahmer Ali", font=font(F, 34), fill=(25, 30, 40))
d.text((130, 160), "System diagram  •  n8n workflow (12 nodes)  •  QA 20/20 PASS", font=font(R, 22), fill=(110, 118, 130))
steps = [
 ("1  LEAD IN", "Missed call\nForm / WhatsApp\nGoogle", (37, 99, 235)),
 ("2  NORMALIZE", "Phone check\nSTOP opt-out", (13, 148, 136)),
 ("3  SCORE", "Intent + priority\nHOT / WARM", (217, 119, 6)),
 ("4  QUOTE", "Instant estimate\nfrom rate card", (21, 48, 29)),
 ("5  REPLY", "Instant reply\nSMS / WhatsApp\n+ owner alert", (219, 39, 119)),
 ("6  FOLLOW-UP", "Day 1 / 3 / 7\nstop on reply", (22, 163, 74)),
]
x, y, bw, bh, gap = 130, 250, 205, 190, 28
for i, (t, s, c) in enumerate(steps):
    bx = x + i * (bw + gap)
    d.rounded_rectangle([bx, y, bx+bw, y+bh], 16, fill=(255, 255, 255), outline=c, width=4)
    d.rounded_rectangle([bx, y, bx+bw, y+52], 16, fill=c); d.rectangle([bx, y+36, bx+bw, y+52], fill=c)
    d.text((bx+16, y+12), t, font=font(F, 21), fill=(255, 255, 255))
    for k, line in enumerate(s.split("\n")):
        d.text((bx+16, y+78+k*32), line, font=font(R, 20), fill=(45, 52, 64))
    if i < len(steps)-1:
        ax = bx+bw+3; d.line([ax, y+bh//2, ax+gap-6, y+bh//2], fill=(90, 98, 112), width=5)
        d.polygon([(ax+gap-6, y+bh//2-9), (ax+gap-6, y+bh//2+9), (ax+gap+4, y+bh//2)], fill=(90, 98, 112))
# second row
d.rounded_rectangle([130, 520, 760, 700], 16, fill=(255, 251, 235), outline=(217, 119, 6), width=3)
d.text((160, 545), "JOB DONE  →  REVIEW + RECURRING", font=font(F, 24), fill=(146, 64, 14))
d.text((160, 595), "4 hours after job: Google review request", font=font(R, 21), fill=(60, 50, 30))
d.text((160, 632), "(no incentive) + weekly/biweekly plan offer", font=font(R, 21), fill=(60, 50, 30))
d.rounded_rectangle([800, 520, W-130, 700], 16, fill=(236, 253, 245), outline=(22, 163, 74), width=3)
d.text((830, 545), "OWNER ALWAYS IN CONTROL", font=font(F, 24), fill=(20, 83, 45))
d.text((830, 595), "Complaint = owner alert, no auto-reply games", font=font(R, 21), fill=(35, 60, 45))
d.text((830, 632), "STOP = instant opt-out, follow-ups cancelled", font=font(R, 21), fill=(35, 60, 45))
d.text((130, 750), "Australia market-average rate card inside workflow — client ke apne rates go-live se pehle set honge.", font=font(R, 20), fill=(110, 118, 130))
img.save(__file__.rsplit("/", 1)[0] + "/house-cleaning-diagram.png")
print("diagram saved")
