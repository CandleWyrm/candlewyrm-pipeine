"""The Nocturne: 150-minute video. Calm paintings only, graded darker, drift at half speed (120 s loops), one poem per painting,
and the last 30 minutes fade slowly to near-black.
Usage: python3 nocturne_video.py test | render [k of n] | heads [k of n] | assemble"""
import os, sys, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "video")]
import scene_render as sr
sr.LOOP = 120; sr.N = sr.FPS * sr.LOOP  # every effect is periodic in LOOP, so doubling it halves all motion
sr.ENC = ["-c:v", "libx264", "-preset", "slow", "-b:v", "265k", "-maxrate", "420k", "-bufsize", "2400k", "-pix_fmt", "yuv420p",
          "-g", "480", "-bf", "5", "-r", str(sr.FPS), "-an"]
ENC_MAIN = sr.ENC
ENC_DIM = ["-crf" if a == "-b:v" else "28" if a == "265k" else a for a in sr.ENC]  # the fading half hour needs far fewer bits
from scene_render import Scene, Poem, render_segment

D = "/home/claude/noc"
R = os.path.join(HERE, "..", "..", "assets")
SEG = f"{D}/seg"
os.makedirs(SEG, exist_ok=True)
WARM, HALO = (64, 40, 14), (21, 13, 4)
LANTERNS = [(0.694, 0.295, 8), (0.6415, 0.366, 7), (0.6705, 0.362, 8), (0.622, 0.404, 7), (0.748, 0.419, 8), (0.7955, 0.439, 9),
            (0.824, 0.396, 7), (0.855, 0.419, 8), (0.8915, 0.361, 7), (0.6925, 0.562, 12), (0.5465, 0.578, 8),
            (0.5865, 0.594, 7), (0.876, 0.548, 12), (0.184, 0.503, 7), (0.0505, 0.55, 8)]

SCENES = {
    "study": lambda: Scene(f"{R}/ch1/study.jpg", bright=0.8, drift=(10, 5), beam=(0.485, 0.287, 130, 0.14),
                           lights=[(0.161, 0.545, 16, WARM, 0.35, 1), (0.585, 0.505, 16, WARM, 0.35, 2), (0.612, 0.54, 14, WARM, 0.35, 3),
                                   (0.454, 0.525, 9, WARM, 0.4, 4)]),
    "after": lambda: Scene(f"{R}/ch1/calm.jpg", crop=(0.0, 0.33, 0.5, 0.83), grade=(0.85, 0.92, 1.08), bright=0.7, mist=0.25,
                           lights=[(0.14, 0.4, 7, (50, 34, 13), 0.3, 12), (0.25, 0.41, 7, (50, 34, 13), 0.3, 13)]),
    "sky": lambda: Scene(f"{R}/ch2/beat1.jpg", bright=0.85, drift=(24, 10), twinkle=(0, 0, 1, 0.7, 0.4, 8), shimmer=(0, 0.72, 1, 1, 0.6),
                         lights=[(0.599, 0.695, 9, WARM, 0.35, 1), (0.599, 0.695, 34, HALO, 0.3, 1)]),
    "cabin": lambda: Scene(f"{R}/ch2/beat2.jpg", bright=0.82, drift=(12, 7),
                           lights=[(0.3135, 0.475, 20, (50, 30, 10), 0.35, 2), (0.3135, 0.48, 150, (28, 17, 6), 0.35, 2)]),
    "wake": lambda: Scene(f"{R}/ch2/beat5.jpg", bright=0.82, drift=(26, 12), shimmer=(0, 0.58, 1, 1, 0.5), twinkle=(0, 0.56, 1, 1, 0.4, 30),
                          lights=[(0.770, 0.529, 9, WARM, 0.35, 5), (0.770, 0.527, 46, HALO, 0.3, 5)]),
    "lights": lambda: Scene(f"{R}/ch3/beat1.jpg", bright=0.88, drift=(26, 11), twinkle=(0, 0, 0.75, 0.35, 0.45, 8), shimmer=(0, 0.735, 1, 1, 0.6),
                            lights=[(0.8745, 0.692, 11, WARM, 0.35, 1), (0.8745, 0.692, 60, HALO, 0.3, 1),
                                    (0.2905, 0.719, 11, WARM, 0.35, 2), (0.3685, 0.721, 10, WARM, 0.35, 3)]),
    "harbor": lambda: Scene(f"{R}/ch3/beat2.jpg", bright=0.85, drift=(24, 10), shimmer=(0, 0.64, 1, 1, 0.6),
                            lights=[(x, y, r, WARM, 0.35, 10 + i) for i, (x, y, r) in enumerate(LANTERNS)]
                            + [(0.324, 0.2395, 9, (96, 72, 32), 0.1, 6), (0.324, 0.2395, 34, HALO, 0.1, 6)]),
    "dawn": lambda: Scene(f"{R}/ch3/beat5.jpg", bright=0.68, drift=(26, 11), shimmer=(0, 0.745, 1, 1, 0.35),
                          lights=[(0.698, 0.569, 70, (24, 17, 6), 0.06, 7), (0.7925, 0.738, 8, WARM, 0.35, 8)]),
}
POEMS = {  # scene -> (lines, placement)
    "study": (["I left the lamps still burning in the empty house,", "that every passing ship might swear", "someone still waited at the glass,",
               "and none would know the rooms were bare."], dict(dim=0.6)),
    "after": (["Dawn came grey, and did not ask my pardon.", "I was alive. That was the cruelest part:", "to be spared, and to be nowhere,",
               "and to have no one left to tell."], dict(dim=0.5)),
    "sky": (["Forty nights alone,", "and the silence learned my name.", "Now it sits beside me at the tiller",
             "like an old dog that followed me from home,", "asking nothing. Staying."], dict(dim=0.68)),
    "cabin": (["I burn one candle every night.", "Not for the dark;", "the dark I've made my own.", "But so if heaven looks across this water,",
               "it will see someone here, not wholly gone."], dict(cx=0.69, size=46, top=0.08, dim=0.55)),
    "wake": (["The sea burned green behind me as I sailed,", "as though the drowned were lighting lanterns", "for every soul who'd come this far",
              "and not yet learned the way back home."], dict(cx=0.35, size=48)),
    "lights": (["On the fortieth night, a light that was not mine.", "I had forgotten other fires could burn.", "I did not trust it.",
                "God help me,", "I sailed toward it anyway."], dict(cx=0.37, size=48, dim=0.5)),
    "harbor": (["The keeper's voice was rope and salt and smoke.", "\u201cEach light along this coast,\u201d she said,",
                "\u201cis someone who refused to drown alone.\u201d"], dict(cx=0.4, size=46, top=0.75, dim=0.7)),
    "dawn": (["I thought that freedom was the leaving.", "It was not. It never was.", "It is the waking,", "every grey and ordinary morning,",
              "and choosing, once again, to stay."], dict(cx=0.33, size=48, dim=0.6)),
}
STARTS = [(0, "study"), (16, "after"), (32, "sky"), (48, "cabin"), (62, "wake"), (82, "lights"), (92, "harbor"), (106, "dawn")]  # minutes
POEM_AT = {4: "study", 22: "after", 38: "sky", 54: "cabin", 70: "wake", 86: "lights", 98: "harbor", 112: "dawn"}
FADE0, END = 120, 150


class SlowPoem:
    def __init__(self, sc):
        self.p = Poem(POEMS[sc][0], **POEMS[sc][1])

    def apply(self, f, t):
        return self.p.apply(f, t / 2)  # twice the fade, twice the hold


class Dimming:
    """The dawn, falling asleep: slot k of 15, from full to near-black."""
    def __init__(self, scene, k):
        self.s, self.k = scene, k

    def frame(self, t):
        u = (self.k + t / 120) / ((END - FADE0) / 2)
        return self.s.frame(t) * (0.035 + 0.965 * (1 - u) ** 1.7)


def scene_at(m):
    return [n for s, n in STARTS if s <= m][-1]


def plan():
    starts = dict(STARTS); slots = []
    for m in range(0, END, 2):
        sc = scene_at(m)
        if m == 0:
            slots.append(("intro", dict(scene=sc, fade_in=8)))
        elif m >= FADE0:
            slots.append((f"dim{(m - FADE0) // 2:02d}", dict(scene=sc, dim=(m - FADE0) // 2, fade_out=40 if m == END - 2 else 0)))
        elif m in POEM_AT:
            slots.append((f"poem_{sc}", dict(scene=sc, poem=sc)))
        elif m in starts:
            slots.append((f"x_{scene_at(m - 1)}_{sc}", dict(scene=sc, prev=scene_at(m - 1))))
        else:
            slots.append((f"loop_{sc}", dict(scene=sc)))
    return slots


if __name__ == "__main__":
    mode = sys.argv[1]; cache = {}

    def S(n):
        if n not in cache:
            cache[n] = SCENES[n]()
        return cache[n]

    if mode == "test":
        for n in SCENES:
            f = SlowPoem(n).apply(S(n).frame(50.0), 50.0)
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((960, 540)).save(f"{D}/t_{n}.jpg", quality=88)
            cache.clear()
    elif mode == "render":
        k, n = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
        for name, spec in list(dict(plan()).items())[k::n]:
            out = f"{SEG}/{name}.mp4"
            if os.path.exists(out):
                continue
            for c in [c for c in cache if c not in (spec["scene"], spec.get("prev"))]:
                del cache[c]
            sc = S(spec["scene"])
            sr.ENC = ENC_DIM if "dim" in spec else ENC_MAIN
            render_segment(out, Dimming(sc, spec["dim"]) if "dim" in spec else sc, poem=SlowPoem(spec["poem"]) if "poem" in spec else None,
                           prev=S(spec["prev"]) if "prev" in spec else None, fade_in=spec.get("fade_in", 0), fade_out=spec.get("fade_out", 0), xfade=12.0)
            print("rendered", name, flush=True)
    elif mode == "heads":
        k, n = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
        sr.N = 480; sr.ENC = ["-crf" if a == "-b:v" else "29" if a == "265k" else a for a in ENC_MAIN]
        os.makedirs(f"{D}/fixed", exist_ok=True)
        for name, spec in [x for x in dict(plan()).items() if "dim" not in x[1]][k::n]:
            src, head, out = f"{SEG}/{name}.mp4", f"{D}/fixed/{name}_head.mp4", f"{D}/fixed/{name}.mp4"
            if os.path.exists(out):
                continue
            for c in [c for c in cache if c not in (spec["scene"], spec.get("prev"))]:
                del cache[c]
            render_segment(head, S(spec["scene"]), poem=SlowPoem(spec["poem"]) if "poem" in spec else None,
                           prev=S(spec["prev"]) if "prev" in spec else None, fade_in=spec.get("fade_in", 0), xfade=12.0)
            rest = head.replace("_head", "_rest")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "20", "-i", src, "-c", "copy", rest], check=True)
            lst = head.replace("_head.mp4", ".txt")
            open(lst, "w").write(f"file '{head}'\nfile '{rest}'\n")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
            print("head", name, os.path.getsize(src), "->", os.path.getsize(out), flush=True)
    elif mode == "assemble":
        with open(f"{SEG}/list.txt", "w") as fh:
            fh.writelines(f"file '{SEG}/{name}.mp4'\n" for name, _ in plan())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{SEG}/list.txt", "-i", f"{D}/nocturne_score.wav",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "80k", "-shortest", "-movflags", "+faststart",
                        f"{D}/Candlewyrm_The_Journeyman_Nocturne.mp4"], check=True)
        print("assembled")
