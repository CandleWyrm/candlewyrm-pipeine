"""Vertical 30-second Shorts/Reels (1080x1920) cut from a chapter's paintings and score.

Each short: a 9:16 crop of one painting, centred on its subject, animated with the same effects as
the chapter, one short poem, an excerpt of the chapter's score, and a closing line pointing to the
full chapter. Usage: see chapters/<ch>/shorts_spec.py, which calls make_short() per item."""
import os, subprocess
import numpy as np
import scene_render as sr
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SW, SH, FPS, DUR = 1080, 1920, 24, 30
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M",
       "-pix_fmt", "yuv420p", "-r", str(FPS)]


def vertical_scene(path, cx, img_aspect=16 / 9, lights=(), rain_mask=None, beam=None, shimmer=None, **kw):
    """Scene cropped to 9:16 around painting x-fraction cx; feature positions given in full-painting fractions."""
    w = (9 / 16) / img_aspect  # crop width as a fraction of the painting width
    x0 = min(max(cx - w / 2, 0.0), 1.0 - w)
    rx = lambda fx: (fx - x0) / w
    sr.W, sr.H = SW, SH
    k = SH / 1080  # effect sizes were tuned for a 1080-tall frame
    return sr.Scene(path, crop=(x0, 0, x0 + w, 1), drift=kw.pop("drift", (14, 20)),
                    lights=[(rx(fx), fy, r * k, col, a, s) for (fx, fy, r, col, a, s) in lights],
                    rain_mask=(rx(rain_mask[0]), rain_mask[1], rain_mask[2]) if rain_mask else None,
                    beam=(rx(beam[0]), beam[1], beam[2] * k * 0.6, beam[3]) if beam else None,
                    shimmer=(max(0, rx(shimmer[0])), shimmer[1], min(1, rx(shimmer[2])), *shimmer[3:]) if shimmer else None,
                    **kw)


class Text:
    """Centred lines in Cinzel with a gold glow; fades in line by line, then out."""
    def __init__(self, lines, size, top, t_in, t_out, stagger=1.6, color=(248, 232, 196), dim=0.45):
        self.dim = dim  # how far the painting darkens behind the text
        font = ImageFont.truetype(sr.FONT, size)
        probe = ImageDraw.Draw(Image.new("L", (8, 8)))
        while size > 28 and max(probe.textlength(ln, font=font) for ln in lines) > SW * 0.86:
            size -= 2  # shrink until the longest line fits with margins
            font = ImageFont.truetype(sr.FONT, size)
        lh = int(size * 1.5)
        self.layers, self.t_in, self.t_out, self.stagger, self.color = [], t_in, t_out, stagger, np.array(color, np.float32)
        for i, ln in enumerate(lines):
            im = Image.new("L", (SW, lh + 60), 0)
            d = ImageDraw.Draw(im)
            d.text(((SW - d.textlength(ln, font=font)) / 2, 30), ln, font=font, fill=255)
            a = np.asarray(im, np.float32) / 255
            g = np.asarray(im.filter(ImageFilter.GaussianBlur(16)), np.float32) / 255
            self.layers.append((int(top * SH) + i * lh - 30, a, g))
        y0, y1 = int(top * SH) - 60, int(top * SH) + len(lines) * lh + 60
        yy = np.arange(SH)[:, None]; xx = np.arange(SW)[None, :]
        self.scrim = np.exp(-(((xx - SW / 2) / (SW * 0.55)) ** 2 + ((yy - (y0 + y1) / 2) / ((y1 - y0) * 0.7)) ** 2)).astype(np.float32)

    def apply(self, f, t):
        ease = lambda v: (lambda c: c * c * (3 - 2 * c))(min(max(v, 0.0), 1.0))
        out_k = ease((self.t_out - t) / 1.5)
        ks = [ease((t - self.t_in - self.stagger * i) / 1.8) * out_k for i in range(len(self.layers))]
        vis = max(ks)
        if vis <= 0:
            return f
        f *= (1 - self.dim * vis * self.scrim)[..., None]
        for (y, a, g), k in zip(self.layers, ks):
            if k > 0:
                reg = f[y:y + a.shape[0]]
                reg += g[..., None] * np.array([150, 105, 50], np.float32) * 0.7 * k
                reg[:] = reg * (1 - k * a[..., None]) + self.color * (k * a[..., None])
        return f


def make_short(out, scene, lines, score_wav, score_at, t_offset=0.0, top=0.16, size=50,
               outro=("Full chapter on Candlewyrm",), dim=0.45):
    poem = Text(lines, size, top, t_in=1.5, t_out=DUR - 4.5, dim=dim)
    tail = Text(list(outro), 34, 0.80, t_in=DUR - 4.0, t_out=DUR + 5, stagger=0.0, color=(225, 205, 160))
    tmp = out + ".v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SW}x{SH}",
                           "-r", str(FPS), "-i", "-", *ENC, "-an", tmp], stdin=subprocess.PIPE)
    for i in range(FPS * DUR):
        t = i / FPS
        f = scene.frame((t + t_offset) % sr.LOOP)
        f = tail.apply(poem.apply(f, t), t)
        g = min(1.0, t / 0.8, (DUR - t) / 1.2)
        if g < 1:
            f *= g
        ff.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-ss", str(score_at), "-t", str(DUR), "-i", score_wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-af", f"afade=t=in:d=1,afade=t=out:st={DUR - 2.5}:d=2.5", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(tmp)
    return out
