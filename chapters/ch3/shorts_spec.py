"""Chapter III Shorts: 8 shorts in 4 pairs, alternating poetry Voice A (modern) and Voice B (archaic).
Usage: python3 shorts_spec.py <assets_dir> <score_wav> <out_dir> [index ...]   (or `test` as out_dir for stills)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", d) for d in ("video", "music")]
from shorts import vertical_scene, make_short, Text, DUR

WARM, HALO = (80, 50, 18), (26, 16, 5)
LANTERNS = [(0.694, 0.295, 8), (0.6415, 0.366, 7), (0.6705, 0.362, 8), (0.622, 0.404, 7), (0.748, 0.419, 8), (0.7955, 0.439, 9),
            (0.824, 0.396, 7), (0.855, 0.419, 8), (0.8915, 0.361, 7), (0.6925, 0.562, 12), (0.876, 0.548, 12), (0.749, 0.544, 7)]
SCENES = {
    "lights": lambda A: vertical_scene(f"{A}/beat1.jpg", 0.36, twinkle=(0, 0, 0.75, 0.35, 0.5, 12), shimmer=(0, 0.735, 1, 1),
                                       lights=[(0.2905, 0.719, 11, WARM, 0.35, 2), (0.3685, 0.721, 10, WARM, 0.35, 3), (0.33, 0.72, 60, HALO, 0.25, 4)]),
    "harbor": lambda A: vertical_scene(f"{A}/beat2.jpg", 0.745, shimmer=(0, 0.7, 1, 1),
                                       lights=[(x, y, r, WARM, 0.35, 10 + i) for i, (x, y, r) in enumerate(LANTERNS)] + [(0.75, 0.46, 190, (16, 10, 3), 0.25, 5)]),
    "storm": lambda A: vertical_scene(f"{A}/beat4.jpg", 0.755, rain=0.8, beam=(0.7125, 0.331, 640, 0.4), flashes=[0.5, 30.5], flash=0.4,
                                      lights=[(0.7125, 0.331, 22, (70, 50, 20), 0.15, 9), (0.7535, 0.531, 7, WARM, 0.3, 10)]),
    "morning": lambda A: vertical_scene(f"{A}/beat6.jpg", 0.735, bright=0.94, shimmer=(0, 0.72, 1, 1, 0.5),
                                        lights=[(0.7736, 0.759, 10, WARM, 0.35, 8), (0.7736, 0.759, 44, HALO, 0.3, 8)]),
}
TOP = {"lights": 0.16, "harbor": 0.7, "storm": 0.055, "morning": 0.05}  # text height, clear of lamps, boats and figures
DIM = {"lights": 0.6, "harbor": 0.7, "storm": 0.65, "morning": 0.72}
# (voice, scene, score second, loop offset, lines)
SHORTS = [
    ("A", "lights", 300, 0, ["On the fortieth night,", "a light that was not mine.", "I did not trust it.", "God help me,", "I sailed toward it anyway."]),
    ("B", "lights", 360, 25, ["Upon the fortieth night", "there burned a flame not mine.", "I trusted not its light,", "yet turned my helm",
                              "to meet its shine."]),
    ("A", "harbor", 900, 0, ["The keeper's voice was", "rope and salt and smoke.", "\u201cEach light along this coast", "is someone who refused",
                             "to drown alone.\u201d"]),
    ("B", "harbor", 960, 25, ["\u201cEach lamp that burneth here,\u201d", "the keeper said to me,", "\u201cis one who would not drown",
                              "alone upon the sea.\u201d"]),
    ("A", "storm", 2220, 0, ["When the last storm came,", "we bound our boats together,", "hull to hull,", "and hand to rope,", "and held."]),
    ("B", "storm", 2280, 25, ["Then came the final storm,", "and hull to hull we bound;", "and hand to rope we stood,", "and none of us was drowned."]),
    ("A", "morning", 2880, 0, ["Somewhere a house still burns", "its lamps for no one.", "Let it burn.", "I am the light now,", "out on the water."]),
    ("B", "morning", 3060, 25, ["Mine empty house may burn", "its lamps for none to see;", "I am the lantern now", "for him that's lost at sea."]),
]

if __name__ == "__main__":
    A, score, out = sys.argv[1:4]
    pick = [int(i) for i in sys.argv[4:]] or range(len(SHORTS))
    cache = {}
    if out != "test":
        os.makedirs(out, exist_ok=True)
    for i in pick:
        voice, sc, at, off, lines = SHORTS[i]
        if sc not in cache:
            cache.clear()
            cache[sc] = SCENES[sc](A)
        if out == "test":
            import numpy as np
            from PIL import Image
            f = Text(lines, 50, TOP[sc], 1.5, DUR - 4.5, dim=DIM.get(sc, 0.45)).apply(cache[sc].frame(15 + off), 15)
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((540, 960)).save(f"/home/claude/ch3/s_{i + 1:02d}.jpg", quality=88)
            continue
        path = f"{out}/ch3_short{i + 1:02d}_{voice}.mp4"
        make_short(path, cache[sc], lines, score, at, t_offset=off, top=TOP[sc], dim=DIM.get(sc, 0.45))
        print("made", path, flush=True)
