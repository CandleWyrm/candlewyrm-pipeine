"""Chronicle I, Chapter I: The Leaving — 60-minute score.

Arc (minutes): A 0-12 the lit house (cellos, sparse) · B 12-24 past the lighthouse (strings widen)
· C 24-36 the storm gathers (tremolo, distant drum) · D 36-48 the storm (booming bass, drum, lone horn
theme; pads stay level) · E 48-60 after (lone cello, drone, the sea).
Writes ch1_score.wav and ch1_events.json (storm hit times, for lightning in the video)."""
import json, os, sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", d) for d in ("music", "video")]
from music_engine import Score, SR, note_to_midi

BAR = 7.5
SEC = 12 * 60
OUT = sys.argv[1] if len(sys.argv) > 1 else "ch1_score.wav"
DRUM = "Percussion/BDrumNewhit_v{}_rr{}_Sum.wav"

CH = {  # bass, cellos, violas, violins
    "Dm": ("D2", ["D3", "F3", "A3"], ["A3", "D4"], ["F4", "A4"]),
    "Bb": ("A#1", ["D3", "F3", "A#3"], ["A#3", "D4"], ["F4", "A#4"]),
    "Gm": ("G1", ["D3", "G3", "A#3"], ["G3", "D4"], ["G4", "A#4"]),
    "A": ("A1", ["C#3", "E3", "A3"], ["A3", "E4"], ["E4", "A4"]),
    "F": ("F1", ["C3", "F3", "A3"], ["A3", "C4"], ["F4", "A4"]),
    "C": ("C2", ["C3", "E3", "G3"], ["G3", "C4"], ["E4", "G4"]),
}
TONES = {"Dm": {2, 5, 9}, "Bb": {10, 2, 5}, "Gm": {7, 10, 2}, "A": {9, 1, 4}, "F": {5, 9, 0}, "C": {0, 4, 7}}
CALM = [["Dm", "Bb", "Gm", "A"], ["Dm", "C", "Bb", "A"], ["Dm", "Gm", "Bb", "A"], ["Bb", "F", "Gm", "A"], ["Dm", "Bb", "F", "C"]]
TENSE = [["Gm", "A", "Dm", "A"], ["Bb", "A", "Gm", "A"], ["Dm", "A", "Bb", "A"]]


def scale(lo, hi, chord):
    pcs = {0, 2, 4, 5, 7, 9, 10} if chord != "A" else {1, 2, 4, 5, 7, 9, 10}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def melody(s, rng, chords, t0, lo, hi, inst, gain, density=1.0, loud=False, pan=0.0, state=None):
    """Slow, mostly stepwise line that leans downward; long notes; phrase ends on a chord tone."""
    cur = state.get("cur") if state else None
    if cur is None:
        cur = (lo + hi) // 2
    patterns = [[7.5], [4.5, 3.0], [3.0, 4.5], [3.0, 1.5, 3.0], [2.5, 2.5, 2.5], [5.0, 2.5]]
    weights = np.array([3, 3, 2, 2, 1, 2], float)
    if density < 1:
        weights[0] += 4 * (1 - density)
    for i, ch in enumerate(chords):
        pat = patterns[rng.choice(len(patterns), p=weights / weights.sum())]
        t = t0 + i * BAR
        sc = scale(lo, hi, ch)
        for j, d in enumerate(pat):
            if j == 0:  # downbeat: nearest chord tone
                cands = [m for m in sc if m % 12 in TONES[ch]]
                cur = min(cands, key=lambda m: abs(m - cur) + rng.random() * 2)
            else:
                idx = min(range(len(sc)), key=lambda k: abs(sc[k] - cur))
                step = rng.choice([-2, -1, -1, -1, 1, 1, 2])
                cur = sc[int(np.clip(idx + step, 0, len(sc) - 1))]
            if i == len(chords) - 1 and j == len(pat) - 1:
                cands = [m for m in sc if m % 12 in TONES[ch]]
                cur = min(cands, key=lambda m: abs(m - cur))
            s.note(inst, int(cur), t, d + 0.3, gain=gain, attack=0.7, release=2.0, loud=loud, pan=pan)
            t += d
    if state is not None:
        state["cur"] = cur


def pads(s, ch, t, cel=0.15, vla=0.0, vln=0.0, bass=0.26, bass_loud=False, bass_attack=1.2):
    b, c, va, vn = CH[ch]
    if bass:
        s.note("bass", b, t, BAR, gain=bass, attack=bass_attack, loud=bass_loud)
    if cel:
        s.chord("cellos", c, t, BAR, gain=cel, attack=2.2, release=2.5)
    if vla:
        s.chord("violas", va, t, BAR, gain=vla, attack=2.5, release=2.5)
    if vln:
        s.chord("violins", vn, t, BAR, gain=vln, attack=3.0, release=3.0)


def phrases(rng, pool, n_bars):
    seq = []
    while len(seq) < n_bars:
        seq += pool[rng.integers(len(pool))]
    return seq[:n_bars]


def section_A(rng):
    s = Score(SEC + 10); seq = phrases(rng, CALM, 96); st = {}
    for b, ch in enumerate(seq):
        pads(s, ch, b * BAR, cel=0.15, bass=0.24 if b >= 1 else 0.0)
    for p in range(1, 24):  # 4-bar phrases; rest every third
        if p % 3 == 0:
            continue
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, 50, 62, "cellos", 0.27, density=0.8, pan=0.15, state=st)
    return s


def section_B(rng):
    s = Score(SEC + 10); seq = phrases(rng, CALM, 96); st = {}; st2 = {}
    for b, ch in enumerate(seq):
        pads(s, ch, b * BAR, cel=0.14, vln=0.055 if b >= 8 else 0.0, bass=0.25)
    for p in range(24):
        if p % 4 == 3:
            continue
        inst, lo, hi, g, pan = (("violins", 57, 69, 0.2, -0.15) if p % 2 else ("cellos", 50, 62, 0.26, 0.15))
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, lo, hi, inst, g, density=0.8, pan=pan, state=st)
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, 55, 64, "violas", 0.12, density=0.4, state=st2)
        if p % 8 == 5:
            s.note("horn", CH[seq[p * 4]][0].replace("1", "3").replace("2", "3"), p * 4 * BAR, 4 * BAR, gain=0.1, attack=4, release=4)
    return s


def section_C(rng, t_global):
    s = Score(SEC + 10); events = []
    seq = phrases(rng, CALM, 32) + phrases(rng, TENSE, 64); st = {}
    for b, ch in enumerate(seq):
        k = b / 96
        pads(s, ch, b * BAR, cel=0.14, vln=0.05, bass=0.26 + 0.1 * k)
        if b >= 24:
            s.chord("cellos_trem", [CH[ch][0].replace("1", "2"), CH[ch][1][2]], b * BAR, BAR, gain=0.04 + 0.08 * k, attack=2.5, release=2.5)
        if b >= 48 and b % 2 == 0:
            s.hit(DRUM.format(2 + int(2 * k), 1 + b % 2), b * BAR, gain=0.12 + 0.18 * k, lowpass=200)
    for p in range(24):
        if p % 3 == 2 and p < 16:
            continue
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, 48, 64, "violas" if p % 2 else "cellos", 0.2 + 0.06 * p / 24, density=0.6 + 0.4 * p / 24, state=st)
    return s, events


def section_D(rng, t_global):
    s = Score(SEC + 10); events = []
    seq = phrases(rng, TENSE + [["Dm", "Bb", "Gm", "A"]], 96); st = {}
    for b, ch in enumerate(seq):
        t = b * BAR
        if b < 8:
            k = b / 8
        elif b < 80:
            k = 1.0
        else:
            k = 1 - (b - 80) / 16
        climax = 1.0 + 0.25 * np.exp(-((b - 52) / 10) ** 2)
        pads(s, ch, t, cel=0.15, vln=0.05, bass=(0.3 + 0.12 * k) * climax, bass_loud=k > 0.5, bass_attack=0.4)
        if k > 0.3:
            s.note("cellos", CH[ch][0].replace("1", "2"), t, BAR, gain=0.16 * k * climax, attack=0.4, loud=True)
            s.chord("violins_trem", ["D4", "A4"] if ch != "A" else ["C#4", "A4"], t, BAR, gain=0.06 * k, attack=2.0, release=2.5)
        # drum: a boom on every downbeat in the storm, a rolled swell into each 4-bar phrase
        if 8 <= b < 88:
            g = (0.35 if b % 4 else 0.55) * k * climax
            s.hit(DRUM.format(4 if g > 0.4 else 3, 1 + b % 2), t, gain=g, lowpass=230)
            if b % 4 == 0 and g > 0.45:
                events.append(round(t_global + t, 2))  # big hit -> lightning in the video
            if b % 4 == 3 and k > 0.6:
                for r in range(10):
                    s.hit(DRUM.format(2 + r // 4, 1 + r % 2), t + 3.3 + r * 0.42, gain=(0.08 + 0.025 * r) * k, lowpass=260)
        elif b < 8:
            s.hit(DRUM.format(2, 1 + b % 2), t, gain=0.15 + 0.2 * k, lowpass=200)
    for p in range(2, 22):  # the lone horn carries the theme
        if p % 5 == 4:
            continue
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, 50, 62, "horn", 0.27, density=0.7, loud=True, state=st)
    s.note("horn", "A3", 22 * 4 * BAR, 6 * BAR, gain=0.22, attack=1.0, release=5)
    return s, events


def section_E(rng):
    s = Score(SEC + 10); seq = phrases(rng, CALM[:3], 96); st = {}
    for b, ch in enumerate(seq):
        fade = 1.0 if b < 72 else max(0.0, 1 - (b - 72) / 24)
        if b % 2 == 0:
            s.note("bass", CH[ch][0], b * BAR, 2 * BAR, gain=0.24 * (0.4 + 0.6 * fade), attack=2.0, release=4)
        s.chord("cellos", CH[ch][1], b * BAR, BAR, gain=0.11 * fade, attack=3.0, release=3.0)
    for p in range(22):
        if p % 2 == 1:
            continue
        melody(s, rng, seq[p * 4:p * 4 + 4], p * 4 * BAR, 50, 62, "cellos", 0.24, density=0.5, pan=0.1, state=st)
    s.note("cellos", "D3", 88 * BAR, 6 * BAR, gain=0.22, attack=2, release=8)
    s.note("bass", "D2", 88 * BAR, 6 * BAR, gain=0.18, attack=2, release=8)
    return s


def sea(n, level, rng, wind=0.0):
    """Waves: brownish noise, low-passed, swelling every ~8-12 s; optional high wind."""
    w = rng.standard_normal((n, 2)).astype(np.float32)
    w = sosfilt(butter(2, 500 / (SR / 2), output="sos"), w, axis=0).astype(np.float32)
    t = np.arange(n) / SR
    env = np.zeros(n, np.float32); pos = 0.0
    while pos < n / SR:
        per = rng.uniform(8, 12); m = (t >= pos) & (t < pos + per)
        x = (t[m] - pos) / per
        env[m] = (np.sin(np.pi * x) ** 2) * rng.uniform(0.6, 1.0)
        pos += per
    w *= (0.35 + 0.65 * env)[:, None]
    w /= np.sqrt((w ** 2).mean()) + 1e-9
    out = w * level
    if wind:
        h = rng.standard_normal((n, 2)).astype(np.float32)
        h = sosfilt(butter(2, [800 / (SR / 2), 2500 / (SR / 2)], btype="band", output="sos"), h, axis=0).astype(np.float32)
        h /= np.sqrt((h ** 2).mean()) + 1e-9
        out += h * wind * (0.5 + 0.5 * np.sin(2 * np.pi * t / 23.0))[:, None].astype(np.float32)
    return out


if __name__ == "__main__":
    rng = np.random.default_rng(1701)
    total = np.zeros((60 * 60 * SR + 12 * SR, 2), np.float32)
    events = []
    plan = [("A", 0.22, 0), ("B", 0.3, 0), ("C", 0.42, 0.05), ("D", 0.5, 0.15), ("E", 0.35, 0)]
    for i, (name, sea_lvl, wind) in enumerate(plan):
        t0 = i * SEC
        if name == "A": s = section_A(rng)
        elif name == "B": s = section_B(rng)
        elif name == "C": s, ev = section_C(rng, t0); events += ev
        elif name == "D": s, ev = section_D(rng, t0); events += ev
        else: s = section_E(rng)
        m = s.mix(SEC + 10)
        rms = float(np.sqrt((m[: SEC * SR] ** 2).mean()))
        if name == "A":
            ref = rms
        m += sea(len(m), ref * sea_lvl, rng, wind=ref * wind)
        a = t0 * SR
        e = min(a + len(m), len(total))
        total[a:e] += m[: e - a]
        print(name, "rms", round(20 * np.log10(rms + 1e-9), 1), flush=True)
        del s, m
    n = 60 * 60 * SR
    total = total[:n]
    a, b = 6 * SR, 25 * SR  # fades applied only where needed (full-length ramps used too much memory)
    total[:a] *= (np.arange(a, dtype=np.float32) / a)[:, None]
    total[n - b:] *= (np.arange(b, 0, -1, dtype=np.float32) / b)[:, None]
    peak = max(float(np.abs(total[i:i + 10 * SR * 60]).max()) for i in range(0, n, 10 * SR * 60))
    g = np.float32(0.89 / (peak + 1e-9))
    with sf.SoundFile(OUT, "w", SR, 2, subtype="PCM_16") as f:
        for i in range(0, n, 60 * SR):
            f.write(total[i:i + 60 * SR] * g)
    json.dump({"storm_hits": events}, open(os.path.splitext(OUT)[0].replace("_score", "") + "_events.json", "w"))
    print("done", len(events), "hits")
