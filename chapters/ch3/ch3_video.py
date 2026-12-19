"""Chronicle I, Chapter III: The Harbor of Strangers — assemble the 60-minute video.
Usage: python3 ch3_video.py test              -> still frames for checking
       python3 ch3_video.py render [k of n]   -> unique 60 s segments (e.g. `render 0 2` and `render 1 2` in parallel)
       python3 ch3_video.py assemble          -> concat + score -> final mp4"""
import os, sys, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", d) for d in ("music", "video")]
from scene_render import Scene, Poem, render_segment

D = "/home/claude/ch3"
A = os.path.join(HERE, "..", "..", "assets", "ch3")
SEG = f"{D}/seg"
os.makedirs(SEG, exist_ok=True)
WARM, HALO = (80, 50, 18), (26, 16, 5)
# lanterns strung across the harbour: (x, y, core radius) in painting fractions
LANTERNS = [(0.694, 0.295, 8), (0.6415, 0.366, 7), (0.6705, 0.362, 8), (0.622, 0.404, 7), (0.748, 0.419, 8), (0.7955, 0.439, 9),
            (0.824, 0.396, 7), (0.855, 0.419, 8), (0.8915, 0.361, 7), (0.762, 0.471, 7), (0.6925, 0.562, 12), (0.5465, 0.578, 8),
            (0.5865, 0.594, 7), (0.876, 0.548, 12), (0.749, 0.544, 7), (0.184, 0.503, 7), (0.0505, 0.55, 8)]

SCENES = {
    "lights": lambda: Scene(f"{A}/beat1.jpg", drift=(26, 11), twinkle=(0, 0, 0.75, 0.35, 0.5, 8), shimmer=(0, 0.735, 1, 1),
                            lights=[(0.8745, 0.692, 11, WARM, 0.35, 1), (0.8745, 0.692, 60, HALO, 0.3, 1),
                                    (0.2905, 0.719, 11, WARM, 0.35, 2), (0.3685, 0.721, 10, WARM, 0.35, 3), (0.33, 0.72, 60, HALO, 0.25, 4)]),
    # the painted lighthouse is dark; its lamp is lit here
    "harbor": lambda: Scene(f"{A}/beat2.jpg", drift=(24, 10), mist=0.12, shimmer=(0, 0.64, 1, 1), beam=(0.324, 0.2395, 420, 0.28),
                            lights=[(x, y, r, WARM, 0.35, 10 + i) for i, (x, y, r) in enumerate(LANTERNS)]
                            + [(0.75, 0.46, 190, (16, 10, 3), 0.25, 5), (0.324, 0.2395, 9, (120, 90, 40), 0.1, 6), (0.324, 0.2395, 34, HALO, 0.1, 6)]),
    "hall": lambda: Scene(f"{A}/beat3.jpg", drift=(12, 7),
                          lights=[(0.499, 0.305, 20, (60, 38, 14), 0.3, 2), (0.499, 0.33, 210, (30, 18, 6), 0.3, 2),
                                  (0.062, 0.575, 70, (40, 14, 4), 0.5, 3)]),
    "storm": lambda: Scene(f"{A}/beat4.jpg", drift=(32, 15), rain=0.8, mist=0.2, beam=(0.7125, 0.331, 640, 0.42), flashes=[0.0, 30.0], flash=0.35,
                           distant=(0.18, 0.5, 0.1, [11, 19, 48]), lights=[(0.7125, 0.331, 22, (70, 50, 20), 0.15, 9), (0.7535, 0.531, 7, WARM, 0.3, 10)]),
    "dawn": lambda: Scene(f"{A}/beat5.jpg", bright=0.9, drift=(26, 11), shimmer=(0, 0.745, 1, 1, 0.4),
                          lights=[(0.698, 0.569, 70, (30, 22, 8), 0.06, 7), (0.7925, 0.738, 8, WARM, 0.35, 8)]),
    "morning": lambda: Scene(f"{A}/beat6.jpg", crop=(0.004, 0.004, 0.996, 0.99), bright=0.94, drift=(28, 12), shimmer=(0, 0.72, 1, 1, 0.5),
                             lights=[(0.774, 0.77, 10, WARM, 0.35, 8), (0.774, 0.77, 44, HALO, 0.3, 8), (0.8485, 0.503, 10, (50, 38, 16), 0.1, 9)]),
}
POEMS = {
    1: ["On the fortieth night, a light that was not mine.", "I had forgotten other fires could burn.", "I did not trust it.",
        "God help me,", "I sailed toward it anyway."],
    2: ["No one asked me where I'd come from.", "Every face around that table", "wore the look I'd worn for months:",
        "someone who had burned a bridge", "and stayed to watch it fall."],
    3: ["The keeper's voice was rope and salt and smoke.", "\u201cEach light along this coast,\u201d she said,",
        "\u201cis someone who refused to drown alone.\u201d"],
    4: ["When the last storm came, we bound our boats together,", "hull to hull, and hand to rope, and held,",
        "and when the sea came for us,", "it came for all of us,", "and for the first time in my life", "I was not afraid to lose."],
    5: ["I thought that freedom was the leaving.", "It was not. It never was.", "It is the waking,", "every grey and ordinary morning,",
        "and choosing, once again, to stay."],
    6: ["Somewhere a house still burns its lamps for no one.", "Let it. Let it burn.", "I am the light now, out on the water,",
        "for someone else to find."],
}
PLACE = {1: dict(cx=0.37, size=48, dim=0.5), 2: dict(cx=0.4, size=42, top=0.65, dim=0.8), 3: dict(cx=0.4, size=42, top=0.73, dim=0.8),
         4: dict(cx=0.46, size=40, top=0.05, dim=0.6), 5: dict(cx=0.33, size=48, dim=0.66), 6: dict(cx=0.325, size=40, top=0.07, dim=0.62)}
STARTS = [(0, "lights"), (10, "harbor"), (20, "hall"), (33, "storm"), (43, "dawn"), (53, "morning")]
POEM_AT = {4: 1, 22: 2, 28: 3, 39: 4, 47: 5, 56: 6}  # minute -> poem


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
                        "-i", f"{D}/ch3_score.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                        "-shortest", "-movflags", "+faststart", f"{D}/Candlewyrm_Ch3_The_Harbor_of_Strangers.mp4"], check=True)
        print("assembled")
