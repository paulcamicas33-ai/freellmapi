import sys, time, os
from engine import pick_seed, render
from videos import VIDEOS_MEME as VIDEOS
OUT = "videos/musiques-memes"
os.makedirs(OUT, exist_ok=True)
for v in VIDEOS:
    if len(sys.argv) > 1 and not any(v["slug"].startswith(a) for a in sys.argv[1:]):
        continue
    t0 = time.time()
    res = pick_seed(v, *v["target"], tries=80)
    tot = render(v, res, f"{OUT}/{v['slug']}.mp4", f"{OUT}/{v['slug']}.wav")
    print(v["slug"], f"durée {tot:.1f}s", f"rendu {time.time()-t0:.0f}s", flush=True)
