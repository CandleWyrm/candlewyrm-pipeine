"""Nocturne thumbnail, matching Chapter I's: darkened left side, CHAPTER N / title / THE JOURNEYMAN."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
W, H = 1280, 720
im = Image.open(f"{R}/assets/ch2/beat1.jpg").convert("RGB"); w, h = im.size
im = im.crop((int(.1 * w), int(.06 * h), int(.95 * w), int(.91 * h))).resize((W, H), Image.LANCZOS)
a = np.asarray(im, np.float32); blur = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), np.float32)
x = np.linspace(0, 1, W)[None, :, None]
k = np.clip((0.56 - x) / 0.3, 0, 1) ** 1.2
a = a * 1.3 * (1 - k) + blur * k * 0.38
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
glow = Image.new("RGB", (W, H)); txt = Image.new("L", (W, H))
g, t = ImageDraw.Draw(glow), ImageDraw.Draw(txt)
F = lambda s: ImageFont.truetype(f"{R}/fonts/Cinzel-500.ttf", s)
for y, s, size in [(170, "THE COMPLETE CHRONICLE", 34), (226, "The Journeyman", 60), (312, "Nocturne", 88), (440, "2½ HOURS FOR SLEEP", 31)]:
    t.text((64, y), s, font=F(size), fill=255); g.text((64, y), s, font=F(size), fill=(150, 105, 50))
t.rectangle((66, 490, 320, 491), fill=190)
im = Image.fromarray(np.clip(np.asarray(im, np.float32) + np.asarray(glow.filter(ImageFilter.GaussianBlur(14)), np.float32) * 0.6, 0, 255).astype(np.uint8))
im.paste(Image.new("RGB", (W, H), (248, 232, 196)), (0, 0), txt)
im.save(f"{R}/assets/nocturne/thumbnail.jpg", quality=93)
