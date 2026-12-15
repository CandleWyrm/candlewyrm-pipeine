"""Chapter II thumbnail, matching Chapter I's: darkened left side, CHAPTER N / title / THE JOURNEYMAN."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
W, H = 1280, 720
im = Image.open(f"{R}/assets/ch2/beat4.jpg").convert("RGB"); w, h = im.size
im = im.crop((int(.2 * w), int(.02 * h), w, int(.82 * h) + int(.02 * h))).resize((W, H), Image.LANCZOS)
a = np.asarray(im, np.float32); blur = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), np.float32)
x = np.linspace(0, 1, W)[None, :, None]
k = np.clip((0.56 - x) / 0.3, 0, 1) ** 1.2
a = a * 1.15 * (1 - k) + blur * k * 0.38
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
glow = Image.new("RGB", (W, H)); txt = Image.new("L", (W, H))
g, t = ImageDraw.Draw(glow), ImageDraw.Draw(txt)
F = lambda s: ImageFont.truetype(f"{R}/fonts/Cinzel-500.ttf", s)
for y, s, size in [(170, "Chapter II".upper(), 42), (226, "Sanctuary", 92), (322, "in the Dark", 80), (440, "THE JOURNEYMAN", 31)]:
    t.text((64, y), s, font=F(size), fill=255); g.text((64, y), s, font=F(size), fill=(150, 105, 50))
t.rectangle((66, 490, 320, 491), fill=190)
im = Image.fromarray(np.clip(np.asarray(im, np.float32) + np.asarray(glow.filter(ImageFilter.GaussianBlur(14)), np.float32) * 0.6, 0, 255).astype(np.uint8))
im.paste(Image.new("RGB", (W, H), (248, 232, 196)), (0, 0), txt)
im.save(f"{R}/assets/ch2/thumbnail.jpg", quality=93)
