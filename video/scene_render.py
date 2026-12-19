"""Candlewyrm scene animator.

Turns one painting into a seamless 60-second loop (24 fps, 1920x1080): slow drift, layered rain,
mist, flickering lights, a sweeping lighthouse beam, lightning, water shimmer. Every effect is
periodic in 60 s, so loops can be concatenated without seams. A segment can also carry a poem,
a crossfade in from the previous scene, or a fade from/to black.
"""
import math, subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, LOOP = 1920, 1080, 24, 60
N = FPS * LOOP
FONT = "/home/claude/fonts/Cinzel-500.ttf"
ENC = ["-c:v", "libx264", "-preset", "medium", "-b:v", "700k", "-maxrate", "800k", "-bufsize", "1600k",  # hour = ~375 MB with 128k audio (chat delivery cap is 400 MB)
       "-pix_fmt", "yuv420p", "-g", "240", "-r", str(FPS), "-an"]
TAU = 2 * math.pi


def per(t, f, ph=0.0):
    """Periodic sine with an integer number of cycles per loop (seamless)."""
    return math.sin(TAU * f * t / LOOP + ph)


def tex_noise(h, w, cell, seed, octaves=3):
    """Noise that tiles seamlessly left-to-right (period = w), for scrolling mist and glitter."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        c = max(2, cell >> o)
        cols = max(1, w // c)
        small = rng.random((h // c + 2, cols)).astype(np.float32)
        small = np.concatenate([small[:, -2:], small, small[:, :3]], 1)  # wrap padding
        big = cv2.resize(small, ((cols + 5) * c, (h // c + 2) * c), interpolation=cv2.INTER_CUBIC)
        out += amp * big[:h, 2 * c:2 * c + w]; tot += amp; amp *= 0.5
    return out / tot


def rain_texture(seed, count, length, bright, width, blur, slant=0.18):
    """Rain on a 2-screen-tall canvas, tiled 2x2 so any window slice wraps seamlessly."""
    rng = np.random.default_rng(seed)
    th, tw = 2 * H, W
    img = np.zeros((th, tw), np.uint8)
    for _ in range(count):
        x, y = rng.integers(0, tw), rng.integers(0, th)
        L = int(length * rng.uniform(0.6, 1.3))
        v = int(bright * rng.uniform(0.4, 1.0))
        for ox in (-tw, 0, tw):
            for oy in (-th, 0, th):
                cv2.line(img, (x + ox, y + oy), (int(x + ox - slant * L), y + oy + L), v, width, cv2.LINE_AA)
    img = cv2.GaussianBlur(img, (0, 0), blur)
    t = img.astype(np.float32) / 255
    return np.tile(t, (2, 2))


class Scene:
    def __init__(self, path, crop=None, grade=(1, 1, 1), bright=1.0, drift=(28, 14), rain=0, mist=0.0,
                 lights=(), beam=None, flashes=(), distant=None, shimmer=None, rain_mask=None, twinkle=None, flash=1.0):
        img = Image.open(path).convert("RGB")
        if crop:
            w0, h0 = img.size
            img = img.crop((int(crop[0] * w0), int(crop[1] * h0), int(crop[2] * w0), int(crop[3] * h0)))
        S = 1.07
        self.base = np.asarray(img.resize((int(W * S), int(H * S)), Image.LANCZOS), np.float32)
        self.base *= np.array(grade, np.float32) * bright
        self.drift = drift
        self.rain = rain
        if rain:
            self.rt = [rain_texture(11, 900, 60, 200, 1, 1.2), rain_texture(12, 2200, 26, 120, 1, 0.9)]
        self.rain_mask = rain_mask  # optional (cx, cy, r) in frame fractions: rain only inside a window
        if rain_mask:
            yy, xx = np.mgrid[0:H, 0:W]
            cx, cy, r = rain_mask
            d = np.sqrt((xx - cx * W) ** 2 + (yy - cy * H) ** 2)
            self.rmask = np.clip((r * H - d) / 6, 0, 1).astype(np.float32)
        self.mist = mist
        if mist:
            n = tex_noise(H, W, 240, 7)
            self.mist_tex = np.tile(n, (1, 2))
            yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
            self.mist_band = np.clip((yy - 0.45) / 0.35, 0, 1) ** 1.5
        # twinkle = (x0, y0, x1, y1, strength, blur px): small bright details in that region of the
        # painting (stars, glowing water) brighten and dim in six independent groups.
        self.twinkle = twinkle
        if twinkle:
            bh, bw = self.base.shape[:2]
            self.tw_box = [int(v) for v in (twinkle[0] * bw, twinkle[1] * bh, twinkle[2] * bw, twinkle[3] * bh)]
            x0, y0, x1, y1 = self.tw_box
            lum = self.base[y0:y1, x0:x1].max(2)
            det = np.clip((lum - cv2.GaussianBlur(lum, (0, 0), twinkle[5]) - 18) / 60, 0, 1)
            det = cv2.GaussianBlur(det, (0, 0), 1.5)
            edge = np.clip(np.minimum(np.arange(y1 - y0), np.arange(y1 - y0)[::-1]) / 40, 0, 1)[:, None]
            ph = tex_noise(y1 - y0, x1 - x0, 36, 21, 1)
            ph = np.argsort(np.argsort(ph[::8, ::8].ravel())).reshape(ph[::8, ::8].shape) / ph[::8, ::8].size
            ph = cv2.resize(ph.astype(np.float32), (x1 - x0, y1 - y0)) * 6
            self.tw_maps = [(det * edge * np.clip(1 - np.abs(ph - g - 0.5), 0, 1) * twinkle[4]).astype(np.float32) for g in range(6)]
        self.lights = []
        for (fx, fy, r, col, amp, fseed) in lights:  # (x, y, radius px, rgb, flicker amount, seed)
            k = int(r * 3)
            yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
            g = np.exp(-(xx ** 2 + yy ** 2) / (2 * r * r)).astype(np.float32)[..., None] * np.array(col, np.float32)
            self.lights.append((fx, fy, k, g, amp, fseed))
        self.beam = beam  # (x, y, length px, strength)
        self.flash = flash  # lightning strength; lower it on bright paintings so they don't wash out
        self.flashes = flashes  # loop times of full-frame lightning
        self.distant = distant  # (x, y, radius, times): faint lightning glow in one area
        self.shimmer = shimmer  # (x0, y0, x1, y1[, strength=1]) frame fractions: water glitter region
        if shimmer:
            self.sh_k = 0.35 * (shimmer[4] if len(shimmer) > 4 else 1.0)  # bright daytime water needs less
            hgt = int(shimmer[3] * H) - int(shimmer[1] * H)
            self.sh_edge = np.clip(np.arange(hgt) / 110, 0, 1).astype(np.float32) if shimmer[1] > 0 else np.ones(hgt, np.float32)
            self.sh_tex = np.tile(tex_noise(H, W, 6, 9, 2), (1, 2))
        if distant:
            x, y, r, _ = distant
            yy, xx = np.mgrid[0:H, 0:W]
            self.dist_map = np.exp(-(((xx - x * W) ** 2 + (yy - y * H) ** 2) / (2 * (r * W) ** 2))).astype(np.float32)

    def frame(self, t):
        ox = (self.base.shape[1] - W) / 2 + self.drift[0] * per(t, 1)
        oy = (self.base.shape[0] - H) / 2 + self.drift[1] * per(t, 1, 1.3)
        M = np.float32([[1, 0, -ox], [0, 1, -oy]])
        base = self.base
        if self.twinkle:
            x0, y0, x1, y1 = self.tw_box
            mod = sum(m * per(t, (7, 11, 9, 14, 10, 13)[g], 1.7 * g) for g, m in enumerate(self.tw_maps))
            base = base.copy()
            base[y0:y1, x0:x1] *= (1 + mod)[..., None]
        f = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if self.mist:
            sx = int((W * 2 / LOOP * t)) % W  # two screen-widths per loop
            m = self.mist_tex[:, sx:sx + W] * self.mist_band
            f += (m * self.mist * 90)[..., None] * np.array([0.8, 0.85, 0.95], np.float32)
        bw, bh = self.base.shape[1], self.base.shape[0]
        P = lambda fx, fy: (int(round(fx * bw - ox)), int(round(fy * bh - oy)))
        for (fx_, fy_, k, g, amp, s) in self.lights:
            x, y = P(fx_, fy_)
            fl = 1.0 + amp * (0.5 * per(t, 37, s) + 0.3 * per(t, 53, 2 * s) + 0.2 * per(t, 97, 3 * s))
            y0, y1, x0, x1 = max(0, y - k), min(H, y + k + 1), max(0, x - k), min(W, x + k + 1)
            f[y0:y1, x0:x1] += g[y0 - (y - k):y1 - (y - k), x0 - (x - k):x1 - (x - k)] * fl
        if self.beam:
            bx, by, L, strength = self.beam
            ang = TAU * 5 * t / LOOP  # 5 sweeps per loop (12 s each)
            c = math.cos(ang)
            small = np.zeros((H // 4, W // 4), np.float32)
            bxp, byp = P(bx, by)
            px, py = bxp / 4, byp / 4
            tip = px + c * L / 4
            spread = (8 + 20 * abs(c)) / 4 * 4
            pts = np.array([[px, py - 1], [tip, py - spread], [tip, py + spread * 0.6], [px, py + 1]], np.int32)
            cv2.fillPoly(small, [pts], 1.0)
            small = cv2.GaussianBlur(small, (0, 0), 6)
            big = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
            f += (big * strength * (0.35 + 0.65 * abs(c)))[..., None] * np.array([1.0, 0.9, 0.65], np.float32)
        if self.shimmer:
            x0, y0, x1, y1 = [int(v) for v in (self.shimmer[0] * W, self.shimmer[1] * H, self.shimmer[2] * W, self.shimmer[3] * H)]
            sx = int(W * 2 / LOOP * t) % W
            n = self.sh_tex[y0:y1, sx + x0:sx + x1]
            reg = f[y0:y1, x0:x1]
            lum = reg.mean(2, keepdims=True) / 255
            reg *= 1 + self.sh_k * self.sh_edge[:, None, None] * (n[..., None] - 0.5) * np.clip(lum * 2, 0, 1)
        if self.rain:
            layers = []
            for i, (tex, k) in enumerate(zip(self.rt, (8, 5))):
                oy_ = int((k * 2 * H / LOOP) * t) % (2 * H)
                ox_ = int(((k // 4 + 1) * W / LOOP) * t) % W
                layers.append(tex[2 * H - oy_:2 * H - oy_ + H, ox_:ox_ + W] * (1.0 if i == 0 else 0.7))
            r = (layers[0] + layers[1]) * self.rain * 140
            if self.rain_mask:
                r = r * self.rmask
            f += r[..., None] * np.array([0.85, 0.9, 1.0], np.float32)
        fl = 0.0
        for t0 in self.flashes:
            d = (t - t0) % LOOP
            fl += (math.exp(-d / 0.12) + 0.6 * math.exp(-max(0, d - 0.22) / 0.1) * (d > 0.22)) if d < 1.5 else 0
        if self.distant:
            x, y, r, times = self.distant
            dl = sum(math.exp(-((t - t0) % LOOP) / 0.15) if (t - t0) % LOOP < 1 else 0 for t0 in times)
            if dl > 0.01:
                f += (self.dist_map * dl * 110)[..., None] * np.array([0.8, 0.85, 1.0], np.float32)
        fl *= self.flash
        if fl > 0.01:
            f = f * (1 + 0.9 * fl) + 30 * fl * np.array([0.8, 0.88, 1.0], np.float32)
        return f


class Poem:
    def __init__(self, lines, size=56, top=0.11, cx=0.5, dim=0.4):  # cx = horizontal centre, to keep clear of a subject
        self.dim = dim  # how far the painting darkens behind the text
        font = ImageFont.truetype(FONT, size)
        self.layers = []
        lh = int(size * 1.55)
        for i, ln in enumerate(lines):
            im = Image.new("L", (W, lh + 60), 0)
            d = ImageDraw.Draw(im)
            tw = d.textlength(ln, font=font)
            d.text((W * cx - tw / 2, 30), ln, font=font, fill=255)
            a = np.asarray(im, np.float32) / 255
            g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
            g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
            self.layers.append((int(top * H) + i * lh - 30, a, g1, g2))
        y0 = int(top * H) - 40; y1 = int(top * H) + len(lines) * lh + 40
        yy, xx = np.mgrid[0:H, 0:W]
        self.scrim = np.exp(-(((xx - W * cx) / (W * 0.33)) ** 2 + ((yy - (y0 + y1) / 2) / ((y1 - y0) * 0.75)) ** 2)).astype(np.float32)

    def apply(self, f, t):
        def ease(v):
            v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)
        out_k = ease((56 - t) / 4)
        ks = [ease((t - 4 - 2.6 * i) / 2.8) * out_k for i in range(len(self.layers))]
        vis = max(ks) if ks else 0
        if vis <= 0:
            return f
        f *= (1 - self.dim * vis * self.scrim)[..., None]
        for (y, a, g1, g2), k in zip(self.layers, ks):
            if k <= 0:
                continue
            lift = int((1 - ease((t - 4) / 3)) * 10)
            y = y + lift
            h = a.shape[0]
            reg = f[y:y + h]
            reg += (g2[..., None] * np.array([140, 100, 50], np.float32) * 0.8 + g1[..., None] * np.array([190, 150, 85], np.float32) * 0.45) * k
            reg[:] = reg * (1 - k * a[..., None]) + np.array([248, 232, 196], np.float32) * (k * a[..., None])
        return f


def render_segment(out, scene, poem=None, prev=None, fade_in=0.0, fade_out=0.0, xfade=6.0):
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", *ENC, out + ".part.mp4"], stdin=subprocess.PIPE)
    for i in range(N):
        t = i / FPS
        f = scene.frame(t)
        if prev is not None and t < xfade:
            w = t / xfade; w = w * w * (3 - 2 * w)
            f = f * w + prev.frame(t) * (1 - w)
        if poem:
            f = poem.apply(f, t)
        g = 1.0
        if fade_in:
            g *= min(1.0, t / fade_in)
        if fade_out:
            g *= min(1.0, (LOOP - t) / fade_out)
        if g < 1:
            f *= g
        ff.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
    import os
    os.replace(out + ".part.mp4", out)
    return out
