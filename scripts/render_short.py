#!/usr/bin/env python3
"""Render a simple original BrightBaby vertical cartoon short."""
from PIL import Image, ImageDraw, ImageFont
import math, os, subprocess, wave, struct

W, H = 720, 1280
FPS = 24
DURATION = 18
OUT = "output"
os.makedirs(OUT, exist_ok=True)

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def centered(draw, xy, text, fnt, fill, anchor="mm", stroke_width=0, stroke_fill="#ffffff"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor,
              stroke_width=stroke_width, stroke_fill=stroke_fill)

def frame(t):
    im = Image.new("RGB", (W, H), "#b9e8ff")
    d = ImageDraw.Draw(im)
    # sunny storybook background
    d.ellipse((520, 90, 640, 210), fill="#ffd45c")
    d.rectangle((0, 850, W, H), fill="#9bd98a")
    for x in range(-30, W+80, 150):
        d.ellipse((x, 790, x+210, 930), fill="#8bd17d")
    # simple friendly bear character, with a gentle bob
    bob = int(10 * math.sin(t * 2.4))
    cx, cy = 360, 650 + bob
    d.ellipse((cx-150, cy-145, cx-55, cy-50), fill="#a96b3f")
    d.ellipse((cx+55, cy-145, cx+150, cy-50), fill="#a96b3f")
    d.ellipse((cx-135, cy-160, cx+135, cy+140), fill="#c98752", outline="#80502f", width=8)
    d.ellipse((cx-78, cy-55, cx-48, cy-25), fill="#2d2d2d")
    d.ellipse((cx+48, cy-55, cx+78, cy-25), fill="#2d2d2d")
    d.ellipse((cx-35, cy-5, cx+35, cy+42), fill="#f4d2ad")
    d.ellipse((cx-12, cy+3, cx+12, cy+20), fill="#35251e")
    d.arc((cx-45, cy+5, cx+45, cy+80), 10, 170, fill="#5b3325", width=7)
    # red scarf
    d.polygon([(cx-100,cy+100),(cx+100,cy+100),(cx+60,cy+155),(cx-60,cy+155)], fill="#ed5b61")
    d.polygon([(cx+45,cy+135),(cx+125,cy+230),(cx+55,cy+205)], fill="#ed5b61")
    # small blue toy ball
    bx = 165 + int(16 * math.sin(t*1.8))
    d.ellipse((bx-48, 900, bx+48, 996), fill="#4c9be8", outline="#2366a8", width=5)
    d.arc((bx-35, 912, bx+35, 984), 200, 340, fill="#d9f0ff", width=5)
    # title and lesson card
    centered(d, (W//2, 95), "BRIGHTBABY CARTOONS", font(34, True), "#174d72")
    centered(d, (W//2, 1110), "KINDNESS MAKES US HAPPY!", font(34, True), "#174d72")
    centered(d, (W//2, 1170), "A little story about sharing", font(25), "#245d3a")
    # occasional sparkles
    for sx, sy in [(115,390),(590,430),(550,700),(140,710)]:
        r = 8 + int(3*math.sin(t*4+sx))
        d.line((sx-r,sy,sx+r,sy), fill="#ffffff", width=4)
        d.line((sx,sy-r,sx,sy+r), fill="#ffffff", width=4)
    return im

# Render frames
for i in range(DURATION * FPS):
    frame(i / FPS).save(f"{OUT}/frame_{i:04d}.png")

# Narration: local free TTS, with a clear fallback error
script = "Hello, friends! Milo has a bright blue ball. His friend looks sad. Milo shares his ball, and now they can play together. Sharing makes everyone happy!"
with open(f"{OUT}/story.txt", "w", encoding="utf-8") as f:
    f.write(script)
subprocess.run(["espeak-ng", "-v", "en", "-s", "138", "-w", f"{OUT}/voice.wav", script], check=True)

# A quiet original tone bed (not a commercial song)
sample_rate = 22050
with wave.open(f"{OUT}/music.wav", "w") as wav:
    wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(sample_rate)
    samples = bytearray()
    for n in range(sample_rate * DURATION):
        t = n / sample_rate
        fade = min(1.0, t/1.0, (DURATION-t)/2.0)
        tone = (math.sin(2*math.pi*261.63*t) + 0.5*math.sin(2*math.pi*329.63*t)) * 0.025 * max(0,fade)
        samples.extend(struct.pack("<h", int(max(-1,min(1,tone))*32767)))
    wav.writeframes(samples)

# Encode portrait MP4 and mix narration with quiet music
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS), "-i", f"{OUT}/frame_%04d.png",
    "-i", f"{OUT}/voice.wav", "-i", f"{OUT}/music.wav",
    "-filter_complex", "[1:a]adelay=300|300,volume=1.0[voice];[2:a]volume=0.35[music];[voice][music]amix=inputs=2:duration=longest[a]",
    "-map", "0:v:0", "-map", "[a]", "-t", str(DURATION),
    "-vf", "scale=720:1280,format=yuv420p",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
    f"{OUT}/brightbaby_short.mp4"
], check=True)
print(f"Created {OUT}/brightbaby_short.mp4")
