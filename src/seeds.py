import sys; sys.path.insert(0,'.')
from base import *
import set1, set2
def ring_time(cls, seed):
    cls.seed = seed; r = cls(); r.setup()
    for i in range(int(45*FPS)):
        t = i/FPS
        for s in range(8): r.step(t + s/(8*FPS), 1/(8*FPS))
        if r.escaped_at is not None: return r.escaped_at
    return None
def battle_time(cls, seed):
    cls.seed = seed; r = cls(); r.setup()
    for i in range(int(45*FPS)):
        t = i/FPS
        if t > 1.0:
            for s in range(6): r.step(t, 1/(6*FPS))
        if r.win: return r.win[1]
    return None
which = sys.argv[1]
for seed in range(40):
    if which == "ring": tm = ring_time(set1.RingEscape, seed)
    elif which == "guess": tm = ring_time(set2.BounceGuess, seed)
    else: tm = battle_time(set2.GCCBattle, seed)
    print(seed, tm, flush=True)
