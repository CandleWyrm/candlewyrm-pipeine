"""Chronicle I, Chapter III: The Harbor of Strangers — 60-minute score.

Arc (minutes): A 0-12 a light that is not his (folk cello over warm drones, a low hum joins) · B 12-24 the harbor
and the hall (harp, piano, cello and viola trading the tune) · C 24-36 the keeper's table (hum carries the tune),
then from 32 the storm gathers and lands at 35 · D 36-48 the storm to 42 (horns carry the tune over drum and
booming bass: defiant), a hush, then the chronicle's first major chord at 43:30 · E 48-60 morning: the folk tune and
the theme of Chapter II, both turned to D major. Writes ch3_score.wav."""
import os, sys
from functools import lru_cache
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "music")]
sys.path += [os.path.join(HERE, "..", "ch1"), os.path.join(HERE, "..", "ch2")]
import music_engine as engine
from music_engine import Score, SR, note_to_midi, pitched, sustain
import ch2_score as c2
from ch2_score import BAR, BEAT, SEC, CH, ARP, TH1, TH2, blocks, held, piano, drones, stars
from ch1_score import sea, DRUM

OUT = sys.argv[1] if len(sys.argv) > 1 else "ch3_score.wav"

CH.update({  # major-key dawn voicings
    "D": ("D2", ["D3", "A3", "F#4"], ["A3", "E4"], ["F#4", "A4"]),
    "Bm": ("B1", ["D3", "F#3", "B3"], ["F#3", "D4"], ["F#4", "B4"]),
    "F#m": ("F#2", ["C#3", "F#3", "A3"], ["A3", "C#4"], ["F#4", "A4"]),
    "Em": ("E2", ["E3", "G3", "B3"], ["G3", "D4"], ["E4", "G4"]),
    "G": ("G1", ["D3", "G3", "B3"], ["B3", "D4"], ["G4", "B4"]),
    "A": ("A1", ["C#3", "E3", "A3"], ["A3", "E4"], ["E4", "A4"]),
})
ARP.update({"D": ["D3", "A3", "D4", "F#4", "A4", "E5"], "Bm": ["B2", "F#3", "D4", "F#4", "B4", "D5"],
            "F#m": ["F#2", "C#3", "A3", "C#4", "F#4", "A4"], "Em": ["E3", "B3", "E4", "G4", "B4", "D5"],
            "G": ["G2", "D3", "B3", "D4", "G4", "B4"], "A": ["A2", "E3", "C#4", "E4", "A4", "C#5"]})

# The folk tune: plain, stepwise, dotted — something people at a long table would all know
FT1 = (["Dm", "C", "F", "C", "Dm", "Bb", "F", "Am"],
       [[(0, "D4"), (1, "F4"), (1.5, "G4"), (2, "A4"), (3.5, "G4")], [(0, "E4"), (1.5, "G4"), (2, "E4"), (3, "C4")],
        [(0, "F4"), (1, "A4"), (2, "C5"), (3.5, "A4")], [(0, "G4"), (3, "E4")],
        [(0, "F4"), (1.5, "E4"), (2, "D4"), (3, "A3")], [(0, "D4"), (1, "F4"), (2, "D4"), (3, "C4")],
        [(0, "C4"), (1, "F4"), (1.5, "G4"), (2, "A4")], [(0, "G4"), (2, "E4")]])
FT2 = (["F", "Bb", "F", "C", "Dm", "Bb", "C", "Dm"],
       [[(0, "C5"), (1.5, "A4"), (2, "F4"), (3, "A4")], [(0, "D5"), (1, "C5"), (2, "A#4"), (3, "F4")],
        [(0, "A4"), (1.5, "G4"), (2, "F4")], [(0, "G4"), (2, "E4"), (3, "G4")],
        [(0, "A4"), (1.5, "G4"), (2, "F4"), (3, "E4")], [(0, "D4"), (1, "F4"), (2, "G4"), (3.5, "F4")],
        [(0, "E4"), (1.5, "D4"), (2, "C4"), (3, "E4")], [(0, "D4")]])
W1 = (["Dm", "Dm", "F", "F", "Bb", "Bb", "C", "C"], None)      # rests: harmony only
W2 = (["F", "F", "C", "C", "Dm", "Dm", "Bb", "C"], None)
PED = (["Dm"] * 8, None)
DAWN = (["D", "D", "D", "D", "G", "G", "D", "D"], None)
DAWN2 = (["Bm", "Bm", "G", "G", "D", "D", "A", "D"], None)
MAJ = {"F": "F#", "C": "C#", "A#": "B"}


def major(block, chords):
    """The same tune in the parallel major: F, C and B-flat each lift a semitone."""
    return chords, [[(b, MAJ.get(n[:-1], n[:-1]) + n[-1]) for b, n in bar] for bar in block[1]]


MF1 = major(FT1, ["D", "A", "D", "Em", "Bm", "Bm", "F#m", "A"])
MF2 = major(FT2, ["F#m", "Bm", "D", "Em", "D", "Bm", "A", "D"])
MT1 = major(TH1, ["D", "Bm", "F#m", "Em", "D", "G", "Bm", "A"])
MT2 = major(TH2, ["Bm", "A", "G", "D", "Bm", "Em", "D", "D"])


@lru_cache(60)
def hum_voice(midi):
    """A closed-mouth hum: detuned bowed low strings with everything above the 'mm' taken away."""
    x = pitched("cellos" if midi < 60 else "violas", midi, False)
    parts = []
    for cents, d in ((-9, 0), (6, 5200), (13, 9100)):
        up = int(round(2000 / 2 ** (cents / 1200)))
        parts.append(resample_poly(x, up, 2000, axis=0)[d:])
    n = min(len(p) for p in parts)
    y = sum(p[:n] for p in parts)
    body = sosfilt(butter(3, 420 / (SR / 2), output="sos"), y, axis=0)
    nose = sosfilt(butter(1, [800 / (SR / 2), 1200 / (SR / 2)], btype="band", output="sos"), y, axis=0)
    y = body + 0.12 * nose
    return (y * (10 ** (-24 / 20) / (np.sqrt((y[: 3 * SR] ** 2).mean()) + 1e-9))).astype(np.float32)


def hum(s, n, t, dur, g, attack=1.4, release=2.6, pan=0.0):
    m = n if isinstance(n, int) else note_to_midi(n)
    k = int((dur + release) * SR)
    x = sustain(hum_voice(m), k).copy()
    u = np.arange(k) / SR
    env = np.minimum(u / attack, 1) * np.clip(1 - (u - dur) / release, 0, 1) * (1 + 0.06 * np.sin(2 * np.pi * 0.31 * u + m))
    x *= (env * g)[:, None].astype(np.float32)
    x[:, 0] *= (1 - pan) ** 0.5; x[:, 1] *= (1 + pan) ** 0.5
    a = max(0, int(t * SR)); e = min(a + k, len(s.buf))
    s.buf[a:e] += x[: e - a]


def hums(s, bars, g, env=lambda b: 1.0, off=0):
    """Low choir bed: root, fifth and colour tone, one breath per bar."""
    for b, (ch, _) in enumerate(bars):
        k = env(b)
        if k > 0.02:
            for j, n in enumerate(CH[ch][1]):
                hum(s, n, (off + b) * BAR, BAR, g * k * (1.0, 0.9, 0.7)[j], attack=2.2, release=3.2, pan=(-0.4, 0.35, 0.0)[j])


def sing(s, inst, bars, g, off=0, shift=0, only=None, attack=0.5, release=2.0, env=lambda b: 1.0, loud=False, pan=0.0):
    for t, m, d in held(bars):
        b = t / BAR
        if only and not any(a <= b < e for a, e in only):
            continue
        k = env(b)
        if k <= 0.03:
            continue
        if inst == "hum":
            hum(s, m + shift, off * BAR + t, d + 0.3, g * k, attack=attack, release=release, pan=pan)
        else:
            s.note(inst, m + shift, off * BAR + t, d + 0.3, gain=g * k, attack=attack, release=release, loud=loud, pan=pan)


def rock(s, rng, bars, g, inst="piano", off=0, env=lambda b: 1.0, pat=((0, 0), (1, 1), (2, 3), (3, 2))):
    for b, (ch, _) in enumerate(bars):
        k = env(b)
        if k <= 0.03:
            continue
        for j, (bt, i) in enumerate(pat):
            t = (off + b) * BAR + bt * BEAT
            if inst == "piano":
                piano(s, rng, t, ARP[ch][i], g * k * (1.3 if j == 0 else 1), ring=9, pan=-0.25 + 0.12 * j)
            else:
                s.pluck(inst, ARP[ch][i], max(0, t + abs(rng.normal(0, 0.02))), gain=g * k * (1.25 if j == 0 else 1), ring=7,
                        pan=-0.4 + 0.8 * j / max(1, len(pat) - 1), soft=2600)


HARP = tuple((j / 2, i) for j, i in enumerate([0, 1, 2, 3, 4, 3, 2, 1]))


def section_A(rng):
    s = Score(SEC + 10)
    bars = blocks(W1, FT1, W2, FT2, W1, FT1, FT2, W2, FT1, FT2, W1, FT2)
    drones(s, bars, cel=0.145, bass=0.22, env=lambda b: min(1, (b + 2) / 5))
    drones(s, bars, vla=0.08, env=lambda b: min(1.0, max(0, (b - 14) / 10)))
    hums(s, bars, 0.07, env=lambda b: min(1.0, max(0, (b - 22) / 12)))   # voices across the water, nearer each time
    sing(s, "cellos", bars, 0.25, shift=-12, attack=0.5, pan=0.12)
    rock(s, rng, bars, 0.15, env=lambda b: 1.0 if bars[b][1] and b >= 24 else 0.0, pat=((0, 0), (2, 1)))
    stars(s, rng, bars, 0.2, prob=0.5)
    return s


def section_B(rng):
    s = Score(SEC + 10)
    bars = blocks(FT1, FT2, W1, FT1, FT2, W2, FT1, FT2, W1, FT1, FT2, W2)
    drones(s, bars, cel=0.135, bass=0.22)
    drones(s, bars, vla=0.085)
    hums(s, bars, 0.06, env=lambda b: 1.0 if 40 <= b else 0.5)
    sing(s, "cellos", bars, 0.24, shift=-12, only=[(0, 8), (24, 32), (48, 64), (72, 88)], pan=0.12)
    sing(s, "violas", bars, 0.19, only=[(8, 16), (32, 40), (80, 88)], pan=-0.2)
    # lantern-light: harp across the harbour, piano once he is indoors (minute 20)
    rock(s, rng, bars, 0.13, "harp", pat=HARP, env=lambda b: 1.0 if b < 56 else max(0, 1 - (b - 56) / 10))
    rock(s, rng, bars, 0.16, env=lambda b: min(1.0, max(0, (b - 56) / 8)))
    for t, m, d in held(bars):
        if 48 <= t / BAR < 56 or t / BAR >= 80:
            piano(s, rng, t, m, 0.22, ring=10, pan=0.15)
    stars(s, rng, bars, 0.16, "harp", prob=0.5)
    return s


def drum(s, t, v, rr, g, lp=220):
    s.hit(DRUM.format(v, rr), t, gain=g, lowpass=lp)


def section_C(rng):
    s = Score(SEC + 10)
    table = blocks(FT1, FT2, W1, FT1, FT2, W2, FT1, FT2)                         # 24-32
    gather = blocks(PED, (["Dm", "Dm", "Bb", "Bb", "Gm", "Gm", "C", "C"], None), (["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Bb", "C"], None))
    land = blocks(FT1)                                                            # 35-36
    bars = table + gather + land
    up = lambda b: min(1.0, max(0.0, (b - 62) / 26))
    drones(s, bars, cel=0.14, bass=0.21, env=lambda b: 1 + 0.25 * up(b), loud=lambda b: b >= 84)
    drones(s, bars, vla=0.065, env=lambda b: 1.0 if b < 64 else 0.8)
    # the table sings: hum takes the tune, then cello and hum together
    hums(s, bars, 0.065, env=lambda b: 1.0 if b < 64 else max(0.0, 1 - (b - 64) / 14))
    sing(s, "hum", table, 0.2, shift=-12, only=[(0, 16), (48, 64)], attack=0.7, pan=-0.1)
    sing(s, "cellos", table, 0.24, shift=-12, only=[(24, 40), (56, 64)], pan=0.15)
    rock(s, rng, table, 0.16)
    stars(s, rng, table, 0.18, prob=0.5)
    for b in range(64, 96):
        ch = bars[b][0]; k = up(b); t = b * BAR; lo = note_to_midi(CH[ch][0])
        s.chord("cellos_trem", [lo + 12 if lo < 36 else lo + 7, CH[ch][1][1]], t, BAR, gain=0.03 + 0.06 * k, attack=2.2, release=2.5)
        if b % 2 == 0 or b >= 80:
            drum(s, t, 2 + int(1.5 * k), 1 + b % 2, 0.1 + 0.26 * k, 200)
        if b % 8 == 3:
            s.note("horn", "D3", t, 1.4 * BAR, gain=0.12 + 0.1 * k, attack=1.6, release=4, pan=0.3)
        if b % 8 == 5 and b < 88:
            s.note("horn", "A3", t, 1.4 * BAR, gain=0.1 + 0.1 * k, attack=1.6, release=4, pan=0.3)
    for r in range(12):
        drum(s, 87 * BAR + 2.6 + r * 0.4, 2 + r // 5, 1 + r % 2, 0.09 + 0.02 * r, 260)
    storm(s, rng, land, 88, lambda b: 0.85)
    return s


def storm(s, rng, bars, off, lvl):
    """The shared storm: the table's own tune, shouted back at the sea by horns over drum and booming bass."""
    for b, (ch, _) in enumerate(bars):
        k = lvl(b); t = (off + b) * BAR; lo = note_to_midi(CH[ch][0])
        if k <= 0.03:
            continue
        s.note("bass", lo, t, BAR, gain=0.36 * k, attack=0.35, release=2.2, loud=True)
        s.note("cellos", lo + 12 if lo < 36 else lo, t, BAR, gain=0.2 * k, attack=0.35, release=2.2, loud=True)
        s.chord("violins_trem", CH[ch][3], t, BAR, gain=0.045 * k, attack=1.6, release=2.5)
        s.chord("violas", CH[ch][2], t, BAR, gain=0.07 * k, attack=1.5, release=2.5)
        big = b % 4 == 0
        drum(s, t, 4 if big else 3, 1 + b % 2, (0.52 if big else 0.34) * k, 230)
        drum(s, t + 2.5 * BEAT, 3, 1 + (b + 1) % 2, 0.2 * k, 210)     # the haul on the rope: a second, lighter beat
        if b % 2:
            drum(s, t + 3 * BEAT, 3, 1 + b % 2, 0.24 * k, 210)
        if b % 8 == 7 and k > 0.6:
            for r in range(9):
                drum(s, t + 3.6 + r * 0.42, 2 + r // 4, 1 + r % 2, (0.08 + 0.022 * r) * k, 260)
    e = lambda b: lvl(b)
    sing(s, "horn", bars, 0.28, off=off, shift=-12, attack=0.35, release=1.8, loud=True, env=e, pan=0.1)
    sing(s, "cellos", bars, 0.17, off=off, shift=-12, attack=0.35, release=1.8, loud=True, env=e, pan=-0.15)


def section_D(rng):
    s = Score(SEC + 10)
    fight = blocks(FT2, FT1, FT2, TH1, TH2, FT2)                                 # 36-42
    hush = blocks((["Dm", "Dm", "Bb", "Bb", "Gm", "Gm", "Am", "Am", "Am", "Am", "Dm", "Dm"], None))  # 42-43:30
    dawn = blocks(DAWN, DAWN2, MF1, MF2, (["G", "D", "A", "D"], None))          # 43:30-48
    lvl = lambda b: 1.0 + 0.12 * np.exp(-((b - 32) / 7) ** 2) if b < 42 else max(0.0, 1 - (b - 41) / 7)
    storm(s, rng, fight, 0, lvl)
    sing(s, "violins", fight, 0.15, only=[(16, 42)], attack=0.5, release=2.0, env=lvl, pan=-0.2)
    hums(s, fight, 0.09, env=lambda b: 1.0 if b < 44 else 0.6)                   # the others, still there under it
    # hush: what is left when it stops
    for b, (ch, _) in enumerate(hush):
        t = (48 + b) * BAR
        s.note("bass", CH[ch][0], t, BAR, gain=0.17, attack=2, release=3)
        s.chord("cellos", CH[ch][1][:2], t, BAR, gain=0.08, attack=2.6, release=3.4)
        if b % 2 == 0:
            piano(s, rng, t, ARP[ch][0], 0.22, ring=13, pan=-0.2)
    for b, n in [(49, "A4"), (50.5, "F4"), (52, "D4"), (53.5, "A#4"), (55, "A4"), (57, "E4")]:
        piano(s, rng, b * BAR, n, 0.3, ring=13)
    # dawn: one F sharp, high and alone, then the whole chord opens under it
    s.note("violins", "F#5", 59.2 * BAR, 3 * BAR, gain=0.065, attack=4, release=5, pan=-0.1)
    piano(s, rng, 60 * BAR, "F#4", 0.36, ring=13)
    off = 60
    glow = lambda b: min(1.0, (b + 2) / 8)
    for b, (ch, _) in enumerate(dawn):
        t = (off + b) * BAR; k = glow(b)
        s.note("bass", CH[ch][0], t, BAR, gain=0.21 * k, attack=1.8, release=3)
        s.chord("cellos", CH[ch][1], t, BAR, gain=0.12 * k, attack=2.4, release=3.4)
        s.chord("violas", CH[ch][2], t, BAR, gain=0.09 * k, attack=2.8, release=3.6)
        s.chord("violins", CH[ch][3], t, BAR, gain=0.08 * k, attack=3.0, release=3.8)
        if b < 18:
            s.chord("horn", CH[ch][1][:2], t, BAR, gain=0.07 * k, attack=2.6, release=3.5)
    hums(s, dawn, 0.06, env=glow, off=off)
    rock(s, rng, dawn, 0.12, "harp", off=off, pat=HARP, env=lambda b: min(1.0, max(0, (b - 2) / 8)))
    sing(s, "cellos", dawn, 0.26, off=off, shift=-12, only=[(16, 24)], pan=0.12)
    sing(s, "violins", dawn, 0.15, off=off, only=[(24, 32)], pan=-0.2, attack=0.8)
    sing(s, "cellos", dawn, 0.18, off=off, shift=-12, only=[(24, 32)], pan=0.12)
    return s


def section_E(rng):
    s = Score(SEC + 10)
    bars = blocks(MT1, MT2, DAWN, MF1, MF2, DAWN2, MT1, MT2, MF1, MF2, DAWN, (["D"] * 8, None))
    fade = lambda b: 1.0 if b < 72 else max(0.0, 1 - (b - 72) / 20)
    drones(s, bars, cel=0.14, bass=0.21, env=lambda b: 0.35 + 0.65 * fade(b) if b < 94 else 0.0)
    drones(s, bars, vla=0.075, env=fade)
    drones(s, bars, vln=0.05, env=lambda b: fade(b) if b < 72 else 0.6 * fade(b))
    hums(s, bars, 0.06, env=fade)
    sing(s, "cellos", bars, 0.24, shift=-12, only=[(0, 8), (24, 32), (48, 64), (64, 72)], pan=0.12, env=fade)
    sing(s, "violins", bars, 0.13, only=[(8, 16), (32, 40), (56, 64)], pan=-0.2, attack=0.9, env=fade)
    sing(s, "hum", bars, 0.15, shift=-12, only=[(32, 40), (64, 80)], attack=0.7, env=lambda b: max(0.4, fade(b)))
    rock(s, rng, bars, 0.11, "harp", pat=HARP, env=lambda b: 1.0 if b < 64 else max(0, 1 - (b - 64) / 14))
    rock(s, rng, bars, 0.15, env=lambda b: 1.0 if 60 <= b < 88 else 0.0, pat=((0, 0), (1, 1), (2, 2)))
    for t, m, d in held(bars):
        if 72 <= t / BAR < 80:
            piano(s, rng, t, m, 0.32, ring=13)
    stars(s, rng, bars, 0.16, prob=0.6)
    for b, n, g in [(88, "A4", 0.3), (89, "D5", 0.26), (90, "F#4", 0.28), (91, "E4", 0.22), (92, "D4", 0.24)]:
        piano(s, rng, b * BAR, n, g, ring=13)
    return s


SEA = ([0, 20, 24, 31, 35, 41.5, 43.5, 60], [0.3, 0.24, 0.18, 0.18, 0.5, 0.5, 0.24, 0.3])   # minutes -> level re: section A
WIND = ([32, 35, 41, 42.5], [0.0, 0.1, 0.1, 0.0])

if __name__ == "__main__":
    rng = np.random.default_rng(1903)
    n = 60 * 60 * SR
    total = np.zeros((n + 12 * SR, 2), np.float32)
    only = sys.argv[2] if len(sys.argv) > 2 else "ABCDE"
    ref = None
    for i, (name, fn) in enumerate([("A", section_A), ("B", section_B), ("C", section_C), ("D", section_D), ("E", section_E)]):
        if name not in only:
            continue
        s = fn(rng)
        for cached in (engine.load, engine.pitched, engine.plucked, hum_voice):
            cached.cache_clear()
        m = s.mix(SEC + 10, reverb=4.6, wet=0.46)
        del s
        rms = float(np.sqrt((m[: SEC * SR] ** 2).mean()))
        ref = ref or rms
        mins = i * 12 + np.arange(len(m)) / SR / 60
        for lv, wind in ((SEA, 0.0), (WIND, 1.0)):
            e = np.interp(mins, *lv).astype(np.float32)[:, None]
            if e.max() > 0:
                w = sea(len(m), 0.0 if wind else ref, rng, wind=ref if wind else 0.0)
                w *= e; m += w
                del w
            del e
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
    g = min(10 ** (-22 / 20) / float(np.median(mins[mins > 0])), 0.89 / peak)
    with sf.SoundFile(OUT, "w", SR, 2, subtype="PCM_16") as f:
        for k in range(0, n, 60 * SR):
            f.write(total[k:k + 60 * SR] * np.float32(g))
    print("peak", round(20 * np.log10(peak * g), 1), "per-minute", [round(20 * float(np.log10(v * g + 1e-9)), 1) for v in mins])
