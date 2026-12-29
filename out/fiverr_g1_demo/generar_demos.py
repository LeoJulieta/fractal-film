#!/usr/bin/env python3
"""Genera demos de galeria para el gig G1 'AI Video Ads' (Portfolio propio,
licencia limpia: creacion original Pillow, sin clips IA de terceros ni stock
con caras). USD 0.

demo_1: anatomia del ad vertical 9:16 (hook + producto + captions + CTA).
demo_2: estrategia de 3 hooks para testeo (16:9).
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


def font(sz, bold=False):
    for name in ("arialbd.ttf" if bold else "arial.ttf",
                 "segoeuib.ttf" if bold else "segoeui.ttf"):
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def gradiente(W, H, c1, c2):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(1, H - 1)
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=col)
    return img, d


# ---------------- DEMO 1: anatomia del ad vertical (1080x1920) -------------
W, H = 1080, 1920
img, d = gradiente(W, H, (12, 16, 28), (30, 24, 52))
# marco de smartphone sutil
d.rounded_rectangle([40, 40, W - 40, H - 40], 48, outline=(70, 80, 110), width=3)
# hook superior
d.text((90, 150), "STOP SCROLLING", font=font(88, True), fill=(255, 255, 255))
d.text((90, 265), "this 15-second ad changed everything",
       font=font(40), fill=(180, 190, 210))
# card de producto (placeholder)
d.rounded_rectangle([190, 420, W - 190, 1080], 32, fill=(22, 28, 46),
                    outline=(90, 110, 160), width=3)
d.text((W // 2 - 190, 700), "YOUR PRODUCT", font=font(56, True),
       fill=(120, 200, 255))
d.text((W // 2 - 150, 790), "photos / clips / logo", font=font(34),
       fill=(150, 160, 185))
# barra de captions
d.rounded_rectangle([90, 1180, W - 90, 1300], 18, fill=(0, 0, 0))
d.text((130, 1210), "burned-in captions", font=font(44, True),
       fill=(255, 220, 0))
# CTA
d.rounded_rectangle([290, 1420, W - 290, 1560], 70, fill=(255, 90, 60))
d.text((W // 2 - 130, 1455), "SHOP NOW", font=font(56, True),
       fill=(255, 255, 255))
# pie
d.text((90, 1680), "AI scripting + AI voiceover + pro editing",
       font=font(36), fill=(160, 170, 195))
d.text((90, 1740), "no AI actors - no AI scenes - your real product",
       font=font(32), fill=(120, 130, 155))
d.text((90, 1820), "TikTok - Reels - Shorts  |  9:16 + 1:1",
       font=font(32), fill=(100, 110, 135))
img.save(os.path.join(HERE, "demo_1_anatomia_ad.png"), "PNG")

# ---------------- DEMO 2: 3 hooks testeables (1280x720) --------------------
W2, H2 = 1280, 720
img2, d2 = gradiente(W2, H2, (16, 20, 34), (26, 32, 54))
d2.text((60, 40), "3 HOOKS. ONE PRODUCT. TEST WHAT WORKS.",
        font=font(44, True), fill=(255, 255, 255))
hooks = [
    ("QUESTION", "Did you know 80% of\nviewers skip after 2s?", (90, 160, 255)),
    ("BOLD CLAIM", "This product should\nbe illegal to ignore.", (255, 120, 80)),
    ("CURIOSITY", "Nobody talks about\nthis buying trick...", (120, 220, 140)),
]
cw = 360
for i, (etq, txt, color) in enumerate(hooks):
    x0 = 60 + i * (cw + 40)
    d2.rounded_rectangle([x0, 140, x0 + cw, 560], 24, fill=(22, 28, 48),
                         outline=color, width=3)
    d2.text((x0 + 24, 170), etq, font=font(30, True), fill=color)
    y = 250
    for linea in txt.split("\n"):
        d2.text((x0 + 24, y), linea, font=font(32), fill=(235, 240, 250))
        y += 48
    d2.text((x0 + 24, 500), "hook " + str(i + 1), font=font(26),
            fill=(140, 150, 175))
d2.text((60, 610), "First seconds decide everything - different openings,",
        font=font(32), fill=(170, 180, 205))
d2.text((60, 655), "compare, and keep what converts.", font=font(32),
       fill=(170, 180, 205))
img2.save(os.path.join(HERE, "demo_2_hooks_test.png"), "PNG")

for f in ("demo_1_anatomia_ad.png", "demo_2_hooks_test.png"):
    p = os.path.join(HERE, f)
    print("OK", f, os.path.getsize(p), "bytes")
