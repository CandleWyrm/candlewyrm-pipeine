"""Chronicle I, Chapter II: Sanctuary in the Dark — 60-minute score. No storm; the peak is awe.

Arc (minutes): A 0-12 the Milky Way (piano, long drones, space) · B 12-24 the cabin (solo cello line over
piano), then from 18 the fog (static violas, a far horn) · C 24-36 the whale (slow swell of strings and
horns cresting just before minute 31, then near-silence) · D 36-48 the burning wake (harp, high shimmering
violins) · E 48-60 settled (theme in the cellos, warm violas, piano alone at the end).
One theme runs through all five sections. Writes ch2_score.wav."""
import os, sys
import numpy as np
import soundfile as sf
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", d) for d in ("music", "video")]
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ch1"))
import music_engine as engine
from music_engine import Score, SR, note_to_midi, pitched
from ch1_score import sea

BAR = 7.5
BEAT = BAR / 4
SEC = 12 * 60
OUT = sys.argv[1] if len(sys.argv) > 1 else "ch2_score.wav"

CH = {  # bass, cellos, violas, violins; open voicings with soft added notes instead of the dominant's bite
    "Dm": ("D2", ["D3", "A3", "F4"], ["A3", "E4"], ["F4", "A4"]),
    "Bb": ("A#1", ["D3", "F3", "A#3"], ["A3", "D4"], ["F4", "A4"]),
    "F": ("F2", ["C3", "F3", "A3"], ["A3", "C4"], ["F4", "A4"]),
    "C": ("C2", ["C3", "G3", "E4"], ["G3", "D4"], ["E4", "G4"]),
    "Gm": ("G1", ["D3", "G3", "A#3"], ["A#3", "D4"], ["F4", "A#4"]),
    "Am": ("A1", ["C3", "E3", "A3"], ["A3", "E4"], ["E4", "G4"]),
}
ARP = {"Dm": ["D3", "A3", "D4", "F4", "A4", "E5"], "Bb": ["A#2", "F3", "D4", "F4", "A4", "D5"],
       "F": ["F3", "C4", "F4", "A4", "C5", "G5"], "C": ["C3", "G3", "E4", "G4", "D5", "E5"],
       "Gm": ["G2", "D3", "A#3", "F4", "A#4", "D5"], "Am": ["A2", "E3", "C4", "E4", "G4", "C5"]}
# The theme: (beat, note) per bar, two 8-bar halves
TH1 = (["Dm", "Bb", "F", "C", "Dm", "Gm", "Bb", "Am"],
       [[(0, "A4"), (2, "D5"), (3, "C5")], [(0, "F4"), (2, "G4"), (3, "A4")], [(0, "C5"), (2.5, "A4")], [(0, "G4"), (3, "E4")],
        [(0, "F4"), (1.5, "A4"), (3, "D5")], [(0, "A#4"), (2.5, "G4")], [(0, "F4"), (1, "D4"), (2, "F4")], [(0, "E4")]])
TH2 = (["Bb", "F", "Gm", "Dm", "Bb", "C", "Dm", "Dm"],
       [[(0, "D5"), (2, "F5"), (3, "E5")], [(0, "C5"), (3, "A4")], [(0, "A#4"), (2, "D5"), (3, "C5")], [(0, "A4")],
        [(0, "F4"), (1.5, "G4"), (3, "A4")], [(0, "G4"), (2, "E4")], [(0, "F4"), (2, "E4")], [(0, "D4")]])
R1 = (["Dm", "Dm", "Bb", "Bb", "F", "F", "C", "Am"], None)  # rests: harmony only
R2 = (["Dm", "Dm", "Gm", "Gm", "Bb", "Bb", "Dm", "Dm"], None)
FOG = (["Dm", "Dm", "Dm", "Dm", "Bb", "Bb", "Dm", "Dm"], None)


def blocks(*bl):
    return [(ch, (b[1][i] if b[1] else [])) for b in bl for i, ch in enumerate(b[0])]


def held(bars):
    """Flatten theme bars to (time s, midi, duration s), each note held until the next one."""
    ev = [(i * BAR + b * BEAT, note_to_midi(n)) for i, (_, ns) in enumerate(bars) for b, n in ns]
    out = []
    for j, (t, m) in enumerate(ev):
        nxt = ev[j + 1][0] if j + 1 < len(ev) else t + BAR
        out.append((t, m, min(nxt - t, 1.4 * BAR)))
    return out


def piano(s, rng, t, n, g, ring=10.0, pan=-0.1, soft=2600):
    s.pluck("piano", n, max(0, t + rng.normal(0, 0.025)), gain=g * rng.uniform(0.88, 1.08), ring=ring, pan=pan, soft=soft)


def drones(s, bars, cel=0.0, bass=0.0, vla=0.0, vln=0.0, env=lambda b: 1.0, loud=lambda b: False):
    """Bar-long chords with slow overlapping bows, so the harmony breathes instead of striking."""
    for b, (ch, _) in enumerate(bars):
        c = CH[ch]; t = b * BAR; k = env(b)
        if k <= 0.01:
            continue
        if bass:
            s.note("bass", c[0], t, BAR, gain=bass * k, attack=1.8, release=3.0, loud=loud(b))
        if cel:
            s.chord("cellos", c[1], t, BAR, gain=cel * k, attack=2.6, release=3.4)
        if vla:
            s.chord("violas", c[2], t, BAR, gain=vla * k, attack=3.0, release=3.6)
        if vln:
            s.chord("violins", c[3], t, BAR, gain=vln * k, attack=3.2, release=3.8)


def stars(s, rng, bars, g, inst="piano", prob=0.5):
    """Single high notes, far apart: the sky answering."""
    for b, (ch, ns) in enumerate(bars):
        if not ns and rng.random() < prob:
            n = note_to_midi(ARP[ch][rng.integers(3, 6)]) + (12 if rng.random() < 0.5 else 0)
            t = b * BAR + BEAT * rng.choice([0.5, 1, 1.5, 2, 2.5])
            if inst == "piano":
                piano(s, rng, t, n, g, ring=11, pan=rng.uniform(-0.5, 0.5), soft=2200)
            else:
                s.pluck(inst, n, t, gain=g, ring=8, pan=rng.uniform(-0.5, 0.5), soft=2200)


def section_A(rng):
    s = Score(SEC + 10)
    bars = blocks(R1, TH1, R2, TH2, R1, TH1, TH2, R2, TH1, R1, TH2, R2)
    drones(s, bars, cel=0.12, bass=0.2, env=lambda b: min(1, (b + 2) / 6))
    drones(s, bars, vla=0.055, env=lambda b: 1.0 if 40 <= b < 88 else 0.0)
    for t, m, d in held(bars):
        piano(s, rng, t, m, 0.42, ring=12)
    for b in range(8, 96, 2):
        ch = bars[b][0]
        piano(s, rng, b * BAR, ARP[ch][0], 0.26, ring=13, pan=-0.2)
        piano(s, rng, b * BAR + 0.5 * BEAT, ARP[ch][1], 0.19, ring=12, pan=-0.15)
    stars(s, rng, bars, 0.2, prob=0.55)
    return s


def section_B(rng):
    s = Score(SEC + 10)
    cabin = blocks(TH1, R2, TH2, TH1, R1, TH2)          # 12-18 min
    fog = blocks(FOG, R2, FOG, TH1, FOG, R2)            # 18-24 min
    bars = cabin + fog
    drones(s, bars, cel=0.1, bass=0.19, env=lambda b: 1.0 if b < 48 else 0.85)
    # cabin: cello sings the theme an octave down, piano rocks gently under it
    for t, m, d in held(cabin):
        s.note("cellos", m - 12, t, d + 0.3, gain=0.25, attack=0.8, release=2.4, pan=0.15)
    for b, (ch, _) in enumerate(cabin):
        for j, (bt, i) in enumerate([(0, 0), (1, 1), (2, 3), (3, 2)]):
            piano(s, rng, (b * 4 + bt) * BEAT, ARP[ch][i], 0.25 if j == 0 else 0.17, ring=9, pan=-0.2 + 0.12 * j)
    # fog: violas hang still, a far horn every fourth bar, theme only as piano fragments
    f0 = 48 * BAR
    for b in range(0, 48):
        ch = fog[b][0]; t = f0 + b * BAR
        s.chord("violas", CH[ch][2], t, BAR, gain=0.085, attack=3.2, release=3.8)
        if b % 2 == 0:
            s.note("violins", "A4", t, 2 * BAR, gain=0.035, attack=5, release=5, pan=-0.3)
        if b % 8 == 2:
            s.note("horn", "D3", t, 1.2 * BAR, gain=0.17, attack=2.2, release=5, pan=0.35)
        if b % 8 == 4:
            s.note("horn", "A2", t, 1.2 * BAR, gain=0.15, attack=2.2, release=5, pan=0.35)
        if b % 2 == 0:
            piano(s, rng, t, ARP[ch][0], 0.22, ring=13, pan=-0.2)
    for t, m, d in held(fog):
        piano(s, rng, f0 + t, m, 0.36, ring=13)
    for b, (ch, ns) in enumerate(fog):
        if not ns and b % 4 == 1:
            for j, n in enumerate(["A4", "F4", "E4"]):
                piano(s, rng, f0 + b * BAR + (1 + 1.5 * j) * BEAT, n, 0.25 - 0.04 * j, ring=12, pan=0.2)
    return s


def whale_call(s, t, root, curve, dur, g, pan):
    """A low bowed tone bent like a distant whale: `curve` = semitone offsets across the call."""
    x = pitched("cellos", note_to_midi(root), False)
    n = int(dur * SR)
    semis = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(curve)), curve)
    k = np.hanning(int(0.8 * SR)); semis = np.convolve(np.pad(semis, len(k) // 2, mode="edge"), k / k.sum(), "same")[len(k) // 2:][:n]
    pos = int(0.8 * SR) + np.cumsum(2 ** (semis / 12))
    pos = pos[pos < len(x) - 2]; n = len(pos); i = np.arange(len(x))
    y = np.stack([np.interp(pos, i, x[:, c]) for c in range(2)], 1)
    u = np.linspace(0, 1, n)
    y *= (np.sin(np.pi * u) ** 1.2 * g)[:, None]
    y[:, 0] *= (1 - pan) ** 0.5; y[:, 1] *= (1 + pan) ** 0.5
    a = int(t * SR); s.buf[a:a + n] += y.astype(np.float32)


PEAK = 54.5  # bar of the crest inside section C = 30:49


def section_C(rng):
    s = Score(SEC + 10)
    rise = blocks(FOG, R2, TH1, R1, TH2, (["Dm", "Bb", "F", "C", "Dm", "Bb", "F", "C"], None))      # 24-30
    crest = blocks(TH1, TH2)                                                                           # 30-32
    after = blocks(FOG, TH1, R2, TH2)                                                                 # 32-36
    bars = rise + crest + after
    swell = lambda b: float(np.exp(-((b + 0.5 - PEAK) / (11.0 if b < PEAK else 4.0)) ** 2))
    drones(s, bars, cel=0.1, bass=0.2, env=lambda b: (1 + 0.5 * swell(b)) if b < 60 or b > 66 else 0.75, loud=lambda b: swell(b) > 0.5)
    drones(s, bars, vla=0.1, vln=0.085, env=swell)
    for b, (ch, _) in enumerate(bars):
        k = swell(b); t = b * BAR
        if k > 0.08:  # the vast thing rising: low octaves, then horns opening above them
            lo = note_to_midi(CH[ch][0])
            s.note("cellos", lo + (12 if lo < 36 else 0), t, BAR, gain=0.22 * k, attack=1.6, release=3.5, loud=True)
            s.note("bass", lo + 12, t, BAR, gain=0.16 * k, attack=1.6, release=3.5, loud=True, pan=-0.2)
            s.chord("horn", CH[ch][1][:2], t, BAR, gain=0.11 * k, attack=2.4, release=3.5)
    off = 48 * BAR
    for t, m, d in held(crest):  # theme in horns and violins at the crest
        k = swell((off + t) / BAR) * min(1.0, 0.35 + t / (5 * BAR))  # the melody opens gradually
        if k > 0.05:
            s.note("horn", m - 12, off + t, d + 0.3, gain=0.26 * k, attack=0.9, release=2.6, loud=k > 0.6, pan=0.1)
            s.note("violins", m, off + t, d + 0.3, gain=0.17 * k, attack=1.0, release=2.6, pan=-0.2)
    for t, m, d in held(rise):
        piano(s, rng, t, m, 0.38, ring=12)
    for t, m, d in held(after):
        piano(s, rng, 64 * BAR + t, m, 0.38, ring=13)
    for b, (ch, _) in enumerate(bars):
        if b % 2 == 0 and not 60 <= b < 66:
            piano(s, rng, b * BAR, ARP[ch][0], 0.24, ring=13, pan=-0.2)
            piano(s, rng, b * BAR + BEAT, ARP[ch][1], 0.16, ring=12, pan=-0.1)
    calls = [(26, "D3", [0, 3, 5, 0], 9, 0.17), (33, "A2", [0, 2, 7, 5], 9, 0.18), (42.5, "D3", [0, 5, 3, -2], 10, 0.2),
             (61, "D3", [5, 3, 0, -5], 10, 0.2), (66, "A2", [3, 5, 0, -2], 9, 0.14), (74, "A2", [2, 3, 0, -4], 9, 0.1)]
    for b, root, cv, dur, g in calls:
        whale_call(s, b * BAR, root, cv, dur, g, float(rng.uniform(-0.4, 0.4)))
    return s


def section_D(rng):
    s = Score(SEC + 10)
    bars = blocks(R1, TH2, TH1, R2, TH2, R1, TH1, TH2, R2, TH1, TH2, R1)
    lvl = lambda b: min(1.0, (b + 2) / 10) * (1.0 if b < 84 else max(0.3, 1 - (b - 84) / 14))
    drones(s, bars, cel=0.1, bass=0.19)
    drones(s, bars, vla=0.05, env=lvl)
    for b, (ch, _) in enumerate(bars):
        t = b * BAR; k = lvl(b)
        tops = [note_to_midi(n) + 12 for n in CH[ch][3]]
        s.chord("violins_trem", tops, t, BAR, gain=0.04 * k, attack=3, release=3.5)
        up = [0, 1, 2, 3, 4, 5, 4, 3] if b % 2 == 0 else [1, 2, 3, 4, 5, 4, 3, 2]
        for j, i in enumerate(up):  # rippling harp: the light in the water
            if rng.random() < 0.9:
                m = note_to_midi(ARP[ch][i]) + (12 if b % 16 >= 8 else 0)
                s.pluck("harp", m, t + j * BEAT / 2 + abs(rng.normal(0, 0.02)), gain=(0.13 + 0.05 * (j == 0)) * k, ring=7,
                        pan=-0.45 + 0.9 * j / 7, soft=2800)
        if b % 2 == 0:
            piano(s, rng, t, ARP[ch][0], 0.2, ring=13, pan=-0.2)
    for t, m, d in held(bars):
        k = lvl(t / BAR)
        if (t // (8 * BAR)) % 2 == 1:
            s.note("violins", m + 12 if m < 72 else m, t, d + 0.3, gain=0.1 * k, attack=1.2, release=2.8, pan=-0.2)
            piano(s, rng, t, m, 0.27, ring=12)
        else:
            piano(s, rng, t, m + 12, 0.27, ring=11, pan=0.15, soft=2300)
    stars(s, rng, bars, 0.14, prob=0.6)
    return s


def section_E(rng):
    s = Score(SEC + 10)
    bars = blocks(R1, TH1, TH2, R1, TH1, TH2, R2, TH1, TH2, R2, TH2, (["Bb", "F", "Dm", "Dm", "Dm", "Dm", "Dm", "Dm"], None))
    fade = lambda b: 1.0 if b < 74 else max(0.0, 1 - (b - 74) / 18)
    drones(s, bars, cel=0.115, bass=0.2, env=lambda b: 0.35 + 0.65 * fade(b) if b < 94 else 0.0)
    drones(s, bars, vla=0.075, env=fade)
    drones(s, bars, vln=0.03, env=lambda b: fade(b) if 32 <= b < 72 else 0.0)
    for t, m, d in held(bars):
        b = t / BAR
        if b < 24 or b >= 80:
            piano(s, rng, t, m, 0.4 if b < 24 else 0.34, ring=13)
        else:  # the weight that holds him steady: cellos carry it, piano answers an octave up
            s.note("cellos", m - 12, t, d + 0.3, gain=0.26 * fade(b), attack=0.8, release=2.5, pan=0.12)
            if b >= 40:
                piano(s, rng, t, m, 0.22, ring=12)
    for b in range(0, 94):
        ch = bars[b][0]
        if b < 80:
            for bt, i, g in [(0, 0, 0.23), (1, 1, 0.14), (2, 2, 0.14)]:
                piano(s, rng, (4 * b + bt) * BEAT, ARP[ch][i], g, ring=10, pan=-0.2 + 0.1 * bt)
        elif b % 2 == 0:
            piano(s, rng, b * BAR, ARP[ch][0], 0.22, ring=13, pan=-0.2)
    for b, n, g in [(90, "A4", 0.28), (91, "F4", 0.24), (92, "E4", 0.2), (93, "D4", 0.2)]:
        piano(s, rng, b * BAR, n, g, ring=13)
    return s


if __name__ == "__main__":
    rng = np.random.default_rng(1802)
    n = 60 * 60 * SR
    total = np.zeros((n + 12 * SR, 2), np.float32)
    only = sys.argv[2] if len(sys.argv) > 2 else "ABCDE"
    ref = None
    for i, (name, fn, sea_lvl) in enumerate([("A", section_A, 0.3), ("B", section_B, 0.25), ("C", section_C, 0.32),
                                              ("D", section_D, 0.28), ("E", section_E, 0.32)]):
        if name not in only:
            continue
        s = fn(rng)
        for cached in (engine.load, engine.pitched, engine.plucked):
            cached.cache_clear()  # samples are reloaded per section; keeps memory near 3 GB
        m = s.mix(SEC + 10, reverb=5.0, wet=0.5)
        del s
        rms = float(np.sqrt((m[: SEC * SR] ** 2).mean()))
        ref = ref or rms
        if name == "E":
            m *= 0.82  # the close settles a little under the rest
        m += sea(len(m), ref * sea_lvl, rng)
        # fade the sea tail so sections overlap without a step
        x = 10 * SR; r = np.linspace(0, 1, x, dtype=np.float32)[:, None]
        m[-x:] *= 1 - r
        if i:
            m[: 2 * SR] *= np.linspace(0, 1, 2 * SR, dtype=np.float32)[:, None] ** 0.5
        a = i * SEC * SR; e = min(a + len(m), len(total))
        total[a:e] += m[: e - a]
        print(name, "rms", round(20 * np.log10(rms + 1e-9), 1), flush=True)
        del m
    total = total[:n]
    a, b = 6 * SR, 25 * SR
    total[:a] *= (np.arange(a, dtype=np.float32) / a)[:, None]
    total[n - b:] *= (np.arange(b, 0, -1, dtype=np.float32) / b)[:, None]
    mins = np.array([np.sqrt((total[k * 60 * SR:(k + 1) * 60 * SR] ** 2).mean()) for k in range(60)])
    peak = max(float(np.abs(total[k * 60 * SR:(k + 1) * 60 * SR]).max()) for k in range(60))
    g = min(10 ** (-22 / 20) / float(np.median(mins[mins > 0])), 0.89 / peak)  # calm minutes sit at -22 dBFS
    with sf.SoundFile(OUT, "w", SR, 2, subtype="PCM_16") as f:
        for k in range(0, n, 60 * SR):
            f.write(total[k:k + 60 * SR] * np.float32(g))
    print("peak", round(20 * np.log10(peak * g), 1), "per-minute", [round(20 * float(np.log10(v * g + 1e-9)), 1) for v in mins])
