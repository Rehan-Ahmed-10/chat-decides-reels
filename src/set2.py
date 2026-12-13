from base import *
from set1 import RingEscape, MarbleRace, BattleRoyale
import heapq, colorsys

# ---------------------------------------------------------------- maze helpers
def make_maze(cw, ch, loops=0.08):
    """Return wall grid (2ch+1 x 2cw+1), 1 = wall."""
    gw, gh = 2 * cw + 1, 2 * ch + 1
    g = np.ones((gh, gw), np.uint8)
    seen = np.zeros((ch, cw), bool)
    stack = [(0, 0)]; seen[0, 0] = True; g[1, 1] = 0
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= x + dx < cw and 0 <= y + dy < ch and not seen[y + dy, x + dx]]
        if not nb:
            stack.pop(); continue
        nx, ny = random.choice(nb)
        seen[ny, nx] = True
        g[2 * ny + 1, 2 * nx + 1] = 0; g[y + ny + 1, x + nx + 1] = 0
        stack.append((nx, ny))
    # knock out some walls to create loops
    for _ in range(int(cw * ch * loops)):
        y = random.randrange(1, gh - 1); x = random.randrange(1, gw - 1)
        if g[y, x] == 1 and ((y % 2 == 1 and x % 2 == 0) or (y % 2 == 0 and x % 2 == 1)):
            g[y, x] = 0
    return g

def nbrs(g, p):
    x, y = p
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        q = (x + dx, y + dy)
        if g[q[1], q[0]] == 0: yield q

def search(g, start, goal, kind):
    """Generator: yields ('visit', node) ... finally ('path', [nodes])."""
    h = lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1])
    prev = {start: None}
    if kind == "DFS":
        frontier = [start]; pop = lambda: frontier.pop(); push = lambda p, c: frontier.append(p)
    elif kind == "BFS":
        from collections import deque
        frontier = deque([start]); pop = lambda: frontier.popleft(); push = lambda p, c: frontier.append(p)
    else:
        frontier = [(0, 0, start)]; cnt = [0]; cost = {start: 0}
        pop = lambda: heapq.heappop(frontier)[2]
        def push(p, c):
            cnt[0] += 1
            pr = h(p) if kind == "Greedy" else c + h(p)
            heapq.heappush(frontier, (pr, cnt[0], p))
    done = set()
    while frontier:
        p = pop()
        if p in done: continue
        done.add(p)
        yield ("visit", p)
        if p == goal: break
        c0 = cost[p] if kind in ("A*", "Greedy") else 0
        for q in nbrs(g, p):
            if kind in ("A*", "Greedy"):
                if q not in cost or c0 + 1 < cost[q]:
                    cost[q] = c0 + 1; prev[q] = p; push(q, c0 + 1)
            elif q not in prev:
                prev[q] = p; push(q, 0)
    path = []; p = goal
    while p is not None and p in prev:
        path.append(p); p = prev[p]
    yield ("path", path[::-1])

def draw_maze(ctx, g, ox, oy, cs, wall=(0.16, 0.17, 0.22)):
    gh, gw = g.shape
    ctx.set_source_rgb(*wall)
    for y in range(gh):
        row = g[y]
        x = 0
        while x < gw:
            if row[x]:
                x0 = x
                while x < gw and row[x]: x += 1
                ctx.rectangle(ox + x0 * cs, oy + y * cs, (x - x0) * cs, cs)
            else:
                x += 1
    ctx.fill()


# ---------------------------------------------------------------- 6. Pathfinding race
class PathRace(Reel):
    def winner(self):
        for p in self.p:
            if p["rank"] and p["rank"][0] == 1: return p["name"]
    name = "06_pathfinding_race"
    duration = 40
    hook = "4 algorithms. Same maze."
    sub = "Which one finds the exit first?"

    def setup(self):
        self.g = make_maze(12, 15, loops=0.12)
        gh, gw = self.g.shape
        self.cs = 18
        self.start, self.goal = (1, 1), (gw - 2, gh - 2)
        cols = [(1, 0.4, 0.4), (1, 0.75, 0.25), (0.4, 0.9, 0.5), (0.35, 0.7, 1)]
        self.p = [dict(name=k, gen=search(self.g, self.start, self.goal, k), vis=[], path=None, rank=None,
                       col=cols[i]) for i, k in enumerate(["DFS", "BFS", "Greedy", "A*"])]
        self.rank = 0

    def frame(self, ctx, i, t):
        if t > 1.2:
            for p in self.p:
                if p["path"] is not None: continue
                for _ in range(1 if i % 3 else 2):
                    kind, val = next(p["gen"])
                    if kind == "visit":
                        p["vis"].append(val)
                    else:
                        p["path"] = val; self.rank += 1; p["rank"] = (self.rank, t)
                        for f in (523.25, 659.25, 783.99): self.note(t, f * (1.5 if self.rank == 1 else 1), 0.5, "bell")
                        if self.rank == 4: self.end_t = t
                        break
                if p["path"] is None:
                    x, y = p["vis"][-1]
                    self.note(t, 200 + (x + y) * 9, 0.1, "tick")
        gh, gw = self.g.shape; cs = self.cs
        for k, p in enumerate(self.p):
            ox = 50 + (k % 2) * 510; oy = 480 + (k // 2) * 700
            draw_maze(ctx, self.g, ox, oy, cs)
            n = len(p["vis"])
            for j, (x, y) in enumerate(p["vis"]):
                a = 0.25 + 0.55 * j / max(1, n)
                ctx.rectangle(ox + x * cs + 1, oy + y * cs + 1, cs - 2, cs - 2)
                ctx.set_source_rgba(*p["col"], a); ctx.fill()
            if p["path"]:
                ctx.set_line_width(7); ctx.set_source_rgb(1, 1, 1)
                for j, (x, y) in enumerate(p["path"]):
                    fn = ctx.move_to if j == 0 else ctx.line_to
                    fn(ox + (x + 0.5) * cs, oy + (y + 0.5) * cs)
                ctx.stroke()
            elif p["vis"]:
                x, y = p["vis"][-1]; circle(ctx, ox + (x + .5) * cs, oy + (y + .5) * cs, 9, (1, 1, 1))
            circle(ctx, ox + 1.5 * cs, oy + 1.5 * cs, 7, (1, 1, 1))
            ctx.rectangle(ox + (gw - 2) * cs, oy + (gh - 2) * cs, cs, cs); ctx.set_source_rgb(1, 0.85, 0.2); ctx.fill()
            text(ctx, p["name"], ox + gw * cs / 2, oy - 22, 42, rgb=p["col"])
            text(ctx, f"{n} cells searched", ox + gw * cs / 2, oy + gh * cs + 40, 28, rgb=(0.75, 0.75, 0.8), weight="normal")
            if p["rank"]:
                r, tr = p["rank"]
                text(ctx, f"#{r}", ox + gw * cs / 2, oy + gh * cs / 2 + 50, 150,
                     rgb=(1, 0.85, 0.3) if r == 1 else (1, 1, 1), alpha=min(1, (t - tr) * 4))


# ---------------------------------------------------------------- 15. Wall trick vs AI
class WallVsAI(Reel):
    def winner(self):
        if not (self.w_done and self.ai_done): return None
        return "WALL TRICK" if self.w_done <= self.ai_done else "A*"
    name = "15_wall_trick_vs_ai"
    duration = 45
    hook = "The hand-on-wall trick vs AI"
    sub = "Kids' maze trick against A* search"

    def setup(self):
        self.g = make_maze(14, 15, loops=0.0)   # perfect maze: wall-following always works
        gh, gw = self.g.shape
        self.cs = 17
        self.goal = (gw - 2, gh - 2)
        self.ai = search(self.g, (1, 1), self.goal, "A*")
        self.ai_vis, self.ai_path, self.ai_done = [], None, None
        self.w_pos, self.w_dir, self.w_trail, self.w_done = (1, 1), 0, [(1, 1)], None

    def wall_step(self):
        dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # right-hand rule
        x, y = self.w_pos
        for turn in (1, 0, 3, 2):
            d = (self.w_dir + turn) % 4
            nx, ny = x + dirs[d][0], y + dirs[d][1]
            if self.g[ny, nx] == 0:
                self.w_dir = d; self.w_pos = (nx, ny); self.w_trail.append(self.w_pos); return

    def frame(self, ctx, i, t):
        if t > 1.2:
            for _ in range(1 if i % 2 else 2):
                if self.w_done is None:
                    self.wall_step()
                    if self.w_pos == self.goal:
                        self.w_done = t; self.note(t, 784, 0.6, "bell")
                if self.ai_done is None:
                    kind, v = next(self.ai)
                    if kind == "visit": self.ai_vis.append(v)
                    else: self.ai_path = v; self.ai_done = t; self.note(t, 1046.5, 0.6, "bell")
            if self.w_done is None and i % 2 == 0: self.note(t, scale_note(len(self.w_trail) % 10, 0), 0.18, "tick")
            if self.ai_done is None and i % 2 == 1: self.note(t, scale_note(len(self.ai_vis) % 10, 1), 0.18, "tick")
            if self.w_done and self.ai_done and self.end_t is None: self.end_t = t
        gh, gw = self.g.shape; cs = self.cs
        for k in range(2):
            ox = (W - gw * cs) / 2; oy = 460 + k * 640
            draw_maze(ctx, self.g, ox, oy, cs)
            if k == 0:
                ctx.set_line_width(6); ctx.set_source_rgba(1, 0.75, 0.25, 0.9)
                for j, (x, y) in enumerate(self.w_trail):
                    (ctx.move_to if j == 0 else ctx.line_to)(ox + (x + .5) * cs, oy + (y + .5) * cs)
                ctx.stroke()
                x, y = self.w_pos; circle(ctx, ox + (x + .5) * cs, oy + (y + .5) * cs, 9, (1, 1, 1))
                label, steps, done, col = "Hand on wall", len(self.w_trail), self.w_done, (1, 0.75, 0.25)
            else:
                n = len(self.ai_vis)
                for j, (x, y) in enumerate(self.ai_vis):
                    ctx.rectangle(ox + x * cs + 1, oy + y * cs + 1, cs - 2, cs - 2)
                    ctx.set_source_rgba(0.35, 0.7, 1, 0.25 + 0.5 * j / max(1, n)); ctx.fill()
                if self.ai_path:
                    ctx.set_line_width(6); ctx.set_source_rgb(1, 1, 1)
                    for j, (x, y) in enumerate(self.ai_path):
                        (ctx.move_to if j == 0 else ctx.line_to)(ox + (x + .5) * cs, oy + (y + .5) * cs)
                    ctx.stroke()
                label, steps, done, col = "A* search", n, self.ai_done, (0.35, 0.7, 1)
            ctx.rectangle(ox + (gw - 2) * cs, oy + (gh - 2) * cs, cs, cs); ctx.set_source_rgb(1, 0.85, 0.2); ctx.fill()
            text(ctx, f"{label}  ·  {steps} steps", W / 2, oy - 20, 38, rgb=col)
            if done:
                first = (self.w_done or 1e9) <= (self.ai_done or 1e9)
                won = (k == 0) == first
                text(ctx, "WINNER" if won else "2nd", W / 2, oy + gh * cs / 2 + 40, 110,
                     rgb=(1, 0.85, 0.3) if won else (0.85, 0.85, 0.9), alpha=min(1, (t - done) * 4))


# ---------------------------------------------------------------- variants of the battle/race formats
def months():
    nm = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    return [(n, colorsys.hsv_to_rgb(k / 12, 0.75, 1)) for k, n in enumerate(nm)]

class BirthMonth(BattleRoyale):
    name = "07_birth_month_battle"
    hook = "Your birth month is your ball"
    sub = "Comment how far yours got"
    teams = months()
    ball_r = 28

class GCCBattle(BattleRoyale):
    name = "08_gcc_battle"
    hook = "GCC battle royale"
    sub = "Who takes it? Comment your country"
    teams = [("OMAN", (0.86, 0.12, 0.16)), ("UAE", (0.0, 0.62, 0.3)), ("SAUDI", (0.92, 0.92, 0.92)),
             ("QATAR", (0.55, 0.1, 0.25)), ("KUWAIT", (0.2, 0.55, 0.95)), ("BAHRAIN", (1.0, 0.6, 0.2))]
    ball_r = 40
    seed = 2

    def frame(self, ctx, i, t):
        super().frame(ctx, i, t)
        for b in self.b:
            if b["dead"] is None:
                lum = sum(self.teams[b["c"]][1]) / 3
                text(ctx, self.teams[b["c"]][0][:3], b["p"][0], b["p"][1] + 9, 26,
                     rgb=(0, 0, 0) if lum > 0.5 else (1, 1, 1), shadow=False)

class KeralaRace(MarbleRace):
    name = "09_kerala_districts_race"
    hook = "Kerala districts marble race"
    sub = "Comment your district"
    labels = True
    teams = [(n, colorsys.hsv_to_rgb(k / 14, 0.7, 1)) for k, n in enumerate(
        ["TVM", "KLM", "PTA", "ALP", "KTM", "IDK", "EKM", "TSR", "PKD", "MLP", "KKD", "WYD", "KNR", "KSD"])]

class CommentSequel(MarbleRace):
    name = "12_comment_decides_part1"
    hook = "Part 1: you decide the ending"
    sub = "Pick a color now"
    duration = 30

    def setup(self):
        super().setup(); self.frozen = None

    def frame(self, ctx, i, t):
        live = [m for m in self.m if m["fin"] is None]
        lead = max(m["p"][1] for m in live)
        if self.frozen is None and lead > self.course * 0.82:
            self.frozen = t; self.end_t = t + 1.2
            self.note(t, 60, 1.0, "boom"); self.note(t, 392, 0.5, "bell")
        if self.frozen is None:
            super().frame(ctx, i, t)
        else:
            for m in self.m: m["v"][:] = 0
            saved = self.step; self.step = lambda *a: None
            super().frame(ctx, i, t); self.step = saved
            fade(ctx, min(0.75, (t - self.frozen) * 2))
            a = min(1, (t - self.frozen) * 3)
            text(ctx, "PAUSED", W / 2, 820, 140, rgb=(1, 0.85, 0.3), alpha=a)
            text(ctx, "Top comment decides Part 2:", W / 2, 960, 50, alpha=a)
            text(ctx, "A) Remove half the pegs", W / 2, 1060, 46, rgb=(0.8, 0.9, 1), alpha=a, weight="normal")
            text(ctx, "B) Reverse gravity", W / 2, 1130, 46, rgb=(0.8, 0.9, 1), alpha=a, weight="normal")
            text(ctx, "C) Something else?", W / 2, 1200, 46, rgb=(0.8, 0.9, 1), alpha=a, weight="normal")

class BounceGuess(RingEscape):
    name = "13_guess_the_bounces"
    hook = "Guess the bounces before it escapes"
    sub = "Closest comment wins"
    seed = 1

    def frame(self, ctx, i, t):
        super().frame(ctx, i, t)
        ctx.rectangle(0, 1600, W, 220); ctx.set_source_rgb(*BG); ctx.fill()
        text(ctx, f"{self.bounces} bounces", W / 2, 1700, 80, rgb=(0.4, 0.9, 1))
        if self.escaped_at is not None:
            text(ctx, "ESCAPED!", W / 2, 1800, 60, rgb=(0.4, 1, 0.5))
