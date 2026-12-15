"""Candlewyrm orchestral sampler.

Renders note lists with the VSCO 2 Community Edition samples (CC0, free for any use).
VSCO file names use octave numbering one lower than scientific pitch (their C3 = middle C),
so midi = (octave + 2) * 12 + pitch_class.
"""
import glob, os, re
import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly, butter, sosfilt
from functools import lru_cache

SR = 44100
LIB = os.environ.get("VSCO", "/home/claude/vsco")
PCS = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
INSTRUMENTS = {
    "cellos": "Strings/Cello Section/susvib",
    "violas": "Strings/Viola Section/susvib",
    "violins": "Strings/Violin Section/susVib",
    "violins_trem": "Strings/Violin Section/Trem",
    "cellos_trem": "Strings/Cello Section/trem",
    "bass": "Strings/Solo Contrabass/SusNV",
    "horn": "Brass/F Horn/sus",
}


def note_to_midi(name):
    m = re.match(r"([A-G]#?)(-?\d)$", name)
    return (int(m.group(2)) + 1) * 12 + PCS[m.group(1)]  # scientific pitch, C4 = 60


@lru_cache(None)
def sample_map(inst):
    out = {}
    for f in glob.glob(os.path.join(LIB, INSTRUMENTS[inst], "*.wav")):
        m = re.search(r"_([A-G]#?)(\d)_v(\d)", os.path.basename(f))
        if not m:
            continue
        midi = (int(m.group(2)) + 2) * 12 + PCS[m.group(1)]
        out.setdefault(midi, {})[int(m.group(3))] = f
    return out


@lru_cache(200)
def load(path):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, 1)
    # trim leading silence
    env = np.abs(x).max(1)
    start = int(np.argmax(env > 0.01 * env.max()))
    return x[max(0, start - 200):]


@lru_cache(300)
def pitched(inst, midi, loud):
    smap = sample_map(inst)
    root = min(smap, key=lambda k: abs(k - midi))
    vels = sorted(smap[root])
    path = smap[root][vels[-1] if loud else vels[0]]
    x = load(path)
    # Recorded levels vary by up to ~27 dB between instruments and dynamics. Level-match every
    # sample so `gain` alone sets loudness; `loud` then changes the timbre plus a modest +4 dB.
    rms = float(np.sqrt((x[: SR * 3] ** 2).mean())) + 1e-9
    x = x * (10 ** (-24 / 20) / rms) * (1.6 if loud else 1.0)
    shift = midi - root
    if shift:
        ratio = 2 ** (shift / 12)
        up, down = int(round(1000 / ratio)), 1000
        x = resample_poly(x, up, down, axis=0).astype(np.float32)
    return x


PLUCKED_MAX = 14  # seconds kept of a struck/plucked sample


@lru_cache(None)
def plucked_map(inst):
    """midi -> file for decaying instruments: 'piano' (upright, soft layer) and 'harp'."""
    if inst == "piano":
        out = {}
        for f in glob.glob(os.path.join(LIB, "Keys/Upright Piano/Player_dyn2_rr1_*.wav")):
            k = int(f[-7:-4])
            out[108 if k == 44 else 21 + 2 * k] = f
        return out
    out = {}
    for f in glob.glob(os.path.join(LIB, "Strings/Harp/KSHarp_*.wav")):
        m = re.search(r"_([A-G]#?)(\d)_m", os.path.basename(f))
        if m:
            out[(int(m.group(2)) + 1) * 12 + PCS[m.group(1)]] = f  # harp files use scientific pitch
    return out


@lru_cache(160)
def plucked(inst, midi):
    smap = plucked_map(inst)
    root = min(smap, key=lambda k: abs(k - midi))
    x = load(smap[root])[: PLUCKED_MAX * SR]
    x = x * (10 ** (-24 / 20) / (float(np.sqrt((x[: SR * 2] ** 2).mean())) + 1e-9))
    if midi != root:
        x = resample_poly(x, int(round(1000 / 2 ** ((midi - root) / 12))), 1000, axis=0)
    return x.astype(np.float32)


def sustain(x, n):
    """Extend a sustained sample to n frames with crossfaded loops of its body."""
    if len(x) >= n:
        return x[:n]
    a, b = int(1.2 * SR), len(x) - int(0.6 * SR)
    body = x[a:b]
    xf = int(0.8 * SR)
    out = x[:b].copy()
    fade = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
    while len(out) < n:
        seg = body.copy()
        out[-xf:] = out[-xf:] * (1 - fade) + seg[:xf] * fade
        out = np.concatenate([out, seg[xf:]])
    return out[:n]


class Score:
    def __init__(self, seconds):
        self.buf = np.zeros((int(seconds * SR) + SR * 8, 2), np.float32)

    def note(self, inst, name_or_midi, start, dur, gain=0.5, attack=0.6, release=2.0, loud=False, pan=0.0):
        midi = name_or_midi if isinstance(name_or_midi, int) else note_to_midi(name_or_midi)
        n = int((dur + release) * SR)
        x = sustain(pitched(inst, midi, loud), n).copy()
        t = np.arange(n) / SR
        env = np.minimum(t / max(attack, 1e-3), 1.0)
        rel_start = dur
        env *= np.clip(1 - (t - rel_start) / release, 0, 1)
        x *= (env * gain)[:, None]
        x[:, 0] *= (1 - pan) ** 0.5 * 1.0
        x[:, 1] *= (1 + pan) ** 0.5 * 1.0
        s = int(start * SR)
        e = min(s + n, len(self.buf))
        self.buf[s:e] += x[: e - s]

    def pluck(self, inst, name_or_midi, start, gain=0.4, ring=8.0, soft=2600, pan=0.0):
        """Piano or harp note left to ring and fade; `soft` = low-pass corner that rounds the attack."""
        midi = name_or_midi if isinstance(name_or_midi, int) else note_to_midi(name_or_midi)
        x = plucked(inst, midi)
        n = min(len(x), int(ring * SR))
        x = x[:n].copy()
        t = np.arange(n) / SR
        env = np.minimum(t / 0.008, 1.0) * np.clip((ring - t) / (0.5 * ring), 0, 1) ** 1.5
        if soft:
            x = sosfilt(butter(1, soft / (SR / 2), output="sos"), x, axis=0)
        x = (x * (env * gain)[:, None]).astype(np.float32)
        x[:, 0] *= (1 - pan) ** 0.5
        x[:, 1] *= (1 + pan) ** 0.5
        s = max(0, int(start * SR))
        e = min(s + n, len(self.buf))
        self.buf[s:e] += x[: e - s]

    def hit(self, path, start, gain=0.5, lowpass=None, pan=0.0):
        """One-shot sample (drums, gongs), optionally darkened with a low-pass."""
        x = load(os.path.join(LIB, path)).copy()
        if lowpass:
            x = sosfilt(butter(2, lowpass / (SR / 2), output="sos"), x, axis=0).astype(np.float32)
        x *= gain
        x[:, 0] *= (1 - pan) ** 0.5
        x[:, 1] *= (1 + pan) ** 0.5
        s = int(start * SR)
        e = min(s + len(x), len(self.buf))
        self.buf[s:e] += x[: e - s]

    def chord(self, inst, names, start, dur, **kw):
        for i, nm in enumerate(names):
            self.note(inst, nm, start, dur, pan=(i / max(1, len(names) - 1) - 0.5) * 0.6, **kw)

    def mix(self, seconds, reverb=4.0, wet=0.48, warmth=3600):
        """Like render() but returns the un-normalized stereo mix (with tail) so sections of a
        long piece can be summed at one shared level. IR is energy-normalized."""
        y = self.buf[: int(seconds * SR)]
        if warmth:
            y = sosfilt(butter(1, warmth / (SR / 2), output="sos"), y, axis=0).astype(np.float32)
            bite = sosfilt(butter(2, [2000 / (SR / 2), 5000 / (SR / 2)], btype="band", output="sos"), y, axis=0)
            y = (y - 0.35 * bite).astype(np.float32)
        rng = np.random.default_rng(1)
        t = np.arange(int(reverb * SR)) / SR
        ir = rng.standard_normal((len(t), 2)).astype(np.float32) * np.exp(-t / (reverb / 6.9))[:, None]
        ir = sosfilt(butter(2, 3500 / (SR / 2), output="sos"), ir, axis=0)
        ir[: int(0.03 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
        out = np.empty_like(y)
        for c in range(2):
            out[:, c] = y[:, c] * (1 - wet) + fftconvolve(y[:, c], ir[:, c])[: len(y)].astype(np.float32) * wet * 1.6
        return out

    def render(self, path, seconds, reverb=3.2, wet=0.35, warmth=3800):
        """Mix to file. `warmth` = low-pass corner in Hz: lower = softer, more distant, less edge."""
        y = self.buf[: int(seconds * SR)]
        if warmth:
            # gentle 1st-order roll-off of the top end plus a dip in the 2-5 kHz 'bite' region
            y = sosfilt(butter(1, warmth / (SR / 2), output="sos"), y, axis=0).astype(np.float32)
            bite = sosfilt(butter(2, [2000 / (SR / 2), 5000 / (SR / 2)], btype="band", output="sos"), y, axis=0)
            y = (y - 0.35 * bite).astype(np.float32)
        rng = np.random.default_rng(1)
        t = np.arange(int(reverb * SR)) / SR
        ir = rng.standard_normal((len(t), 2)).astype(np.float32) * np.exp(-t / (reverb / 6.9))[:, None]
        ir = sosfilt(butter(2, 3500 / (SR / 2), output="sos"), ir, axis=0)
        ir[: int(0.03 * SR)] = 0  # 30 ms pre-delay keeps the hall behind the players
        w = np.stack([fftconvolve(y[:, c], ir[:, c])[: len(y)] for c in range(2)], 1)
        w /= np.abs(w).max() + 1e-9
        d = y / (np.abs(y).max() + 1e-9)
        mix = d * (1 - wet) + w * wet
        # no saturation (it added harsh harmonics); clean level only
        fade = np.minimum(np.minimum(np.arange(len(mix)) / (3 * SR), (len(mix) - np.arange(len(mix))) / (5 * SR)), 1)
        mix *= fade[:, None]
        mix *= 0.89 / (np.abs(mix).max() + 1e-9)
        sf.write(path, mix, SR)
        return path
