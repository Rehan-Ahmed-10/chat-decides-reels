"""One-minute versions: multi-round tournaments with a running score, or longer single runs."""
from base import *
import set1, set2, set3
from collections import Counter


class Multi(Reel):
    inner = None          # class to run each round
    seeds = None          # optional explicit seeds per round
    start_before = 44.0   # don't start a new round after this many seconds
    max_rounds = 8
    duration = 80
    tally_label = "Wins"
    show_tally = True

    def setup(self):
        self.wins = Counter(); self.k = 0; self.final_t = None; self.banner_t = 0.0
        self.new_round(0.0)

    def make(self, k):
        cls = self.inner
        inst = cls.__new__(cls)
        if self.seeds: inst.seed = self.seeds[k % len(self.seeds)]
        else: inst.seed = 1000 + k * 17
        inst.round_idx = k
        inst.__init__()
        inst.note = lambda tt, *a, _o=self: _o.note(tt + _o.r0, *a)
        inst.setup()
        if inst.trails:
            inst.trail = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            tc = cairo.Context(inst.trail); tc.set_source_rgb(*BG); tc.paint(); inst.tctx = tc
        return inst

    def new_round(self, t):
        self.cur = self.make(self.k); self.r0 = t; self.i0 = int(t * FPS); self.banner_t = t

    def frame(self, ctx, i, t):
        lt = t - self.r0
        self.cur.frame(ctx, i - self.i0, lt)
        c = self.cur
        if self.final_t is None and c.end_t is not None and lt > c.end_t + 2.3:
            w = c.winner() if hasattr(c, "winner") else None
            if w: self.wins[w] += 1
            self.k += 1
            if t < self.start_before and self.k < self.max_rounds:
                self.new_round(t)
            else:
                self.final_t = t; self.end_t = t + 0.6
                for f in (392, 523.25, 659.25, 783.99, 1046.5): self.note(t + 0.05, f, 0.45, "bell")

    def overlay(self, ctx, t):
        self.cur.overlay(ctx, t - self.r0)
        if self.final_t is None:
            text(ctx, f"ROUND {self.k + 1}", W - 40, 355, 32, rgb=(1, 0.85, 0.3), align="right")
            if self.show_tally and self.wins:
                s = "  ".join(f"{n} {v}" for n, v in self.wins.most_common(4))
                text(ctx, s, 40, 355, 30, rgb=(0.85, 0.85, 0.9), align="left", weight="normal", maxw=760)
            bt = t - self.banner_t
            if self.k > 0 and bt < 1.1:
                a = min(1, bt * 6) * min(1, (1.1 - bt) * 4)
                ctx.rectangle(0, 860, W, 220); ctx.set_source_rgba(0, 0, 0, 0.6 * a); ctx.fill()
                text(ctx, f"ROUND {self.k + 1}", W / 2, 1010, 130, rgb=(1, 0.85, 0.3), alpha=a)
        else:
            a = min(1, (t - self.final_t) * 3)
            fade(ctx, 0.8 * a)
            self.final_screen(ctx, a)

    def final_screen(self, ctx, a):
        if self.wins:
            top = self.wins.most_common()
            text(ctx, "FINAL SCORE", W / 2, 700, 70, rgb=(0.85, 0.85, 0.9), alpha=a)
            text(ctx, f"{top[0][0]} WINS", W / 2, 880, 130, rgb=(1, 0.85, 0.3), alpha=a)
            for j, (n, v) in enumerate(top[:6]):
                text(ctx, f"{n}  —  {v} round{'s' if v != 1 else ''}", W / 2, 1020 + j * 75, 50, alpha=a, weight="normal")
            text(ctx, "Did your pick win? Comment below", W / 2, 1560, 48, rgb=(0.6, 0.9, 1), alpha=a)
        else:
            text(ctx, f"{self.k} LEVELS CLEARED", W / 2, 900, 100, rgb=(1, 0.85, 0.3), alpha=a)
            text(ctx, "Follow for harder levels", W / 2, 1040, 54, rgb=(0.6, 0.9, 1), alpha=a)


# ---------------------------------------------------------------- benchmarks
class F01(Multi):
    name = "01_ring_escape"; inner = set1.RingEscape; seeds = [1, 6, 7]; show_tally = False

class Pend(set1.DoublePendulums):
    round_idx = 0
    def setup(self):
        super().setup()
        if self.round_idx % 2 == 1:
            a0 = math.pi * 0.9
            d = np.arange(self.N) * 1e-7 * math.pi / 180 * 50
            self.s = np.stack([a0 + d, a0 - 0.4 + d, np.zeros(self.N), np.zeros(self.N)], 1)
            self.sub = "Again. 10x closer this time."
    def frame(self, ctx, i, t):
        super().frame(ctx, i, t)
        if t > 26.5 and self.end_t is None: self.end_t = t
class F02(Multi):
    name = "02_double_pendulums"; inner = Pend; show_tally = False; start_before = 40
    def final_screen(self, ctx, a):
        text(ctx, "Tiny difference.", W / 2, 880, 100, rgb=(1, 0.85, 0.3), alpha=a)
        text(ctx, "Completely different future.", W / 2, 1000, 64, alpha=a)

class F03(Multi):
    name = "03_sort_race"; inner = set1.SortRace; start_before = 50

class F04(Multi):
    name = "04_marble_race"; inner = set1.MarbleRace

class F05(Multi):
    name = "05_battle_royale"; inner = set1.BattleRoyale; start_before = 38

# ---------------------------------------------------------------- new formats
class F06(Multi):
    name = "06_pathfinding_race"; inner = set2.PathRace; start_before = 48

class F07(Multi):
    name = "07_birth_month_battle"; inner = set2.BirthMonth; start_before = 50

class F08(Multi):
    name = "08_gcc_battle"; inner = set2.GCCBattle; seeds = [2, 4, 7, 5]; start_before = 48

class F09(Multi):
    name = "09_kerala_districts_race"; inner = set2.KeralaRace; start_before = 42

class F10(set3.SlimeOman):
    name = "10_slime_mold_oman"; duration = 60
    def frame(self, ctx, i, t):
        super().frame(ctx, i, t)
        msgs = [(4, 13, "Each city releases food..."), (16, 28, "The mold explores everything"),
                (31, 43, "Then it keeps only the best paths"), (46, 60, "Does this match the real roads?")]
        for a, b, m in msgs:
            if a <= t < b:
                al = min(1, (t - a) * 3, (b - t) * 3)
                text(ctx, m, W / 2, 1880 - 40, 48, rgb=(1, 0.85, 0.3), alpha=al)

class F11(Multi):
    name = "11_ant_colony_race"; inner = set3.AntRace; start_before = 42

class LongSequel(set2.CommentSequel):
    course = 27000
class F12(LongSequel):
    name = "12_comment_decides_part1"; duration = 75

class F13(Multi):
    name = "13_guess_the_bounces"; inner = set2.BounceGuess; seeds = [1, 9, 7]; show_tally = False
    def final_screen(self, ctx, a):
        text(ctx, "Did you guess right?", W / 2, 900, 90, rgb=(1, 0.85, 0.3), alpha=a)
        text(ctx, "Comment your 3 guesses", W / 2, 1020, 54, rgb=(0.6, 0.9, 1), alpha=a)

class Evo(set3.Evolution):
    def frame(self, ctx, i, t):
        if t > 32 and not getattr(self, "moved", False):
            self.moved = True
            self.walls = [(0, 1150, 700, 30), (380, 900, 700, 30), (150, 700, 400, 30)]
            self.note(t, 60, 1.0, "boom")
        super().frame(ctx, i, t)
        if self.moved and t < 36:
            text(ctx, "We moved the walls!", W / 2, 1000, 80, rgb=(1, 0.4, 0.4))
class F14(Evo):
    name = "14_evolution_20s"; duration = 62; hook = "They start dumb. Watch them learn."
    def setup(self):
        self.moved = False; super().setup()

class F15(Multi):
    name = "15_wall_trick_vs_ai"; inner = set2.WallVsAI; start_before = 48
