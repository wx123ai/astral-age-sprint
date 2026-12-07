#!/usr/bin/env python3
"""Astral Age Sprint — generate video.mp4 + keyframes.jpg, fully local & free.

Pipeline (no key, no payment, no login):
  * Stills: hand-drawn with Pillow (seeded RNG -> deterministic) — original
    80s New Age space-magic fantasy art: nebulae, chrome geometry, crystals,
    glowing sigils, and one original hooded traveller who opens and closes it.
  * Voice: free Google Translate TTS (plain HTTPS, no key), English narration.
  * Music: original synth pad / arpeggio / bass bed synthesized with numpy.
  * Render: FFmpeg (zoompan Ken Burns per scene, H.264 + AAC, 1080x1920).
  * Sheet: keyframes.jpg made with the exact commands from RULES.txt.

Run:  python3 generate.py   (writes video.mp4, keyframes.jpg in this dir)
"""
from __future__ import annotations

import math
import os
import random
import struct
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
W, H = 1080, 1920
SCENE_LEN = 6.0
FPS = 30
DURATION = 48.0  # 8 scenes x 6s, inside the 30-90s rule
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

SCENES = [
    # (palette top, mid, bottom, accent, accent2, title, subtitle, narration)
    ("#1a0b2e", "#4b1d6e", "#0a0618", "#ff9de2", "#7df9ff",
     "ASTRAL AGE", "One Minute of Star Magic",
     "In the year of the Astral Age, a hooded traveller crossed the nebula sea."),
    ("#0b1e3a", "#123a6e", "#050914", "#7df9ff", "#b28dff",
     "THE CRYSTAL VALLEY", "The old stones began to sing",
     "Beneath the crystal valley, the old stones began to sing again."),
    ("#2e0b1e", "#6e1d4b", "#12060f", "#ff5e8a", "#ffd166",
     "THE CHROME PYRAMID", "The synth sun answered",
     "A chrome pyramid rose from the grid, and the synth sun answered."),
    ("#0b2e26", "#1d6e5a", "#06120e", "#5effc7", "#ffe66d",
     "THE SIGIL OF LIGHT", "The stars bent to listen",
     "She drew a sigil of light, and the stars bent to listen."),
    ("#1e0b2e", "#3a1d6e", "#0a0618", "#c77dff", "#ff9de2",
     "THE NEBULA SEA", "A comet carried her name",
     "Across the nebula sea, a comet of chrome carried her name."),
    ("#2e240b", "#6e5a1d", "#120e06", "#ffd166", "#7df9ff",
     "THE ORACLE AWAKENS", "Every crystal remembered",
     "The oracle's staff woke, and every crystal remembered the dawn."),
    ("#0b0b2e", "#1d2a6e", "#060612", "#7d8bff", "#ff5e8a",
     "THE NEON TEMPLE", "The map of tomorrow",
     "In the neon temple, the traveller found the map of tomorrow."),
    ("#2e0b2e", "#6e1d3a", "#0a0618", "#ff9de2", "#ffd166",
     "THE JOURNEY BEGINS", "Astral Age — Episode One",
     "The journey begins. Astral Age, one minute of star magic."),
]


def hx(s: str) -> tuple[int, int, int]:
    return int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def glow_layer(size, draw_fn, blur=18):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def stars(draw, rng, n, y0=0, y1=H, bright=255):
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(y0, y1)
        r = rng.choice([1, 1, 2, 2, 3])
        c = rng.choice([(255, 255, 255), (255, 240, 200), (180, 220, 255), (255, 180, 220)])
        a = rng.randint(120, bright)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
        if r >= 3:  # cross sparkle
            draw.line([x - 8, y, x + 8, y], fill=c + (a // 2,), width=1)
            draw.line([x, y - 8, x, y + 8], fill=c + (a // 2,), width=1)


def nebula(img, rng, colors, n=14):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H * 0.75)
        rx, ry = rng.uniform(120, 380), rng.uniform(60, 200)
        c = rng.choice(colors)
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=c + (rng.randint(28, 70),))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(60)))


def planet(img, cx, cy, r, c1, c2, ring=True):
    bands = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(bands)
    for i in range(60):  # horizontal bands
        t = i / 59
        y0 = cy - r + 2 * r * t
        col = mix(c1, c2, abs(math.sin(t * 9)))
        d.rectangle([cx - r, y0, cx + r, y0 + 2 * r / 59 + 1], fill=col + (255,))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(bands, (0, 0), mask)
    ImageDraw.Draw(layer).ellipse([cx - r, cy - r, cx + r, cy + r],
                                 outline=(255, 255, 255, 90), width=3)
    img.alpha_composite(layer)
    if ring:
        rg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rg)
        dr.ellipse([cx - r * 1.9, cy - r * 0.32, cx + r * 1.9, cy + r * 0.32],
                   outline=(255, 220, 150, 200), width=10)
        img.alpha_composite(rg)


def hooded(img, cx, base_y, scale, accent, staff=True):
    """Original hooded traveller silhouette, facing the viewer / the sky."""
    s = scale
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # cloak
    d.polygon([(cx - 150 * s, base_y), (cx - 55 * s, base_y - 520 * s),
               (cx + 55 * s, base_y - 520 * s), (cx + 150 * s, base_y)],
              fill=(12, 8, 28, 255))
    d.polygon([(cx - 150 * s, base_y), (cx - 55 * s, base_y - 520 * s),
               (cx + 55 * s, base_y - 520 * s), (cx + 150 * s, base_y)],
              outline=accent + (220,), width=4)
    # hood
    d.ellipse([cx - 78 * s, base_y - 640 * s, cx + 78 * s, base_y - 470 * s],
              fill=(16, 10, 36, 255), outline=accent + (200,), width=3)
    d.ellipse([cx - 52 * s, base_y - 600 * s, cx + 52 * s, base_y - 490 * s],
              fill=(2, 2, 8, 255))
    # glowing eyes
    for ex in (-20, 20):
        d.ellipse([cx + ex * s - 7, base_y - 555 * s, cx + ex * s + 7, base_y - 541 * s],
                  fill=(255, 240, 160, 255))
    if staff:  # staff with glowing orb in raised right hand
        d.line([cx + 120 * s, base_y - 40 * s, cx + 150 * s, base_y - 620 * s],
               fill=(200, 170, 120, 255), width=10)
        orb = glow_layer((W, H), lambda dd: dd.ellipse(
            [cx + 150 * s - 42, base_y - 700 * s, cx + 150 * s + 42, base_y - 616 * s],
            fill=accent + (255,)), blur=22)
        layer.alpha_composite(orb)
        d.ellipse([cx + 150 * s - 30, base_y - 688 * s, cx + 150 * s + 30, base_y - 628 * s],
                  fill=(255, 255, 255, 255))
    img.alpha_composite(layer)


def crystal(img, cx, base_y, w, hgt, color):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = [(cx - w / 2, base_y), (cx - w / 2.4, base_y - hgt * 0.55),
           (cx, base_y - hgt), (cx + w / 2.4, base_y - hgt * 0.55), (cx + w / 2, base_y)]
    d.polygon(pts, fill=color + (235,), outline=(255, 255, 255, 200))
    d.polygon([(cx - w / 2.4, base_y - hgt * 0.55), (cx, base_y - hgt),
               (cx, base_y)], fill=(255, 255, 255, 90))
    img.alpha_composite(layer)
    g = glow_layer((W, H), lambda dd: dd.polygon(pts, fill=color + (160,)), blur=30)
    img.alpha_composite(g)


def sigil(img, cx, cy, r, color):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for rr, wd in [(r, 5), (r * 0.72, 3), (r * 0.45, 3)]:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=color + (230,), width=wd)
    for k in range(8):
        a = k * math.pi / 4
        x1, y1 = cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line([x1, y1, x2, y2], fill=color + (230,), width=4)
        d.polygon([(x1, y1 - 14), (x1 + 12, y1 + 12), (x1 - 12, y1 + 12)],
                  outline=color + (200,))
    d.polygon([(cx, cy - r * 0.45), (cx + r * 0.39, cy + r * 0.22), (cx - r * 0.39, cy + r * 0.22)],
              outline=color + (230,), width=4)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1)))
    img.alpha_composite(glow_layer((W, H), lambda dd: dd.ellipse(
        [cx - r, cy - r, cx + r, cy + r], outline=color + (120,)), blur=24))


def text_center(d, y, txt, font, fill, stroke=3):
    bb = d.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    x = (W - (bb[2] - bb[0])) // 2 - bb[0]
    d.text((x, y), txt, font=font, fill=fill, stroke_width=stroke,
           stroke_fill=(0, 0, 0, 220))


def wrap(d, txt, font, max_w):
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def make_scene(i, out_path):
    top, mid, bot, acc, acc2, title, sub, _nar = SCENES[i]
    rng = random.Random(1000 + i * 77)
    img = Image.new("RGBA", (W, H))
    px = img.load()
    ct, cm, cb = hx(top), hx(mid), hx(bot)
    grad = Image.new("RGB", (1, H))
    gp = grad.load()
    for y in range(H):
        t = y / (H - 1)
        gp[0, y] = mix(ct, cm, t * 1.4) if t < 0.6 else mix(cm, cb, (t - 0.6) / 0.4)
    img = grad.resize((W, H)).convert("RGBA")
    nebula(img, rng, [hx(acc), hx(acc2), (120, 80, 200)])
    d = ImageDraw.Draw(img, "RGBA")
    stars(d, rng, 260)

    ac, ac2 = hx(acc), hx(acc2)
    if i == 0:
        planet(img, 780, 430, 210, (255, 120, 180), (120, 60, 200))
        # ground ridge + traveller, big
        d.polygon([(0, H), (0, 1560), (380, 1420), (700, 1540), (1080, 1400), (1080, H)],
                  fill=(8, 6, 20, 255))
        hooded(img, 540, 1620, 1.15, ac)
    elif i == 1:
        for cx, w_, hgt, col in [(180, 220, 620, ac2), (420, 300, 900, ac),
                                 (700, 260, 720, ac2), (950, 200, 540, ac)]:
            crystal(img, cx, 1680, w_, hgt, col)
        d.polygon([(0, H), (0, 1680), (1080, 1680), (1080, H)], fill=(6, 8, 18, 255))
        hooded(img, 540, 1700, 0.55, ac, staff=False)
    elif i == 2:  # synthwave grid + chrome pyramid + sun
        sun = glow_layer((W, H), lambda dd: dd.ellipse([390, 300, 690, 600],
                          fill=(255, 180, 80, 255)), blur=30)
        img.alpha_composite(sun)
        d2 = ImageDraw.Draw(img, "RGBA")
        d2.ellipse([400, 310, 680, 590], fill=(255, 120, 90, 255))
        for k in range(5):
            d2.rectangle([400, 380 + k * 42, 680, 392 + k * 42], fill=(20, 10, 40, 255))
        d2.polygon([(540, 620), (240, 1180), (840, 1180)], fill=(200, 210, 230, 255),
                   outline=(255, 255, 255, 220))
        d2.polygon([(540, 620), (540, 1180), (840, 1180)], fill=(120, 130, 160, 255))
        for gy in range(1180, 1750, 70):
            d2.line([0, gy, 1080, gy], fill=ac + (160,), width=3)
        for gx in range(-540, 1621, 180):
            d2.line([540, 1180, gx, 1920], fill=ac2 + (120,), width=2)
    elif i == 3:
        sigil(img, 540, 760, 330, ac)
        hooded(img, 540, 1620, 0.95, ac)
    elif i == 4:
        planet(img, 300, 380, 150, ac2, (60, 40, 160), ring=False)
        # comet streak
        for k in range(40):
            t = k / 39
            x, y = 900 - t * 620, 420 + t * 260
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255, int(255 * (1 - t))))
        d.ellipse([880, 400, 940, 460], fill=(255, 255, 255, 255))
        d.polygon([(0, H), (0, 1600), (1080, 1500), (1080, H)], fill=(8, 6, 20, 255))
        hooded(img, 400, 1650, 0.8, ac)
    elif i == 5:
        crystal(img, 200, 1650, 240, 700, ac)
        crystal(img, 880, 1650, 240, 640, ac2)
        sigil(img, 540, 700, 260, ac2)
        hooded(img, 540, 1600, 1.0, ac)
    elif i == 6:
        # neon temple: columns + arch
        for cx in (150, 930):
            d.rectangle([cx - 55, 700, cx + 55, 1600], fill=(30, 20, 70, 255),
                        outline=ac + (220,), width=4)
            d.rectangle([cx - 90, 640, cx + 90, 700], fill=(40, 25, 90, 255),
                        outline=ac + (220,), width=3)
        d.arc([240, 480, 840, 1080], 180, 360, fill=ac2 + (240,), width=8)
        sigil(img, 540, 900, 170, ac)
        hooded(img, 540, 1620, 0.85, ac, staff=False)
    else:
        planet(img, 540, 420, 260, (255, 150, 120), (150, 60, 180))
        d.polygon([(0, H), (0, 1580), (1080, 1480), (1080, H)], fill=(8, 6, 20, 255))
        hooded(img, 540, 1640, 1.15, ac)
        # dawn rays
        for k in range(9):
            a = math.pi * (0.15 + 0.0875 * k)
            d.line([540, 700, 540 + 900 * math.cos(a), 700 - 700 * math.sin(a)],
                   fill=(255, 220, 140, 70), width=14)

    # ---- overlays: title top, subtitle bottom (readable, no watermark) ----
    d = ImageDraw.Draw(img, "RGBA")
    f_title = ImageFont.truetype(FONT_B, 74 if len(title) < 18 else 58)
    f_sub = ImageFont.truetype(FONT_R, 44)
    text_center(d, 150, title, f_title, (255, 255, 255, 255), stroke=4)
    # thin accent underline
    tw = d.textlength(title, font=f_title)
    d.line([(W - tw) / 2, 150 + 96, (W + tw) / 2, 150 + 96], fill=ac + (255,), width=6)
    for j, line in enumerate(wrap(d, sub, f_sub, 900)):
        text_center(d, 1700 + j * 58, line, f_sub, (255, 245, 220, 255), stroke=3)
    # scene number dots (progress)
    for k in range(8):
        x = 380 + k * 44
        col = ac + (255,) if k == i else (255, 255, 255, 110)
        d.ellipse([x, 1840, x + 18, 1858], fill=col)
    img.convert("RGB").save(out_path, quality=95)
    print(f"  scene {i}: {out_path.name}")


# ---------------------------------------------------------------- audio
def tts_line(text, out_mp3):
    """Free Google Translate TTS, no key. Chunks <=170 chars."""
    parts, cur = [], ""
    for piece in text.split(" "):
        t = (cur + " " + piece).strip()
        if len(t) > 170 and cur:
            parts.append(cur)
            cur = piece
        else:
            cur = t
    if cur:
        parts.append(cur)
    audio = bytearray()
    for ch in parts:
        url = ("https://translate.google.com/translate_tts?ie=UTF-8&tl=en-US"
               "&client=tw-ob&q=" + urllib.parse.quote(ch))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=30).read()
        if len(data) < 1000:
            raise RuntimeError(f"TTS short reply ({len(data)} B) for {ch[:30]!r}")
        audio += data
    out_mp3.write_bytes(audio)


def probe_dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


def synth_music(out_wav, total=DURATION):
    sr = 44100
    n = int(total * sr)
    t = np.arange(n) / sr
    # Am – F – C – G pad, 6s each, detuned sines + slow swell
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63),
              (130.81, 196.0, 261.63), (196.0, 246.94, 293.66),
              (220.0, 261.63, 329.63), (174.61, 220.0, 261.63),
              (130.81, 196.0, 261.63), (196.0, 246.94, 293.66)]
    mix = np.zeros(n)
    for i, ch in enumerate(chords):
        s0, s1 = int(i * 6 * sr), int(min(total, (i + 1) * 6) * sr)
        tt = t[s0:s1]
        env = np.minimum(1, np.arange(s1 - s0) / sr / 1.2) * np.minimum(
            1, (s1 - s0 - np.arange(s1 - s0)) / sr / 1.2)
        for f in ch:
            mix[s0:s1] += 0.05 * np.sin(2 * np.pi * f * tt) * env
            mix[s0:s1] += 0.035 * np.sin(2 * np.pi * f * 1.003 * tt) * env
        # 80s arpeggio, 8th notes
        arp = [f * 2 for f in ch] + [f * 4 for f in ch]
        for k, f in enumerate(arp * 12):
            a0 = int((i * 6 + k * 0.25) * sr)
            a1 = min(s1, a0 + int(0.24 * sr))
            if a0 >= s1:
                break
            aa = np.arange(a1 - a0) / sr
            mix[a0:a1] += 0.045 * np.sin(2 * np.pi * f * aa) * np.exp(-aa * 6)
        # bass root
        mix[s0:s1] += 0.06 * np.sin(2 * np.pi * ch[0] / 2 * tt) * env
    # sparkle bells at scene starts
    rng = np.random.default_rng(7)
    for i in range(8):
        a0 = int(i * 6 * sr)
        aa = np.arange(int(2.0 * sr)) / sr
        bell = sum(a_ * np.sin(2 * np.pi * f * r * aa) * np.exp(-aa * dc)
                   for a_, r, dc in [(1, 1, 1.0), (.5, 2.76, 1.6), (.3, 5.4, 2.6)])
        mix[a0:a0 + len(bell)] += bell * 0.05
    mix = np.clip(mix / max(1.0, np.max(np.abs(mix)) * 1.4), -0.9, 0.9)
    stereo = np.stack([mix, mix], axis=1)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((stereo * 32767).astype(np.int16).tobytes())
    print(f"  music: {out_wav.name} ({total:.0f}s, original synth)")


def run(cmd):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main():
    BUILD.mkdir(exist_ok=True)
    print("scenes (Pillow, original art):")
    stills = []
    for i in range(8):
        p = BUILD / f"scene-{i}.jpg"
        make_scene(i, p)
        stills.append(p)

    print("narration (free Google TTS, no key):")
    vo_files = []
    for i, sc in enumerate(SCENES):
        p = BUILD / f"vo-{i}.mp3"
        tts_line(sc[7], p)
        print(f"  vo {i}: {probe_dur(p):.2f}s")
        vo_files.append(p)

    print("music (numpy synth, original):")
    music = BUILD / "music.wav"
    synth_music(music)

    print("render (ffmpeg zoompan, 1080x1920, 48s):")
    seg_files = []
    for i, st in enumerate(stills):
        seg = BUILD / f"seg-{i}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(st),
             "-vf", f"zoompan=z='min(zoom+0.0012,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=180:s=1080x1920:fps=30",
             "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "1",
             "-metadata", "creation_time=1970-01-01T00:00:00Z", str(seg)])
        seg_files.append(seg)
    lst = BUILD / "concat.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in seg_files))
    silent = BUILD / "video-silent.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-c", "copy", str(silent)])

    # audio: music + narration placed at each scene start (+0.4s), duck music under voice
    print("audio mix:")
    inputs, filt = ["-i", str(silent), "-i", str(music)], []
    for i, vf in enumerate(vo_files):
        inputs += ["-i", str(vf)]
        filt.append(f"[{i + 2}:a]adelay={int((i * 6 + 0.4) * 1000)}|{int((i * 6 + 0.4) * 1000)}[vo{i}]")
    vo_mix = "".join(f"[vo{i}]" for i in range(8))
    filt.append(f"{vo_mix}amix=inputs=8:normalize=0[vo]")
    filt.append("[1:a]volume=0.55[mus]")
    filt.append("[mus][vo]amix=inputs=2:normalize=0[aout]")
    run(["ffmpeg", "-v", "error", "-y", *inputs,
         "-filter_complex", ";".join(filt),
         "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
         "-t", str(DURATION), "-threads", "1",
         "-metadata", "creation_time=1970-01-01T00:00:00Z",
         str(ROOT / "video.mp4")])

    print("keyframes (exact RULES.txt commands):")
    os.chdir(ROOT)
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", "video.mp4"], capture_output=True, text=True,
                       check=True).stdout.strip()
    for i in range(8):
        tt = subprocess.run(["awk", "-v", f"i={i}", "-v", f"d={d}",
                             "BEGIN { printf \"%.3f\", (i + 0.5) * d / 8 }"],
                            capture_output=True, text=True, check=True).stdout.strip()
        run(["ffmpeg", "-v", "error", "-y", "-ss", tt, "-i", "video.mp4", "-frames:v", "1",
             "-vf", "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
             f"still-{i}.png"])
    run(["ffmpeg", "-v", "error", "-y", "-i", "still-%d.png",
         "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "3", "keyframes.jpg"])
    for i in range(8):
        (ROOT / f"still-{i}.png").unlink(missing_ok=True)
    print("done:", ROOT / "video.mp4", ROOT / "keyframes.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
