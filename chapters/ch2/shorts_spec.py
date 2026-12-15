"""Chapter II Shorts: 8 shorts in 4 pairs, alternating poetry Voice A (modern) and Voice B (archaic).
Usage: python3 shorts_spec.py <assets_dir> <score_wav> <out_dir> [index ...]   (or `test` as out_dir for stills)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", d) for d in ("video", "music")]
from shorts import vertical_scene, make_short, Text, DUR

WARM, HALO = (80, 50, 18), (26, 16, 5)
SCENES = {
    "sky": lambda A: vertical_scene(f"{A}/beat1.jpg", 0.62, twinkle=(0, 0, 1, 0.7, 0.45, 12), shimmer=(0, 0.72, 1, 1),
                                    lights=[(0.599, 0.695, 9, WARM, 0.35, 1), (0.599, 0.695, 34, HALO, 0.3, 1)]),
    "cabin": lambda A: vertical_scene(f"{A}/beat2.jpg", 0.375, drift=(8, 10),
                                      lights=[(0.3135, 0.475, 20, (60, 36, 12), 0.35, 2), (0.3135, 0.48, 130, (34, 20, 7), 0.35, 2)]),
    "whale": lambda A: vertical_scene(f"{A}/beat4.jpg", 0.735, shimmer=(0, 0, 1, 1), twinkle=(0, 0, 1, 0.65, 0.3, 20),
                                      lights=[(0.7085, 0.305, 8, WARM, 0.3, 4), (0.7085, 0.3, 44, HALO, 0.3, 4)]),
    "wake": lambda A: vertical_scene(f"{A}/beat5.jpg", 0.66, shimmer=(0, 0.58, 1, 1), twinkle=(0, 0.56, 1, 1, 0.5, 45),
                                     lights=[(0.770, 0.529, 9, WARM, 0.35, 5), (0.770, 0.527, 46, HALO, 0.3, 5)]),
}
TOP = {"sky": 0.16, "cabin": 0.12, "whale": 0.485, "wake": 0.64}  # text height, clear of boat, flame and whale's eye
DIM = {"sky": 0.68}
# (voice, scene, score second, loop offset, lines)
SHORTS = [
    ("A", "sky", 300, 0, ["Forty nights alone,", "and the silence learned my name.", "Now it sits beside me at the tiller",
                          "like an old dog", "that followed me from home."]),
    ("B", "sky", 480, 25, ["Full forty nights alone,", "and silence learned my name;", "a faithful hound,", "it sits beside my helm,",
                           "and makes no claim."]),
    ("A", "cabin", 720, 0, ["I burn one candle every night.", "Not for the dark;", "the dark I've made my own.",
                            "But so if heaven looks", "across this water,", "it will see someone here."]),
    ("B", "cabin", 900, 25, ["One taper burn I", "nightly on the deep,", "that, heaven, shouldst thou look", "across the sea,",
                             "thou find some soul here yet", "its vigil keep."]),
    ("A", "whale", 1835, 0, ["Something vast rose", "beneath the hull tonight,", "and breathed once", "in the dark beside me,",
                             "and sank. And I was not afraid."]),
    ("B", "whale", 1818, 25, ["Some vastness rose", "beneath my keel this night,", "more old than grief,",
                              "and breathed, and sank from sight;", "and I, I knew no fright."]),
    ("A", "wake", 2520, 0, ["The sea burned green", "behind me as I sailed,", "as though the drowned", "were lighting lanterns."]),
    ("B", "wake", 2580, 25, ["Green burned the sea", "behind my wandering keel,", "as though the drowned", "their lanterns would reveal."]),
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
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((540, 960)).save(f"/home/claude/ch2/s_{i + 1:02d}.jpg", quality=88)
            continue
        path = f"{out}/ch2_short{i + 1:02d}_{voice}.mp4"
        make_short(path, cache[sc], lines, score, at, t_offset=off, top=TOP[sc], dim=DIM.get(sc, 0.45))
        print("made", path, flush=True)
