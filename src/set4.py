"""Batch 2: viewer-voted sequels and new styles."""
from base import *
import colorsys
from set1 import MarbleRace, BattleRoyale
from set2 import make_maze, search, draw_maze, WallVsAI
from final import Multi
from collections import Counter

# ---------------------------------------------------------------- Part 2: reverse-gravity marble race (viewers voted)
class ReverseGravity(MarbleRace):
    name = "p2_reverse_gravity_race"
    hook = "PART 2: you voted REVERSE GRAVITY"
    sub = "Purple pegs flip gravity. Same colors."
    course = 5600
    duration = 75

    def setup(self):
        super().setup()
        rng = random.Random(4)
        self.flip = np.array([rng.random() < 0.13 for _ in range(len(self.pegs))])
        self.flip[self.pegs[:, 1] < 700] = False
        for m in self.m: m["g"] = 1.0; m["gt"] = -1
        self.flashes = []

    def step(self, t, dt):
        mr, pr = self.mr, 9
        for m in self.m:
            if m["fin"] is not None: continue
            if m["g"] < 0 and t > m["gt"]: m["g"] = 1.0
            m["v"][1] += 1000 * dt * m["g"]; m["v"] *= 0.9995
            m["p"] += m["v"] * dt
            x, y = m["p"]
            if x < 40 + mr: m["p"][0] = 40 + mr; m["v"][0] = abs(m["v"][0]) * 0.7
            if x > W - 40 - mr: m["p"][0] = W - 40 - mr; m["v"][0] = -abs(m["v"][0]) * 0.7
            if y < 300: m["p"][1] = 300; m["v"][1] = abs(m["v"][1]) * 0.5
            near = np.where(np.abs(self.pegs[:, 1] - y) < 40)[0]
            for idx in near:
                px, py = self.pegs[idx]
                dx, dy = x - px, y - py; d = math.hypot(dx, dy)
                if 0 < d < mr + pr:
                    nx, ny = dx / d, dy / d; vn = m["v"][0] * nx + m["v"][1] * ny
                    if vn < 0:
                        m["v"][0] -= 1.55 * vn * nx; m["v"][1] -= 1.55 * vn * ny; m["v"][0] += random.uniform(-25, 25)
                        if self.flip[idx] and m["g"] > 0:
                            m["g"] = -1.0; m["gt"] = t + 0.9; m["v"][1] = -abs(m["v"][1]) - 300
                            self.flashes.append((t, px, py)); self.note(t, 300, 0.6, "boing")
                        elif t - self.lasthit > 0.07 and m is self.leader:
                            self.note(t, scale_note(int(py / 120) % 10, 0), 0.35); self.lasthit = t
                    m["p"][0] = px + nx * (mr + pr); m["p"][1] = py + ny * (mr + pr)
            if m["p"][1] > self.course:
                m["fin"] = t; self.order.append(m["c"])
                self.note(t, scale_note(max(0, 12 - len(self.order)), 0), 0.6, "bell")
                if len(self.order) == 3: self.end_t = t
        live = [m for m in self.m if m["fin"] is None]
        for a in range(len(live)):
            for b in range(a + 1, len(live)):
                A, B = live[a], live[b]; d = B["p"] - A["p"]; dist = np.hypot(*d)
                if 0 < dist < 2 * self.mr:
                    n = d / dist; rel = np.dot(A["v"] - B["v"], n)
                    if rel > 0: A["v"] -= rel * n; B["v"] += rel * n
                    ov = 2 * self.mr - dist; A["p"] -= n * ov / 2; B["p"] += n * ov / 2

    def frame(self, ctx, i, t):
        super().frame(ctx, i, t)
        ctx.save(); ctx.translate(0, -self.cam)
        for (px, py), f in zip(self.pegs, self.flip):
            if f and -50 < py - self.cam < H + 50:
                circle(ctx, px, py, 22, (0.7, 0.3, 1), 0.25 + 0.15 * math.sin(t * 6)); circle(ctx, px, py, 11, (0.75, 0.35, 1))
        for m in self.m:
            if m["fin"] is None and m["g"] < 0:
                circle(ctx, m["p"][0], m["p"][1], self.mr + 10, (0.75, 0.35, 1), fill=False, lw=5)
        for (ft, fx, fy) in self.flashes[-6:]:
            if t - ft < 0.6:
                text(ctx, "FLIP!", fx, fy - 40, 46, rgb=(0.85, 0.55, 1), alpha=1 - (t - ft) / 0.6)
        ctx.restore()
        if self.end_t is not None and t > self.end_t + 0.5:
            text(ctx, "Part 3? Comment the next twist", W / 2, 1850, 50, rgb=(1, 1, 1))


# ---------------------------------------------------------------- Kerala districts battle royale (new style for the Kerala audience)
DISTRICTS = ["TVM", "KLM", "PTA", "ALP", "KTM", "IDK", "EKM", "TSR", "PKD", "MLP", "KKD", "WYD", "KNR", "KSD"]
class KeralaBattle(BattleRoyale):
    name = "zz_kerala_battle_inner"
    hook = "Kerala districts battle royale"
    sub = "Your district vs everyone. Comment yours"
    teams = [(n, colorsys.hsv_to_rgb(k / 14, 0.7, 1)) for k, n in enumerate(DISTRICTS)]
    ball_r = 26

class F_KeralaBattle(Multi):
    name = "kerala_districts_battle"; inner = KeralaBattle; start_before = 46


# ---------------------------------------------------------------- Part 2: wall trick vs AI vs AMMA
class AmmaMode(Reel):
    name = "p2_wall_vs_ai_vs_amma"
    hook = "PART 2: Wall trick vs AI vs AMMA"
    sub = "You asked for a rematch. We added amma."
    duration = 70

    def setup(self):
        self.round = 0; self.wins = Counter(); self.new_maze(1.0)

    def new_maze(self, t0):
        self.t0 = t0
        self.g = make_maze(11, 9, loops=0.0)
        gh, gw = self.g.shape; self.cs = 19; self.goal = (gw - 2, gh - 2)
        self.ai = search(self.g, (1, 1), self.goal, "A*"); self.ai_vis, self.ai_path, self.ai_done = [], None, None
        self.w_pos, self.w_dir, self.w_trail, self.w_done = (1, 1), 0, [(1, 1)], None
        self.amma_done = None; self.round_end = None

    def wall_step(self):
        dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        x, y = self.w_pos
        for turn in (1, 0, 3, 2):
            d = (self.w_dir + turn) % 4; nx, ny = x + dirs[d][0], y + dirs[d][1]
            if self.g[ny, nx] == 0:
                self.w_dir = d; self.w_pos = (nx, ny); self.w_trail.append(self.w_pos); return

    def frame(self, ctx, i, t):
        lt = t - self.t0
        if lt > 0.3 and self.round_end is None:
            if self.amma_done is None and lt > 1.0:
                self.amma_done = t
                for f in (523.25, 659.25, 783.99, 1046.5): self.note(t, f, 0.45, "bell")
            for _ in range(1):
                if self.w_done is None:
                    self.wall_step()
                    if self.w_pos == self.goal: self.w_done = t; self.note(t, 784, 0.5, "bell")
                if self.ai_done is None:
                    k, v = next(self.ai)
                    if k == "visit": self.ai_vis.append(v)
                    else: self.ai_path = v; self.ai_done = t; self.note(t, 1046.5, 0.5, "bell")
            if i % 3 == 0 and self.w_done is None: self.note(t, scale_note(len(self.w_trail) % 10, 0), 0.15, "tick")
            if self.w_done and self.ai_done:
                self.round_end = t; self.wins["AMMA"] += 1
        if self.round_end is not None and t > self.round_end + 1.8 and self.end_t is None:
            if t < 50: self.round += 1; self.new_maze(t)
            else: self.end_t = t
        gh, gw = self.g.shape; cs = self.cs
        lanes = [("Hand on wall", (1, 0.75, 0.25)), ("A* search", (0.35, 0.7, 1)), ("AMMA", (1, 0.4, 0.6))]
        for k, (label, col) in enumerate(lanes):
            ox = (W - gw * cs) / 2; oy = 420 + k * 470
            draw_maze(ctx, self.g, ox, oy, cs)
            ctx.rectangle(ox + (gw - 2) * cs, oy + (gh - 2) * cs, cs, cs); ctx.set_source_rgb(1, 0.85, 0.2); ctx.fill()
            if k == 0:
                ctx.set_line_width(5); ctx.set_source_rgba(*col, 0.9)
                for j, (x, y) in enumerate(self.w_trail): (ctx.move_to if j == 0 else ctx.line_to)(ox + (x + .5) * cs, oy + (y + .5) * cs)
                ctx.stroke(); x, y = self.w_pos; circle(ctx, ox + (x + .5) * cs, oy + (y + .5) * cs, 8, (1, 1, 1))
                steps, done = len(self.w_trail), self.w_done
            elif k == 1:
                n = len(self.ai_vis)
                for j, (x, y) in enumerate(self.ai_vis):
                    ctx.rectangle(ox + x * cs + 1, oy + y * cs + 1, cs - 2, cs - 2); ctx.set_source_rgba(*col, 0.25 + 0.5 * j / max(1, n)); ctx.fill()
                if self.ai_path:
                    ctx.set_line_width(5); ctx.set_source_rgb(1, 1, 1)
                    for j, (x, y) in enumerate(self.ai_path): (ctx.move_to if j == 0 else ctx.line_to)(ox + (x + .5) * cs, oy + (y + .5) * cs)
                    ctx.stroke()
                steps, done = n, self.ai_done
            else:   # amma: doesn't solve it, just appears at the exit, arms crossed
                done = self.amma_done; steps = 0
                if done is None:
                    circle(ctx, ox + 1.5 * cs, oy + 1.5 * cs, 9, col)
                    text(ctx, "\"wait, I'm coming\"", W / 2, oy + gh * cs / 2 + 15, 40, rgb=col)
                else:
                    a = min(1, (t - done) * 5)
                    circle(ctx, ox + (gw - 1.5) * cs, oy + (gh - 1.5) * cs, 16, col, a)
                    text(ctx, "\"It was right here.\"", W / 2, oy + gh * cs / 2 + 15, 46, rgb=col, alpha=a)
            text(ctx, f"{label}" + (f"  ·  {steps} steps" if k < 2 else "  ·  2 seconds"), W / 2, oy - 16, 34, rgb=col)
            if done:
                order = sorted([d for d in (self.w_done, self.ai_done, self.amma_done) if d])
                r = order.index(done) + 1
                text(ctx, ["", "1st", "2nd", "3rd"][r], ox + gw * cs - 10, oy + 70, 70, rgb=(1, 0.85, 0.3) if r == 1 else (0.9, 0.9, 0.95), align="right")
        text(ctx, f"ROUND {self.round + 1}   AMMA {self.wins['AMMA']}  ·  AI 0  ·  WALL 0", W / 2, 1880, 36, rgb=(1, 1, 1))
        if self.end_t is not None:
            fade(ctx, 0.6, (0, 0, 0))
            text(ctx, "AMMA WINS. AGAIN.", W / 2, 950, 100, rgb=(1, 0.4, 0.6))
            text(ctx, "Tag someone whose amma does this", W / 2, 1060, 46)


# ---------------------------------------------------------------- new style: elimination marble race
class ElimRace(MarbleRace):
    course = 4200
    show_winner = False
    def setup(self):
        super().setup()
    def step(self, t, dt):
        super().step(t, dt)
        if self.end_t is not None and len(self.order) < len(self.m): self.end_t = None
        if len(self.order) == len(self.m) and self.end_t is None: self.end_t = t
    def winner(self):
        return None

class Elimination(Multi):
    name = "elimination_marble_race"
    inner = ElimRace
    max_rounds = 6; start_before = 999; show_tally = False

    def setup(self):
        self.alive = list(zip(NAMES, PALETTE))
        self.out = []
        super().setup()

    def make(self, k):
        cls = type("ElimRound", (ElimRace,), {"teams": list(self.alive), "hook": "ELIMINATION RACE",
                                              "sub": f"Last {2 if len(self.alive) > 3 else 1} out. Pick a color!", "labels": True})
        cls.name = "elim"
        inst = cls.__new__(cls); inst.seed = 300 + k * 11; inst.round_idx = k; inst.__init__()
        inst.note = lambda tt, *a, _o=self: _o.note(tt + _o.r0, *a)
        inst.setup(); return inst

    def frame(self, ctx, i, t):
        lt = t - self.r0; c = self.cur
        c.frame(ctx, i - self.i0, lt)
        if self.final_t is None and c.end_t is not None and lt > c.end_t + 2.0:
            names = [c.teams[o][0] for o in c.order]
            cut = 2 if len(self.alive) > 3 else 1
            gone = names[-cut:]; self.out.append((t, gone))
            self.alive = [tm for tm in self.alive if tm[0] not in gone]
            self.note(t, 55, 0.9, "boom")
            self.k += 1
            if len(self.alive) <= 1:
                self.final_t = t; self.end_t = t + 0.6
                for f in (392, 523.25, 659.25, 783.99, 1046.5): self.note(t + 0.05, f, 0.45, "bell")
            else:
                self.new_round(t)
        if self.out and t - self.out[-1][0] < 1.4 and self.final_t is None:
            a = min(1, (1.4 - (t - self.out[-1][0])) * 3)
            ctx.rectangle(0, 860, W, 220); ctx.set_source_rgba(0, 0, 0, 0.7 * a); ctx.fill()
            text(ctx, "OUT: " + " & ".join(self.out[-1][1]), W / 2, 1000, 96, rgb=(1, 0.35, 0.3), alpha=a)

    def final_screen(self, ctx, a):
        win = self.alive[0] if self.alive else ("?", (1, 1, 1))
        text(ctx, "LAST ONE STANDING", W / 2, 800, 70, rgb=(0.85, 0.85, 0.9), alpha=a)
        text(ctx, f"{win[0]} WINS", W / 2, 960, 140, rgb=win[1], alpha=a)
        text(ctx, "Did your color survive? Comment below", W / 2, 1100, 46, alpha=a)


# ---------------------------------------------------------------- Part 2: the Mirror Rule (viewers voted RUN)
from horror import MirrorRule
class MirrorRun(MirrorRule):
    name = "p2_mirror_rule_run"
    title = "THE MIRROR RULE: PART 2"
    lines = ["^You chose *RUN.*",
             "^I ran down the hostel corridor in the dark.",
             "^Every door I passed... *clicked* shut behind me.",
             "The exit was right there. Green sign. Glowing.",
             "^I pushed the door open...",
             "^...and I was standing in the *bathroom*.",
             "^In front of the *mirror*.",
             "^My phone said 3:04.",
             "%My reflection smiled. I didn't.",
             "%\"You looked,\" it whispered.",
             "!\"Now it's *MY* turn to leave.\""]
    outro = "Part 3? Comment what happens next"
