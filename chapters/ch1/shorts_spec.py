"""Chapter I Shorts: 8 shorts, alternating poetry Voice A (modern) and Voice B (archaic).
Usage: python3 shorts_spec.py <assets_dir> <score_wav> <out_dir> [index ...]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", d) for d in ("video", "music")]
from shorts import vertical_scene, make_short

WARM = (80, 50, 18)
SCENES = {
    "study": lambda A: vertical_scene(f"{A}/study.jpg", 0.44, rain=0.55, rain_mask=(0.435, 0.33, 0.265),
                                      lights=[(0.454, 0.525, 9, WARM, 0.4, 4), (0.585, 0.505, 16, WARM, 0.35, 2)],
                                      beam=(0.485, 0.287, 130, 0.18), drift=(8, 10)),
    "calm": lambda A: vertical_scene(f"{A}/calm.jpg", 0.5375, mist=0.25, beam=(0.5375, 0.318, 520, 0.45),
                                     lights=[(0.5375, 0.318, 20, (70, 55, 25), 0.1, 6), (0.548, 0.502, 9, WARM, 0.3, 7)],
                                     shimmer=(0.47, 0.58, 0.6, 0.97)),
    "storm": lambda A: vertical_scene(f"{A}/storm.jpg", 0.569, rain=1.0, mist=0.35, beam=(0.569, 0.19, 620, 0.5),
                                      lights=[(0.569, 0.19, 22, (70, 55, 25), 0.1, 9)]),
    "peak": lambda A: vertical_scene(f"{A}/stormpeak.jpg", 0.62, rain=1.2, mist=0.3, flashes=[0.0, 30.0],
                                     lights=[(0.642, 0.74, 20, (90, 60, 20), 0.4, 11)]),
}
# (voice, scene, score second, loop offset, lines)
SHORTS = [
    ("A", "study", 185, 0, ["I left the lamps still burning", "in the empty house,", "that every passing ship might swear",
                            "someone still waited at the glass."]),
    ("B", "study", 500, 20, ["I left the lamps a-burning", "in mine empty hall,", "that any mariner who passed",
                             "might swear some soul yet waited there."]),
    ("A", "calm", 905, 0, ["Old keeper of my childhood,", "turn your eye away.", "Tonight I pass beneath you in the rain,",
                           "and I will not ask you", "to guard me anymore."]),
    ("B", "calm", 1100, 25, ["O keeper of my youth,", "avert thine eye!", "I pass beneath thy wheeling light this night,",
                             "and ask no more", "the shelter of thy hand."]),
    ("A", "storm", 1690, 0, ["I still hear her laughing", "down the hallway,", "though the hall is gone,", "and she is gone."]),
    ("B", "storm", 1900, 30, ["Still doth her laughter", "wander down the hall,", "though hall be gone,", "and she be gone."]),
    ("A", "peak", 2395, 56, ["The heavens broke.", "The black sea rose like cathedrals", "and fell on me",
                             "the way cathedrals fall."]),
    ("B", "peak", 2545, 26, ["Then broke the vault of heaven.", "The sea arose", "in black cathedrals,", "and as cathedrals fell."]),
]

if __name__ == "__main__":
    A, score, out = sys.argv[1:4]
    pick = [int(i) for i in sys.argv[4:]] or range(len(SHORTS))
    os.makedirs(out, exist_ok=True)
    cache = {}
    for i in pick:
        voice, sc, at, off, lines = SHORTS[i]
        if sc not in cache:
            cache[sc] = SCENES[sc](A)
        path = f"{out}/ch1_short{i + 1:02d}_{voice}.mp4"
        make_short(path, cache[sc], lines, score, at, t_offset=off)
        print("made", path, flush=True)
