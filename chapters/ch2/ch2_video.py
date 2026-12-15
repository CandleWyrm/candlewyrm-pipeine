"""Chronicle I, Chapter II: Sanctuary in the Dark — assemble the 60-minute video.
Usage: python3 ch2_video.py test              -> still frames for checking
       python3 ch2_video.py render [k of n]   -> unique 60 s segments (e.g. `render 0 2` and `render 1 2` in parallel)
       python3 ch2_video.py assemble          -> concat + score -> final mp4"""
import os, sys, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", d) for d in ("music", "video")]
from scene_render import Scene, Poem, render_segment

D = "/home/claude/ch2"
A = os.path.join(HERE, "..", "..", "assets", "ch2")
SEG = f"{D}/seg"
os.makedirs(SEG, exist_ok=True)
WARM, HALO = (80, 50, 18), (26, 16, 5)

SCENES = {
    "sky": lambda: Scene(f"{A}/beat1.jpg", drift=(24, 10), twinkle=(0, 0, 1, 0.7, 0.45, 8), shimmer=(0, 0.72, 1, 1),
                         lights=[(0.599, 0.695, 9, WARM, 0.35, 1), (0.599, 0.695, 34, HALO, 0.3, 1)]),
    "cabin": lambda: Scene(f"{A}/beat2.jpg", drift=(12, 7),
                           lights=[(0.3135, 0.475, 20, (60, 36, 12), 0.35, 2), (0.3135, 0.48, 150, (34, 20, 7), 0.35, 2)]),
    "fog": lambda: Scene(f"{A}/beat3.jpg", drift=(26, 10), mist=0.22, shimmer=(0, 0.82, 1, 1),
                         lights=[(0.788, 0.672, 9, WARM, 0.3, 3), (0.788, 0.668, 70, (38, 24, 8), 0.3, 3)]),
    "whale": lambda: Scene(f"{A}/beat4.jpg", drift=(30, 16), shimmer=(0, 0, 1, 1), twinkle=(0.45, 0, 0.85, 0.65, 0.3, 14),
                           lights=[(0.7085, 0.305, 8, WARM, 0.3, 4), (0.7085, 0.3, 44, HALO, 0.3, 4)]),
    "wake": lambda: Scene(f"{A}/beat5.jpg", drift=(26, 12), shimmer=(0, 0.58, 1, 1), twinkle=(0, 0.56, 1, 1, 0.5, 30),
                          lights=[(0.770, 0.529, 9, WARM, 0.35, 5), (0.770, 0.527, 46, HALO, 0.3, 5)]),
    # cropped so the boat sits right of centre and the poems have the open sky
    "stars": lambda: Scene(f"{A}/beat6.jpg", crop=(0, 0.06, 0.8, 0.86), drift=(22, 10), shimmer=(0, 0.69, 1, 1), twinkle=(0, 0, 1, 0.6, 0.5, 8),
                           lights=[(0.6359, 0.31, 10, WARM, 0.2, 6), (0.6265, 0.619, 10, WARM, 0.2, 7), (0.6359, 0.31, 54, HALO, 0.2, 6)]),
}
POEMS = {
    1: ["Forty nights alone,", "and the silence learned my name.", "Now it sits beside me at the tiller",
        "like an old dog that followed me from home,", "asking nothing. Staying."],
    2: ["I burn one candle every night.", "Not for the dark;", "the dark I've made my own.",
        "But so if heaven looks across this water,", "it will see someone here, not wholly gone."],
    3: ["Something vast rose", "beneath the hull tonight,", "older than grief, older than any name,",
        "and breathed once in the dark beside me,", "and sank. And I was not afraid."],
    4: ["The sea burned green behind me as I sailed,", "as though the drowned were lighting lanterns",
        "for every soul who'd come this far", "and not yet learned the way back home."],
    5: ["I thought the weight would drag me under.", "It did not. It settled in the hull", "and held me steady.",
        "No one tells the grieving this:", "the thing that nearly drowns you", "is the thing that keeps you", "upright in the storm."],
    6: ["I wrote a name inside the final page,", "then closed the book", "and held it to my chest.",
        "The dark can have the ocean and the stars.", "It cannot have the rest."],
}
PLACE = {1: dict(dim=0.68), 2: dict(cx=0.69, size=46, top=0.08, dim=0.55), 3: dict(cx=0.34, size=50, dim=0.5), 4: dict(cx=0.35, size=48),
         5: dict(cx=0.3, size=44, top=0.1), 6: dict(cx=0.3, size=44)}  # keeps text off the boats and flames
STARTS = [(0, "sky"), (12, "cabin"), (18, "fog"), (24, "whale"), (36, "wake"), (48, "stars")]
POEM_AT = {3: 1, 14: 2, 31: 3, 40: 4, 51: 5, 56: 6}  # minute -> poem; the whale's lands just after the crest


def scene_at(m):
    return [n for s, n in STARTS if s <= m][-1]


def plan():
    """60 one-minute slots -> (segment name, render spec)."""
    starts = dict(STARTS); slots = []
    for m in range(60):
        sc = scene_at(m)
        if m == 0:
            slots.append(("intro", dict(scene=sc, fade_in=6)))
        elif m == 59:
            slots.append(("outro", dict(scene=sc, fade_out=20)))
        elif m in POEM_AT:
            slots.append((f"poem{POEM_AT[m]}", dict(scene=sc, poem=POEM_AT[m])))
        elif m in starts:
            slots.append((f"x_{scene_at(m - 1)}_{sc}", dict(scene=sc, prev=scene_at(m - 1))))
        else:
            slots.append((f"loop_{sc}", dict(scene=sc)))
    return slots


def poem(i):
    return Poem(POEMS[i], **PLACE[i])


if __name__ == "__main__":
    mode = sys.argv[1]
    cache = {}

    def S(n):
        if n not in cache:
            cache[n] = SCENES[n]()
        return cache[n]

    if mode == "test":
        for n in SCENES:
            for tag, p in [("plain", None)] + [(f"poem{i}", i) for m, i in POEM_AT.items() if scene_at(m) == n]:
                f = S(n).frame(25.0)
                if p:
                    f = poem(p).apply(f, 25.0)
                Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((960, 540)).save(f"{D}/t_{n}_{tag}.jpg", quality=88)
            cache.clear()
    elif mode == "render":
        k, n = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
        uniq = list(dict(plan()).items())
        for name, spec in uniq[k::n]:
            out = f"{SEG}/{name}.mp4"
            if os.path.exists(out):
                continue
            for c in [c for c in cache if c not in (spec["scene"], spec.get("prev"))]:
                del cache[c]
            render_segment(out, S(spec["scene"]), poem=poem(spec["poem"]) if spec.get("poem") else None,
                           prev=S(spec["prev"]) if spec.get("prev") else None,
                           fade_in=spec.get("fade_in", 0), fade_out=spec.get("fade_out", 0))
            print("rendered", name, flush=True)
    elif mode == "assemble":
        with open(f"{SEG}/list.txt", "w") as fh:
            for name, _ in plan():
                fh.write(f"file '{SEG}/{name}.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{SEG}/list.txt",
                        "-i", f"{D}/ch2_score.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                        "-shortest", "-movflags", "+faststart", f"{D}/Candlewyrm_Ch2_Sanctuary_in_the_Dark.mp4"], check=True)
        print("assembled")
