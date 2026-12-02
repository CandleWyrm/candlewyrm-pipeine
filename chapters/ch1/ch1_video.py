"""Chronicle I, Chapter I: The Leaving — assemble the 60-minute video.
Usage: python3 ch1_video.py test        -> still frames for checking
       python3 ch1_video.py render      -> unique 60 s segments
       python3 ch1_video.py assemble    -> concat + score -> final mp4"""
import os, sys, subprocess
import numpy as np
from PIL import Image
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", d) for d in ("music", "video")]
from scene_render import Scene, Poem, render_segment, W, H

D = "/home/claude/ch1"
SEG = f"{D}/seg"
os.makedirs(SEG, exist_ok=True)
WARM = (80, 50, 18)


def scenes():
    return {
        "study": Scene(f"{D}/study.jpg", drift=(10, 5), rain=0.55, rain_mask=(0.435, 0.33, 0.265), mist=0,
                       lights=[(0.161, 0.545, 16, WARM, 0.35, 1), (0.585, 0.505, 16, WARM, 0.35, 2),
                               (0.612, 0.54, 14, WARM, 0.35, 3), (0.454, 0.525, 9, WARM, 0.4, 4),
                               (0.658, 0.335, 18, (50, 38, 22), 0.15, 5)],
                       beam=(0.485, 0.287, 130, 0.18)),
        "calm": Scene(f"{D}/calm.jpg", mist=0.25, beam=(0.5375, 0.318, 520, 0.45),
                      lights=[(0.5375, 0.318, 20, (70, 55, 25), 0.1, 6), (0.548, 0.502, 9, WARM, 0.3, 7), (0.572, 0.5, 9, WARM, 0.3, 8)],
                      distant=(0.27, 0.47, 0.07, [9, 31, 47]), shimmer=(0.47, 0.58, 0.6, 0.97)),
        "storm": Scene(f"{D}/storm.jpg", rain=1.0, mist=0.35, beam=(0.569, 0.19, 620, 0.5),
                       lights=[(0.569, 0.19, 22, (70, 55, 25), 0.1, 9), (0.592, 0.352, 8, WARM, 0.3, 10)],
                       distant=(0.3, 0.25, 0.12, [17, 44])),
        "peak": Scene(f"{D}/stormpeak.jpg", drift=(34, 16), rain=1.2, mist=0.3, flashes=[0.0, 30.0],
                      lights=[(0.642, 0.74, 20, (90, 60, 20), 0.4, 11)]),
        "after": Scene(f"{D}/calm.jpg", crop=(0.0, 0.33, 0.5, 0.83), grade=(0.85, 0.92, 1.08), bright=0.82, mist=0.35,
                       lights=[(0.14, 0.4, 7, (60, 40, 15), 0.3, 12), (0.25, 0.41, 7, (60, 40, 15), 0.3, 13)],
                       distant=(0.54, 0.28, 0.1, [20, 50])),
    }


POEMS = {
    1: ["I left the lamps still burning in the empty house,", "that every passing ship might swear",
        "someone still waited at the glass,", "and none would know the rooms were bare."],
    2: ["The harbor sleeps. The bells have ceased their tolling.", "I take the oars the way a thief takes what he loves:",
        "in silence,", "and with both hands shaking."],
    3: ["Old keeper of my childhood, turn your eye away.", "You watched me waste a thousand nights on shore.",
        "Tonight I pass beneath you in the rain,", "and I will not ask you to guard me anymore."],
    4: ["I still hear her laughing down the hallway,", "though the hall is gone, and she is gone,",
        "and I am forty miles of black water", "from anywhere that laughter could be heard."],
    5: ["The heavens broke. The black sea rose like cathedrals", "and fell on me the way cathedrals fall.",
        "I screamed the names of everything I'd lost", "into the thunder,", "and the thunder screamed them back."],
    6: ["Dawn came grey, and did not ask my pardon.", "I was alive. That was the cruelest part:",
        "to be spared, and to be nowhere,", "and to have no one left to tell."],
}
ORDER = ["study", "calm", "storm", "peak", "after"]
POEM_AT = {3: 1, 8: 2, 15: 3, 28: 4, 40: 5, 52: 6}  # minute -> poem


def plan():
    """60 one-minute slots -> (segment file, render spec)."""
    slots = []
    for m in range(60):
        sc = ORDER[m // 12]
        if m == 0:
            slots.append(("intro", dict(scene="study", fade_in=6)))
        elif m == 59:
            slots.append(("outro", dict(scene="after", fade_out=20)))
        elif m in POEM_AT:
            slots.append((f"poem{POEM_AT[m]}", dict(scene=sc, poem=POEM_AT[m])))
        elif m % 12 == 0:
            slots.append((f"x_{ORDER[m // 12 - 1]}_{sc}", dict(scene=sc, prev=ORDER[m // 12 - 1])))
        else:
            slots.append((f"loop_{sc}", dict(scene=sc)))
    return slots


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "test":
        S = scenes()
        for name, t in [("study", 3.0), ("calm", 9.05), ("storm", 17.05), ("peak", 0.05), ("peak", 13.0), ("after", 20.05)]:
            f = S[name].frame(t)
            Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((960, 540)).save(f"{D}/t_{name}_{t}.jpg", quality=85)
        p = Poem(POEMS[5]); f = p.apply(S["peak"].frame(20.0), 20.0)
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((960, 540)).save(f"{D}/t_poem5.jpg", quality=85)
        p = Poem(POEMS[1]); f = p.apply(S["study"].frame(20.0), 20.0)
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((960, 540)).save(f"{D}/t_poem1.jpg", quality=85)
    elif mode == "render":
        S = scenes()
        done = set()
        for name, spec in plan():
            out = f"{SEG}/{name}.mp4"
            if name in done or os.path.exists(out):
                done.add(name); continue
            render_segment(out, S[spec["scene"]], poem=Poem(POEMS[spec["poem"]]) if spec.get("poem") else None,
                           prev=S[spec["prev"]] if spec.get("prev") else None,
                           fade_in=spec.get("fade_in", 0), fade_out=spec.get("fade_out", 0))
            done.add(name)
            print("rendered", name, flush=True)
    elif mode == "assemble":
        with open(f"{SEG}/list.txt", "w") as fh:
            for name, _ in plan():
                fh.write(f"file '{SEG}/{name}.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{SEG}/list.txt",
                        "-i", f"{D}/ch1_score.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", "-movflags", "+faststart", f"{D}/Candlewyrm_Ch1_The_Leaving.mp4"], check=True)
        print("assembled")
