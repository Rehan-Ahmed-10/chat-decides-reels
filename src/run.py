import sys, importlib, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
mods = ["final", "horror", "comedy", "toon"]
reels = {}
for m in mods:
    try:
        mod = importlib.import_module(m)
    except ModuleNotFoundError:
        continue
    for v in vars(mod).values():
        if isinstance(v, type) and getattr(v, "name", "reel") != "reel" and v.__module__ == m:
            reels[v.name] = v
which = sys.argv[1]
frames = None
if len(sys.argv) > 2:
    frames = [int(x) for x in sys.argv[2].split(",")]
for name, cls in sorted(reels.items()):
    if which == "all" or name.startswith(which):
        t = time.time()
        cls().render(frames_only=frames)
        print(name, "done", round(time.time() - t, 1), "s", flush=True)
