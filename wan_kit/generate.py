"""Generate horror-reel background clips with Alibaba Wan (Model Studio, international).

Run:  py generate.py                 horror clips (shots.json)
      py generate.py comedy.json     comedy clips (comedy.json)
Reads settings from .env next to this file and shots from shots.json.
Clips are saved to clips/<story>/<shot>.mp4. Existing clips are skipped, so it is safe to re-run.
Only Python's standard library is used: nothing to install.
"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))

def load_env():
    env = {}
    p = os.path.join(HERE, ".env")
    if not os.path.exists(p):
        sys.exit("No .env file. Copy .env.example to .env and paste your API key into it.")
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); env[k.strip()] = v.strip().strip('"')
    return env

ENV = load_env()
KEY = ENV.get("DASHSCOPE_API_KEY", "")
BASE = ENV.get("BASE_URL", "https://dashscope-intl.aliyuncs.com").rstrip("/")
MODEL = ENV.get("MODEL", "wan2.7-t2v")
RES = ENV.get("RESOLUTION", "720P")
PRICE = float(ENV.get("USD_PER_SECOND", "0.10"))
if not KEY or KEY.startswith("sk-xxxx"):
    sys.exit("Paste your Model Studio API key into .env (DASHSCOPE_API_KEY=...).")

def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 method="POST" if body else "GET")
    req.add_header("Authorization", f"Bearer {KEY}")
    if body:
        req.add_header("Content-Type", "application/json"); req.add_header("X-DashScope-Async", "enable")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "body": e.read().decode(errors="replace")}

def make(job):
    story, i, shot, out = job
    body = {"model": MODEL,
            "input": {"prompt": shot["prompt"] + ", " + STYLE, "negative_prompt": NEG},
            "parameters": {"resolution": RES, "ratio": "9:16", "duration": shot.get("seconds", 5),
                           "prompt_extend": True, "watermark": False}}
    r = call(f"{BASE}/api/v1/services/aigc/video-generation/video-synthesis", body)
    tid = r.get("output", {}).get("task_id")
    if not tid:
        return f"FAILED to start {story}/{i}: {r}"
    while True:
        time.sleep(15)
        s = call(f"{BASE}/api/v1/tasks/{tid}").get("output", {})
        st = s.get("task_status")
        if st == "SUCCEEDED":
            urllib.request.urlretrieve(s["video_url"], out)
            return f"done   {story}/{i}"
        if st in ("FAILED", "CANCELED", "UNKNOWN"):
            return f"FAILED {story}/{i}: {s.get('message', s)}"

args = sys.argv[1:]
shots_file = "shots.json"
if args and args[0].endswith(".json"):
    shots_file = args.pop(0)
cfg = json.load(open(os.path.join(HERE, shots_file), encoding="utf-8"))
STYLE, NEG = cfg["style"], cfg["negative"]
only = args  # optional: story names to generate
jobs, secs = [], 0
for story, shots in cfg["stories"].items():
    if only and story not in only: continue
    d = os.path.join(HERE, "clips", story); os.makedirs(d, exist_ok=True)
    for i, shot in enumerate(shots, 1):
        out = os.path.join(d, f"{i}.mp4")
        if not os.path.exists(out):
            jobs.append((story, i, shot, out)); secs += shot.get("seconds", 5)
if not jobs:
    sys.exit("All clips already exist.")
print(f"{len(jobs)} clips, {secs} seconds of video with {MODEL} at {RES}. Estimated cost about ${secs * PRICE:.2f}.")
if input("Type yes to start: ").strip().lower() != "yes":
    sys.exit("Cancelled.")
with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(make, jobs):
        print(msg, flush=True)
print("Finished. Tell Claude the clips are ready.")
