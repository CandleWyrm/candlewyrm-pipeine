"""'The Leaving' v2 (120 s, D minor).
Changes from v1: softer samples, warmer mix, no saturation; the storm is built in layers
(booming bass and drum first, then a lone horn, then a quiet tremolo shimmer) while the
pads stay at the same level, so the drama comes from what enters, not from everything getting louder."""
import sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "music"))
from music_engine import Score

B = 7.5
s = Score(122)
DR = 0.4  # overall drum level
prog = [  # bass, cellos, violas, violins (violins kept low and soft)
    ("D2", ["D3", "F3", "A3"], ["A3", "D4"], ["F4", "A4"]),
    ("A#1", ["D3", "F3", "A#3"], ["A#3", "D4"], ["F4", "A#4"]),
    ("G1", ["D3", "G3", "A#3"], ["G3", "D4"], ["G4", "A#4"]),
    ("A1", ["C#3", "E3", "A3"], ["A3", "E4"], ["E4", "A4"]),
]
STORM = range(8, 12)
for bar in range(16):
    t = bar * B
    bass, cel, vla, vln = prog[bar % 4]
    storm = bar in STORM
    # pads: same level in and out of the storm
    s.chord("cellos", cel, t, B, gain=0.17, attack=2.0, release=2.5)
    if 4 <= bar <= 13:
        s.chord("violins", vln, t, B, gain=0.07, attack=3.0, release=3.0)
    # the bass is the one voice that grows through the storm
    bass_gain = 0.3 if not storm else 0.36 + 0.04 * (bar - 8)
    s.note("bass", bass, t, B, gain=bass_gain, attack=1.0 if not storm else 0.3, loud=storm)
    if storm:
        s.note("cellos", bass.replace("1", "2") if "1" in bass else "D2", t, B, gain=0.16 + 0.03 * (bar - 8), attack=0.4, loud=True)

# violas: a slow moving inner line (bars 4-7 and 12-13) instead of block chords
viola_line = [(30, "A3", 4), (34, "A#3", 3.5), (37.5, "A#3", 3), (40.5, "C4", 4.5), (45, "D4", 4), (49, "C#4", 3.5),
              (52.5, "E4", 3.5), (56, "C#4", 4), (90, "A3", 7.5), (97.5, "A#3", 7.5)]
for st, n, d in viola_line:
    s.note("violas", n, st, d, gain=0.16, attack=1.2, release=2.0)

# theme: cellos first (bars 1-3), then violins an octave below v1 (bars 4-7)
cello_theme = [(7.5, "A3", 3), (10.5, "G3", 1.5), (12, "F3", 3), (15, "G3", 3.5), (18.5, "A3", 1.5),
               (20, "A#3", 2.5), (22.5, "A3", 6)]
for st, n, d in cello_theme:
    s.note("cellos", n, st, d, gain=0.3, attack=0.6, release=1.8, pan=0.15)
vln_theme = [(30, "D4", 3), (33, "C4", 1.5), (34.5, "A#3", 3), (37.5, "A3", 4), (41.5, "G3", 1.5), (43, "F3", 2),
             (45, "G3", 3), (48, "A3", 4), (52.5, "C#4", 3), (55.5, "E4", 1.5), (57, "D4", 3)]
for st, n, d in vln_theme:
    s.note("violins", n, st, d, gain=0.24, attack=0.7, release=2.0, pan=-0.15)

# --- storm, built in layers ---
drum = "Percussion/BDrumNewhit_v{}_rr{}_Sum.wav"
s.hit(drum.format(3, 1), 60.0, gain=DR*0.6, lowpass=220)                       # bar 8: first boom
s.hit(drum.format(3, 2), 64.0, gain=DR*0.5, lowpass=220)
for k, t in enumerate([67.5, 71.25]):                                        # bar 9: steady booms
    s.hit(drum.format(4, 1 + k % 2), t, gain=DR*0.65, lowpass=240)
for k in range(14):                                                          # bar 10: soft roll swelling
    s.hit(drum.format(2 + k // 5, 1 + k % 2), 75.0 + k * 0.42, gain=0.25 + 0.03 * k, lowpass=260)
s.hit(drum.format(5, 1), 82.5, gain=DR*0.9, lowpass=240)                        # bar 11: the big one
s.hit(drum.format(4, 2), 86.25, gain=DR*0.6, lowpass=220)
# the lone horn: the one dramatic voice above the pads
horn_line = [(67.5, "A3", 3.5), (71, "A#3", 2), (73, "A3", 2), (75, "G3", 3.75), (78.75, "F3", 3.75), (82.5, "E3", 4.5), (87, "A3", 3)]
for st, n, d in horn_line:
    s.note("horn", n, st, d, gain=0.3, attack=0.5, release=2.0, loud=(st >= 75), pan=0.05)
# a quiet shimmer under it, not on top of it
s.chord("violins_trem", ["D4", "A4"], 75.0, 15, gain=0.08, attack=3.0, release=3.0)

# aftermath: the theme returns once on cellos, then a single held note
for st, n, d in [(97.5, "A3", 3), (100.5, "G3", 1.5), (102, "F3", 3), (105, "E3", 6)]:
    s.note("cellos", n, st, d, gain=0.26, attack=0.8, release=2.5)
s.note("cellos", "D3", 112.5, 8, gain=0.24, attack=1.5, release=3.5)

s.render(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/candlewyrm/demo_leaving_v2.wav", 120, reverb=4.0, wet=0.48, warmth=3600)
print("ok")
