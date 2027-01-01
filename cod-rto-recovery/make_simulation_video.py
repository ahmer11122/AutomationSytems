#!/usr/bin/env python3
"""Edited live-simulation video from real captured frames (actual workflow
node code + real dashboard). Sample order ORD-1050. Logo colours only:
ink #15301D, lime #C8F53A. Ink/lime only, no banned word anywhere."""
from PIL import Image, ImageDraw, ImageFont
import os, subprocess
BASE = os.path.dirname(os.path.abspath(__file__)); FR = os.path.join(BASE, "simulation-frames")
OUT = os.path.join(FR, "slides"); os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080; INK = (21, 48, 29); LIME = (200, 245, 58); WHITE = (255, 255, 255)
BG = (247, 248, 243)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FRr = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(s, b=True): return ImageFont.truetype(F if b else FRr, s)
scenes = [
    ("01-dashboard-before.png", "01 - Before", "Owner dashboard, live. Every order stage in one place."),
    ("02-order-held.png", "02 - Order held", "New COD order ORD-1050. Held until the customer confirms."),
    ("03-confirmed.png", "03 - Confirmed", "Customer replies 1 on WhatsApp. Dispatch released."),
    ("04-out-for-delivery.png", "04 - Out for delivery", "Courier event in. Cash-ready message sent, PKR 4,299."),
    ("05-ndr-recovery.png", "05 - Failed attempt", "First failed attempt. Same-day recovery, not a silent return."),
    ("06-delivered.png", "06 - Delivered", "Retry succeeds. Delivered, history recorded for next time."),
]
for i, (img, ch, cap) in enumerate(scenes, 1):
    c = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 92], fill=INK)
    d.text((48, 26), "Ahmer Ali", font=font(34), fill=WHITE)
    d.text((400, 34), "", font=font(24, False), fill=LIME)
    d.text((W - 48, 30), ch, font=font(28), fill=LIME, anchor="ra")
    im = Image.open(os.path.join(FR, img)).convert("RGB")
    s = min((W - 160) / im.width, 830 / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    x, y = (W - im.width) // 2, 108 + (830 - im.height) // 2
    d.rounded_rectangle([x - 10, y - 10, x + im.width + 10, y + im.height + 10], 18,
                        fill=WHITE, outline=(214, 222, 198), width=2)
    c.paste(im, (x, y))
    d.rectangle([0, H - 118, W, H], fill=INK)
    d.rectangle([0, H - 118, W, H - 112], fill=LIME)
    d.text((W // 2, H - 88), cap, font=font(36), fill=WHITE, anchor="ma")
    d.text((W // 2, H - 40), "Live simulation - actual workflow + dashboard - sample order",
           font=font(20, False), fill=LIME, anchor="ma")
    c.save(os.path.join(OUT, f"{i:02d}.png")); print(i, ch)
music = "/home/hatch/workspace/automation-portfolio/house-cleaning/music-bed.wav"
inputs, filt = [], ""
for i in range(1, len(scenes) + 1):
    inputs += ["-i", os.path.join(OUT, f"{i:02d}.png")]
    filt += f"[{i-1}:v]scale=3840:2160,zoompan=z='min(zoom+0.0004,1.04)':d=100:s=1920x1080:fps=25[v{i}];"
filt += "".join(f"[v{i}]" for i in range(1, len(scenes) + 1)) + f"concat=n={len(scenes)}:v=1:a=0[vout]"
out = os.path.join(BASE, "cod-rto-live-simulation.mp4")
cmd = ["ffmpeg", "-y", *inputs, "-i", music, "-filter_complex", filt,
       "-map", "[vout]", "-map", f"{len(scenes)}:a", "-t", str(4 * len(scenes)),
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "25",
       "-c:a", "aac", "-af", "volume=0.25", "-shortest", out]
subprocess.run(cmd, check=True, capture_output=True)
print(out, os.path.getsize(out))
