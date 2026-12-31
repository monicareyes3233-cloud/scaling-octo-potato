#!/usr/bin/env python3
"""Render an original, scene-based BrightBaby vertical cartoon short."""
from PIL import Image, ImageDraw, ImageFont
import json, math, os, subprocess, wave, struct
from datetime import date

W, H, FPS, DURATION = 720, 1280, 24, 24
OUT = "output"
os.makedirs(OUT, exist_ok=True)

STORIES = [
    {
        "title": "Milo Learns to Share 💙 | A Friendship Story for Kids | BrightBaby Cartoons",
        "description": "Milo discovers that sharing makes playtime happier. An original story about kindness and friendship. 💙",
        "tags": [
            "BrightBaby Cartoons",
            "kids cartoons",
            "sharing",
            "friendship",
            "kindness",
            "shorts"
        ],
        "headlines": [
            "MILO'S BLUE BALL",
            "A FRIEND FEELS LEFT OUT",
            "LET'S PLAY TOGETHER!"
        ],
        "captions": [
            "Milo loves playing in the park.",
            "Milo notices his new friend.",
            "Milo shares. Now both friends are happy!"
        ],
        "narration": "Hello, friends! This is Milo. Milo loves his bright blue ball. At the park, Milo sees a little rabbit who has nobody to play with. Milo rolls his ball over and says, let's play together! The two new friends laugh and play. Sharing can make everyone happy!"
    },
    {
        "title": "Milo Learns to Take Turns 🤝 | A Friendship Story for Kids | BrightBaby Cartoons",
        "description": "Milo and his new friend learn that taking turns makes games fair and fun. An original story. 🤝",
        "tags": [
            "BrightBaby Cartoons",
            "kids cartoons",
            "taking turns",
            "friendship",
            "sharing",
            "shorts"
        ],
        "headlines": [
            "MILO HAS A BLUE BALL",
            "A FRIEND WANTS A TURN",
            "WE CAN TAKE TURNS!"
        ],
        "captions": [
            "Milo enjoys his favourite ball.",
            "His new friend would like to play.",
            "They take turns and have fun together!"
        ],
        "narration": "Hello, friends! Milo is playing with his blue ball. His little rabbit friend would love a turn. Milo thinks for a moment, then rolls the ball over. Now they take turns. One roll for Milo, one roll for his friend. Taking turns makes playtime fair and fun!"
    },
    {
        "title": "Milo Makes a New Friend 🐰 | A Kindness Story for Kids | BrightBaby Cartoons",
        "description": "A gentle story about saying hello, welcoming a new friend and playing together. 🐰",
        "tags": [
            "BrightBaby Cartoons",
            "kids cartoons",
            "new friends",
            "kindness",
            "social skills",
            "shorts"
        ],
        "headlines": [
            "A SUNNY DAY AT THE PARK",
            "SOMEONE NEW ARRIVES",
            "HELLO, NEW FRIEND!"
        ],
        "captions": [
            "Milo is enjoying a sunny day.",
            "A little rabbit is all alone.",
            "Milo says hello and invites them to play!"
        ],
        "narration": "What a lovely day at the park! Milo is playing with his blue ball when he sees a little rabbit nearby. Milo gives a friendly wave and says hello. Would you like to play? The rabbit smiles. A kind hello is the beginning of a wonderful friendship!"
    },
    {
        "title": "Kindness Makes Us Happy 💛 | Milo's Little Lesson | BrightBaby Cartoons",
        "description": "Milo learns that a small kind action can brighten someone's day. A gentle original story for little learners. 💛",
        "tags": [
            "BrightBaby Cartoons",
            "kids cartoons",
            "kindness",
            "empathy",
            "friendship",
            "shorts"
        ],
        "headlines": [
            "MILO IS PLAYING",
            "A FRIEND NEEDS CHEERING",
            "KINDNESS HELPS US SHINE!"
        ],
        "captions": [
            "Milo is having fun in the park.",
            "He notices his friend needs company.",
            "A little kindness makes them both smile!"
        ],
        "narration": "Milo is having fun with his blue ball. Then he notices a little rabbit sitting alone. Milo walks over and invites the rabbit to play. The rabbit feels happy to have a friend. Milo learns that even a small kind action can make someone's day brighter!"
    }
]
def choose_story_index():
    # Start with a predictable rotation. Only let analytics influence topics
    # after there is enough data to avoid reacting to tiny samples.
    fallback = date.today().toordinal() % len(STORIES)
    try:
        analytics = json.loads(open("reports/youtube-analytics.json", encoding="utf-8").read())
        public = json.loads(open("reports/youtube-public-stats.json", encoding="utf-8").read())
        if analytics.get("status") != "ok":
            return fallback
        headers = analytics.get("headers", [])
        rows = analytics.get("rows", [])
        if not rows or not {"video", "views", "averageViewDuration"}.issubset(headers):
            return fallback
        video_i, views_i, duration_i = (headers.index(k) for k in ("video", "views", "averageViewDuration"))
        titles = {v["video_id"]: (v.get("title") or "").lower() for v in public.get("videos", [])}
        topic_totals = {}
        total_views = 0
        for row in rows:
            video_id = row[video_i]
            views = int(row[views_i] or 0)
            duration = float(row[duration_i] or 0)
            title = titles.get(video_id, "")
            if "take turns" in title:
                topic = 1
            elif "new friend" in title:
                topic = 2
            elif "kindness" in title:
                topic = 3
            elif "share" in title:
                topic = 0
            else:
                continue
            bucket = topic_totals.setdefault(topic, {"views": 0, "watch_seconds": 0.0})
            bucket["views"] += views
            bucket["watch_seconds"] += duration * views
            total_views += views
        eligible = {k: v for k, v in topic_totals.items() if v["views"] > 0}
        if total_views < 100 or len(eligible) < 2:
            return fallback
        # Prefer the topic with the strongest view-weighted average viewing time.
        return max(eligible, key=lambda k: (eligible[k]["watch_seconds"] / eligible[k]["views"], eligible[k]["views"]))
    except (OSError, ValueError, KeyError, TypeError):
        return fallback

STORY_INDEX = choose_story_index()
STORY = STORIES[STORY_INDEX]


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
        headline, caption = STORY["headlines"][0], STORY["captions"][0]
    elif scene == 1:
        bear(d,235,610+bob,1.0)
        rabbit(d,505,650+int(5*math.sin(t*2)))
        bx = int(365 + 18*math.sin(local*1.4))
        d.ellipse((bx-38,790,bx+38,866), fill="#4c9be8", outline="#2366a8", width=5)
        headline, caption = STORY["headlines"][1], STORY["captions"][1]
    else:
        bear(d,220,610+bob,0.95)
        rabbit(d,505,650+int(5*math.sin(t*2)))
        # Ball travels from Milo toward the rabbit, then rests between them.
        progress = min(1.0,local/3.0)
        bx = int(300 + 155*progress)
        by = int(810 - 25*math.sin(progress*math.pi))
        d.ellipse((bx-38,by-38,bx+38,by+38), fill="#4c9be8", outline="#2366a8", width=5)
        headline, caption = STORY["headlines"][2], STORY["captions"][2]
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

narration = STORY["narration"]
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
with open(f"{OUT}/video_metadata.json", "w", encoding="utf-8") as f:
    json.dump(STORY, f, ensure_ascii=False, indent=2)
# Create a 16:9 custom thumbnail using the same original characters and story title.
thumb = Image.new("RGB", (1280, 720), "#b9e8ff")
td = ImageDraw.Draw(thumb)
td.ellipse((1010, 55, 1160, 205), fill="#ffd45c")
td.rectangle((0, 570, 1280, 720), fill="#9bd98a")
bear(td, 900, 390, 1.05)
rabbit(td, 1110, 430, 0.85)
thumb_title = STORY["title"].split("|")[0].strip()
import textwrap
thumb_lines = chr(10).join(textwrap.wrap(thumb_title, width=18))
td.multiline_text((65, 210), thumb_lines, font=font(62, True), fill="#174d72", spacing=16, stroke_width=2, stroke_fill="#fffdf2")
td.text((70, 600), "BRIGHTBABY CARTOONS", font=font(30, True), fill="#174d72")
thumb.save(f"{OUT}/thumbnail.jpg", "JPEG", quality=90, optimize=True)
print(f"Created {OUT}/thumbnail.jpg")
print(f"Created {OUT}/brightbaby_short.mp4 using story variant {STORY_INDEX + 1}")
