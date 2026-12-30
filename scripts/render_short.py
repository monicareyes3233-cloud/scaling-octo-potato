#!/usr/bin/env python3
"""Render an original, scene-based BrightBaby vertical cartoon short."""
from PIL import Image, ImageDraw, ImageFont
import math, os, subprocess, wave, struct

W, H, FPS, DURATION = 720, 1280, 24, 24
OUT = "output"
os.makedirs(OUT, exist_ok=True)

def font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def centered(draw, xy, text, fnt, fill, anchor="mm"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)

def bear(draw, cx, cy, scale=1.0, scarf="#ed5b61", smile=True):
    s = scale
    def box(x1,y1,x2,y2): return tuple(int(v) for v in (cx+x1*s,cy+y1*s,cx+x2*s,cy+y2*s))
    draw.ellipse(box(-112,-120,-42,-50), fill="#a96b3f")
    draw.ellipse(box(42,-120,112,-50), fill="#a96b3f")
    draw.ellipse(box(-100,-140,100,100), fill="#c98752", outline="#80502f", width=max(3,int(6*s)))
    draw.ellipse(box(-58,-48,-36,-26), fill="#2d2d2d")
    draw.ellipse(box(36,-48,58,-26), fill="#2d2d2d")
    draw.ellipse(box(-27,-2,27,35), fill="#f4d2ad")
    draw.ellipse(box(-9,5,9,20), fill="#35251e")
    if smile:
        draw.arc(box(-36,0,36,62), 8, 172, fill="#5b3325", width=max(3,int(5*s)))
    draw.polygon([(int(cx-75*s),int(cy+75*s)),(int(cx+75*s),int(cy+75*s)),(int(cx+48*s),int(cy+112*s)),(int(cx-48*s),int(cy+112*s))], fill=scarf)
    draw.polygon([(int(cx+32*s),int(cy+100*s)),(int(cx+95*s),int(cy+170*s)),(int(cx+45*s),int(cy+150*s))], fill=scarf)

def rabbit(draw, cx, cy, scale=1.0):
    s=scale
    draw.ellipse((cx-62*s,cy-132*s,cx-18*s,cy-10*s), fill="#f4eee7", outline="#b9a99a", width=4)
    draw.ellipse((cx+18*s,cy-132*s,cx+62*s,cy-10*s), fill="#f4eee7", outline="#b9a99a", width=4)
    draw.ellipse((cx-78*s,cy-78*s,cx+78*s,cy+78*s), fill="#fff7ec", outline="#b9a99a", width=5)
    draw.ellipse((cx-38*s,cy-28*s,cx-20*s,cy-10*s), fill="#333333")
    draw.ellipse((cx+20*s,cy-28*s,cx+38*s,cy-10*s), fill="#333333")
    draw.ellipse((cx-10*s,cy+2*s,cx+10*s,cy+17*s), fill="#e58b9a")
    draw.arc((cx-25*s,cy+5*s,cx+25*s,cy+48*s), 5, 175, fill="#76565a", width=4)

def scene_frame(t):
    im = Image.new("RGB", (W,H), "#b9e8ff")
    d = ImageDraw.Draw(im)
    scene = min(2, int(t/8))
    local = t - scene*8
    # sunny park
    d.ellipse((520,75,645,200), fill="#ffd45c")
    d.rectangle((0,850,W,H), fill="#9bd98a")
    for x in range(-30,W+80,150):
        d.ellipse((x,790,x+210,930), fill="#8bd17d")
    # gentle clouds
    for x in (70,430):
        d.ellipse((x,190,x+110,245), fill="#ffffff")
        d.ellipse((x+35,165,x+150,245), fill="#ffffff")
    # Character movement tells the story across three scenes
    bob = int(7*math.sin(t*2.5))
    if scene == 0:
        bear(d,235,610+bob,1.0)
        bx = int(365 + 12*math.sin(local*2))
        d.ellipse((bx-38,790,bx+38,866), fill="#4c9be8", outline="#2366a8", width=5)
        headline, caption = "MILO'S BLUE BALL", "Milo loves playing in the park."
    elif scene == 1:
        bear(d,235,610+bob,1.0)
        rabbit(d,505,650+int(5*math.sin(t*2)))
        bx = int(365 + 18*math.sin(local*1.4))
        d.ellipse((bx-38,790,bx+38,866), fill="#4c9be8", outline="#2366a8", width=5)
        headline, caption = "A FRIEND FEELS LEFT OUT", "Milo notices his new friend."
    else:
        bear(d,220,610+bob,0.95)
        rabbit(d,505,650+int(5*math.sin(t*2)))
        # Ball travels from Milo toward the rabbit, then rests between them.
        progress = min(1.0,local/3.0)
        bx = int(300 + 155*progress)
        by = int(810 - 25*math.sin(progress*math.pi))
        d.ellipse((bx-38,by-38,bx+38,by+38), fill="#4c9be8", outline="#2366a8", width=5)
        headline, caption = "LET'S PLAY TOGETHER!", "Milo shares. Now both friends are happy!"
    # Branding and legible story caption panel
    centered(d,(W//2,78),"BRIGHTBABY CARTOONS",font(30,True),"#174d72")
    d.rounded_rectangle((32,1000,688,1208), radius=28, fill="#fffdf2", outline="#d4e8cf", width=4)
    centered(d,(W//2,1050),headline,font(27,True),"#174d72")
    centered(d,(W//2,1120),caption,font(21),"#245d3a")
    centered(d,(W//2,1170),"KINDNESS • FRIENDSHIP • SHARING",font(16,True),"#4d775c")
    # Subtle animated sparkles
    for sx,sy in ((110,390),(600,420),(560,720),(145,720)):
        r=7+int(3*math.sin(t*4+sx))
        d.line((sx-r,sy,sx+r,sy),fill="#ffffff",width=4)
        d.line((sx,sy-r,sx,sy+r),fill="#ffffff",width=4)
    return im

for i in range(DURATION*FPS):
    scene_frame(i/FPS).save(f"{OUT}/frame_{i:04d}.png")

narration = (
    "Hello, friends! This is Milo. Milo loves his bright blue ball. "
    "At the park, Milo sees a little rabbit who has nobody to play with. "
    "Milo rolls his ball over and says, let's play together! "
    "The two new friends laugh and play. Sharing can make everyone happy!"
)
with open(f"{OUT}/story.txt","w",encoding="utf-8") as f:
    f.write(narration)
subprocess.run(["espeak-ng","-v","en","-s","142","-w",f"{OUT}/voice.wav",narration],check=True)

# Original, quiet two-note instrumental bed
rate=22050
with wave.open(f"{OUT}/music.wav","w") as wav:
    wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
    samples=bytearray()
    for n in range(rate*DURATION):
        t=n/rate
        fade=max(0,min(1,t/1.2,(DURATION-t)/2))
        tone=(math.sin(2*math.pi*261.63*t)+0.45*math.sin(2*math.pi*329.63*t))*0.018*fade
        samples.extend(struct.pack("<h",int(tone*32767)))
    wav.writeframes(samples)

subprocess.run([
    "ffmpeg","-y","-framerate",str(FPS),"-i",f"{OUT}/frame_%04d.png",
    "-i",f"{OUT}/voice.wav","-i",f"{OUT}/music.wav",
    "-filter_complex","[1:a]adelay=250|250,volume=1.0[voice];[2:a]volume=0.45[music];[voice][music]amix=inputs=2:duration=longest[a]",
    "-map","0:v:0","-map","[a]","-t",str(DURATION),
    "-vf","scale=720:1280,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","23",
    "-c:a","aac","-b:a","128k","-movflags","+faststart",f"{OUT}/brightbaby_short.mp4"
],check=True)
print(f"Created {OUT}/brightbaby_short.mp4")
