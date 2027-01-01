#!/usr/bin/env python3
"""Edited live-simulation video from REAL captured frames (pharmacy refill
workflow + dashboard): enrolment with consent, D-4 reminder, patient
replies 2 for delivery, pharmacist dispenses and the next refill date
resets, then a clinical question hands to the pharmacist with no advice
from the system. Sample patients labelled Sample. Ink/lime only."""
from PIL import Image, ImageDraw, ImageFont
import os, subprocess
BASE=os.path.dirname(os.path.abspath(__file__)); FR=os.path.join(BASE,"simulation-frames")
OUT=os.path.join(FR,"slides"); os.makedirs(OUT,exist_ok=True)
W,H=1920,1080; INK=(21,48,29); LIME=(200,245,58); WHITE=(255,255,255)
MIST=(246,248,241); LINE=(227,232,221); MUTED=(190,205,190)
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FRr="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(s,b=True): return ImageFont.truetype(F if b else FRr,s)
scenes=[
 ("01-dashboard-before.png","01 - Before","Refill recovery dashboard, live. Sample patients labelled."),
 ("02-enrolled.png","02 - Enrolled","30-day course, consent recorded. Runs out in 4 days."),
 ("03-reminder-sent.png","03 - Reminder","D-4 reminder. First name only, no medicine named."),
 ("04-reorder-delivery.png","04 - Patient replies 2","Reorder for delivery. Prepare task for the pharmacist."),
 ("05-dispensed-next-refill.png","05 - Pharmacist dispenses","Rs 2,450 recorded. Next refill reset to 30 days."),
 ("06-pharmacist-handoff.png","06 - Clinical question","Handed to the pharmacist. No advice from the system."),
]
for i,(img,ch,cap) in enumerate(scenes,1):
    c=Image.new("RGB",(W,H),MIST); d=ImageDraw.Draw(c)
    d.rectangle([0,0,W,92],fill=INK); d.text((48,26),"Ahmer Ali",font=font(34),fill=WHITE)
    d.text((380,34),"",font=font(24,False),fill=LIME)
    d.text((W-48,30),ch,font=font(28),fill=LIME,anchor="ra")
    im=Image.open(os.path.join(FR,img)).convert("RGB")
    s=min((W-160)/im.width,860/im.height); im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
    x,y=(W-im.width)//2,112+(860-im.height)//2
    d.rounded_rectangle([x-10,y-10,x+im.width+10,y+im.height+10],18,fill=WHITE,outline=LINE,width=2)
    c.paste(im,(x,y))
    d.rectangle([0,H-118,W,H],fill=INK); d.text((W//2,H-82),cap,font=font(36),fill=WHITE,anchor="ma")
    d.text((W//2,H-36),"Live simulation - real workflow + dashboard - Sample patients",font=font(20,False),fill=MUTED,anchor="ma")
    c.save(os.path.join(OUT,f"{i:02d}.png")); print(i,ch)
# ffmpeg: each slide 4s zoompan, concat, quiet music bed from house-cleaning (own asset)
music="/home/hatch/workspace/automation-portfolio/house-cleaning/music-bed.wav"
inputs=[]; filt=""
for i in range(1,7):
    inputs+=["-i",os.path.join(OUT,f"{i:02d}.png")]
    filt+=f"[{i-1}:v]scale=3840:2160,zoompan=z='min(zoom+0.0004,1.04)':d=100:s=1920x1080:fps=25[v{i}];"
filt+="[v1][v2][v3][v4][v5][v6]concat=n=6:v=1:a=0[vout]"
out=os.path.join(BASE,"pharmacy-refill-live-simulation.mp4")
cmd=["ffmpeg","-y",*inputs,"-i",music,"-filter_complex",filt,"-map","[vout]","-map","6:a",
 "-t","24","-c:v","libx264","-pix_fmt","yuv420p","-r","25","-c:a","aac","-af","volume=0.25","-shortest",out]
subprocess.run(cmd,check=True,capture_output=True)
print(out,os.path.getsize(out))
