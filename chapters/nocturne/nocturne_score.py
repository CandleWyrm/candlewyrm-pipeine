"""The Nocturne: 150 minutes cut from the quiet passages of the three chapter scores, then 30 minutes of sea and a low drone.
Needs the rendered chapter scores. Usage: python3 nocturne_score.py <ch1.wav> <ch2.wav> <ch3.wav> <out.wav>

Left out: Chapter I 23-48 (the storm), Chapter II 27:30-33:30 (the whale's swell), Chapter III 24-43:30 (the storm).
Every passage is joined by a 12 s crossfade and held near one level, so nothing in it can wake anyone."""
import os, sys
import numpy as np
import soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "music"), os.path.join(HERE, "..", "ch1"), os.path.join(HERE, "..", "ch2"), os.path.join(HERE, "..", "ch3")]

SR, XF, TARGET, TOTAL = 44100, 12, -23.0, 9000
PARTS = [(1, 0, 1380), (1, 2880, 3390), (2, 0, 1650), (2, 2010, 3420), (3, 0, 1440), (3, 2610, 3480)]  # chapter, start s, end s
DRONE = [612, 612, 612]


def level(x, strength=0.75):
    """Slow riding of the fader: 40 s windows, at most 7 dB, never fast enough to hear."""
    hop = 5 * SR; n = len(x) // hop + 1
    p = np.array([(x[max(0, i * hop - 20 * SR):i * hop + 20 * SR: 4] ** 2).mean() for i in range(n + 1)])
    db = 10 * np.log10(p + 1e-9)
    g = np.clip((TARGET - db) * strength, -7, 7)
    g = np.convolve(np.pad(g, 3, mode="edge"), np.ones(7) / 7, "valid")
    for a in range(0, len(x), hop):
        e = min(a + hop, len(x)); i = a // hop
        x[a:e] *= (10 ** (np.linspace(g[i], g[i + 1], hop, endpoint=False)[: e - a] / 20)).astype(np.float32)[:, None]
    return x


def drone(k, dur):
    import music_engine as engine
    from ch1_score import sea
    from ch3_score import hum
    rng = np.random.default_rng(3100 + k)
    s = engine.Score(dur + 2)
    t = 0.0; i = 0
    while t < dur - 4:
        d = float(rng.uniform(15, 21)); k2 = min(d, dur - t)
        s.note("bass", "D2", t, k2, gain=0.22, attack=6, release=7)
        s.note("cellos", "D3", t + 2, k2, gain=0.13, attack=6, release=7, pan=-0.2)
        s.note("cellos", "A3" if i % 3 else "F#3", t + 5, k2, gain=0.07, attack=7, release=8, pan=0.25)
        hum(s, "A3" if i % 2 else "D3", t + 7, k2, 0.06, attack=6, release=8)
        t += d * 0.8; i += 1
    m = s.mix(dur, reverb=6.0, wet=0.5, warmth=2200)
    rms = float(np.sqrt((m ** 2).mean()))
    return m + sea(len(m), rms * 0.75, rng)


def main(wavs, out):
    ramp = np.linspace(0, np.pi / 2, XF * SR, dtype=np.float32)[:, None]
    up, down = np.sin(ramp), np.cos(ramp)
    tail = None; pos = 0; stats = []
    with sf.SoundFile(out, "w", SR, 2, subtype="PCM_16") as f:
        def write(x):
            nonlocal pos
            for a in range(0, len(x), 10 * SR):
                y = x[a:a + 10 * SR]; t = (pos + np.arange(len(y))) / SR
                g = 10 ** (-9 * np.clip((t - 7200) / 1700, 0, 1) / 20) * np.clip((TOTAL - t) / 90, 0, 1)
                y = y * g.astype(np.float32)[:, None]
                stats.append((pos / SR, float((y ** 2).mean()), float(np.abs(y).max())))
                f.write(np.clip(y, -0.95, 0.95)); pos += len(y)
        for i, part in enumerate(PARTS + DRONE):
            if isinstance(part, tuple):
                c, a, b = part
                x = sf.read(wavs[c - 1], start=a * SR, stop=b * SR, dtype="float32")[0]
            else:
                x = drone(i, part)[: part * SR].astype(np.float32)
            x = level(x)
            if tail is not None:
                x[: XF * SR] = x[: XF * SR] * up + tail * down
            tail = x[-XF * SR:].copy()
            write(x[: -XF * SR])
            print("part", i, part, "ends", round(pos / SR / 60, 2), flush=True)
            del x
        write(tail[: max(0, TOTAL * SR - pos)])
    m = np.array([[t // 60, p, k] for t, p, k in stats])
    print("seconds", pos / SR, "peak", m[:, 2].max().round(2))
    print("per-minute", [round(10 * float(np.log10(m[m[:, 0] == k, 1].mean() + 1e-9)), 1) for k in range(int(pos / SR // 60))])


if __name__ == "__main__":
    a = sys.argv[1:]; sys.argv = sys.argv[:1]  # the chapter modules read argv at import
    main(a[:3], a[3])
