from base import *

# ---------------------------------------------------------------- 1. Ring escape
class RingEscape(Reel):
    def winner(self): return None
    duration = 45
    name = "01_ring_escape"
    hook = "Can it escape all 15 rings?"
    seed = 1
    sub = "Each ring has one gap"

    def setup(self):
        self.c = (540.0, 1080.0)
        self.rings = [dict(R=150 + i * 24, w=(1.2 + 0.06 * i) * (-1) ** i * 1.45, off=random.random() * 6.28,
                           alive=True) for i in range(15)]
        self.gap = 0.95
        self.p = [540.0, 1000.0]; self.v = [380.0 * 1.45, -200.0 * 1.45]
        self.br = 13; self.bounces = 0; self.parts = []; self.hist = []; self.escaped_at = None

    def gap_angle(self, ring, t):
        return ring["off"] + ring["w"] * t

    def step(self, t, dt):
        cx, cy = self.c
        self.v[1] += 1300 * 1.45 ** 2 * dt
        self.p[0] += self.v[0] * dt; self.p[1] += self.v[1] * dt
        alive = [r for r in self.rings if r["alive"]]
        if not alive:
            # bounce on screen edges after escape
            if self.p[1] > H - self.br: self.p[1] = H - self.br; self.v[1] *= -0.8
            if self.p[0] < self.br or self.p[0] > W - self.br: self.v[0] *= -1
            return
        ring = alive[0]
        dx, dy = self.p[0] - cx, self.p[1] - cy
        d = math.hypot(dx, dy)
        R = ring["R"]
        if d + self.br >= R:
            phi = math.atan2(dy, dx)
            rel = (phi - self.gap_angle(ring, t)) % (2 * math.pi)
            if rel < self.gap and rel > 0.0:
                if d - self.br > R:
                    ring["alive"] = False
                    self.pop(ring, t)
            else:
                nx, ny = dx / d, dy / d
                vn = self.v[0] * nx + self.v[1] * ny
                if vn > 0:
                    self.v[0] -= 2 * vn * nx; self.v[1] -= 2 * vn * ny
                    sp = math.hypot(*self.v); tgt = min(1500 * 1.45, max(950 * 1.45, sp * 1.01))
                    self.v[0] *= tgt / sp; self.v[1] *= tgt / sp
                    # small tangential nudge so it explores
                    self.v[0] += -ny * random.uniform(-87, 87); self.v[1] += nx * random.uniform(-87, 87)
                    self.bounces += 1
                    self.note(t, scale_note(self.bounces % 12, 0), 0.5)
                self.p[0] = cx + nx * (R - self.br - 0.5); self.p[1] = cy + ny * (R - self.br - 0.5)

    def pop(self, ring, t):
        cx, cy = self.c
        k = self.rings.index(ring)
        col = hsv(k / 15)
        for j in range(60):
            a = random.random() * 6.283
            self.parts.append([cx + ring["R"] * math.cos(a), cy + ring["R"] * math.sin(a),
                               math.cos(a) * random.uniform(100, 500), math.sin(a) * random.uniform(100, 500), 1.0, col])
        self.note(t, 70, 0.9, "boom"); self.note(t, scale_note(5 + k % 10, 0), 0.6, "bell")
        if all(not r["alive"] for r in self.rings):
            self.escaped_at = t; self.end_t = t
            for f in (523.25, 659.25, 783.99, 1046.5):
                self.note(t + 0.05, f, 0.5, "bell")

    def frame(self, ctx, i, t):
        for s in range(8):
            self.step(t + s / (8 * FPS), 1 / (8 * FPS))
        cx, cy = self.c
        for k, r in enumerate(self.rings):
            if not r["alive"]: continue
            g = self.gap_angle(r, t)
            ctx.new_path(); ctx.arc(cx, cy, r["R"], g + self.gap, g + 2 * math.pi)
            ctx.set_source_rgb(*hsv(k / 15)); ctx.set_line_width(7); ctx.stroke()
        for p in self.parts:
            p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[3] += 600 / FPS; p[4] -= 1.2 / FPS
            if p[4] > 0: circle(ctx, p[0], p[1], 4, p[5], p[4])
        self.parts = [p for p in self.parts if p[4] > 0]
        self.hist.append(tuple(self.p)); self.hist = self.hist[-14:]
        for j, (x, y) in enumerate(self.hist):
            circle(ctx, x, y, self.br * (j + 1) / len(self.hist), (1, 1, 1), 0.08 + 0.3 * j / len(self.hist))
        circle(ctx, self.p[0], self.p[1], self.br, (1, 1, 1))
        left = sum(r["alive"] for r in self.rings)
        if self.escaped_at is None:
            text(ctx, f"{left} rings left", W / 2, 1700, 64, rgb=(1, 0.85, 0.3))
        else:
            text(ctx, "ESCAPED!", W / 2, 1700, 110, rgb=(0.4, 1, 0.5), alpha=min(1, (t - self.escaped_at) * 3))


# ---------------------------------------------------------------- 2. Double pendulums
class DoublePendulums(Reel):
    name = "02_double_pendulums"
    duration = 22
    hook = "100 pendulums. Almost identical."
    sub = "Each starts 0.000001° apart"
    trails = True

    def setup(self):
        N = 100; self.N = N
        a0 = math.pi * 0.72
        d = np.arange(N) * 1e-6 * math.pi / 180 * 50  # visible within the clip
        self.s = np.stack([a0 + d, a0 + 0.3 + d, np.zeros(N), np.zeros(N)], 1).astype(np.float64)
        self.L = 230; self.o = (540, 930)
        self.prev_sign = np.sign(np.sin(self.s[:, 0])); self.cols = [hsv(k / N * 0.85) for k in range(N)]

    @staticmethod
    def deriv(s):
        g = 9.81; t1, t2, w1, w2 = s.T
        d = t1 - t2
        den = 3 - np.cos(2 * d)
        a1 = (-g * 3 * np.sin(t1) - g * np.sin(t1 - 2 * t2) - 2 * np.sin(d) * (w2 ** 2 + w1 ** 2 * np.cos(d))) / den
        a2 = (2 * np.sin(d) * (w1 ** 2 * 2 + g * 2 * np.cos(t1) + w2 ** 2 * np.cos(d))) / den
        return np.stack([w1, w2, a1, a2], 1)

    def frame(self, ctx, i, t):
        h = 1 / FPS / 10 * 1.6
        for _ in range(10):
            s = self.s
            k1 = self.deriv(s); k2 = self.deriv(s + h / 2 * k1); k3 = self.deriv(s + h / 2 * k2); k4 = self.deriv(s + h * k3)
            self.s = s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t1, t2 = self.s[:, 0], self.s[:, 1]
        ox, oy = self.o
        x1 = ox + self.L * np.sin(t1); y1 = oy + self.L * np.cos(t1)
        x2 = x1 + self.L * np.sin(t2); y2 = y1 + self.L * np.cos(t2)
        tc = self.tctx
        tc.set_source_rgba(*BG, 0.06); tc.paint()
        for k in range(self.N):
            circle(tc, x2[k], y2[k], 3, self.cols[k], 0.8)
        ctx.set_source_surface(self.trail); ctx.paint()
        ctx.set_line_width(2)
        for k in range(self.N):
            ctx.move_to(ox, oy); ctx.line_to(x1[k], y1[k]); ctx.line_to(x2[k], y2[k])
            ctx.set_source_rgba(*self.cols[k], 0.25); ctx.stroke()
        for k in range(self.N):
            circle(ctx, x2[k], y2[k], 9, self.cols[k])
        circle(ctx, ox, oy, 10, (1, 1, 1))
        sign = np.sign(np.sin(t2))
        for k in range(0, self.N, 11):
            if sign[k] != self.prev_sign[k]:
                self.note(t, scale_note(k // 11 + 3, 0), 0.25)
        self.prev_sign = sign
        spread = float(np.ptp(t2))
        if spread < 0.05:
            text(ctx, "Perfectly in sync...", W / 2, 1720, 58, rgb=(0.85, 0.85, 0.9))
        else:
            text(ctx, "CHAOS", W / 2, 1720, 96, rgb=(1, 0.4, 0.4), alpha=min(1, (spread - 0.05) * 4))


# ---------------------------------------------------------------- 3. Sorting race
def bubble(a):
    n = len(a)
    for i in range(n):
        for j in range(n - 1 - i):
            yield j
            if a[j] > a[j + 1]: a[j], a[j + 1] = a[j + 1], a[j]

def insertion(a):
    for i in range(1, len(a)):
        j = i
        while j > 0:
            yield j
            if a[j - 1] > a[j]: a[j - 1], a[j] = a[j], a[j - 1]; j -= 1
            else: break

def merge_sort(a):
    def ms(lo, hi):
        if hi - lo < 2: return
        m = (lo + hi) // 2
        yield from ms(lo, m); yield from ms(m, hi)
        left = a[lo:m]; right = a[m:hi]; i = j = 0; k = lo
        while i < len(left) and j < len(right):
            yield k
            if left[i] <= right[j]: a[k] = left[i]; i += 1
            else: a[k] = right[j]; j += 1
            k += 1
        for x in left[i:] + right[j:]:
            a[k] = x; yield k; k += 1
    yield from ms(0, len(a))

def quick(a):
    def qs(lo, hi):
        if lo >= hi: return
        p = a[hi]; i = lo
        for j in range(lo, hi):
            yield j
            if a[j] < p: a[i], a[j] = a[j], a[i]; i += 1
        a[i], a[hi] = a[hi], a[i]
        yield from qs(lo, i - 1); yield from qs(i + 1, hi)
    yield from qs(0, len(a) - 1)

class SortRace(Reel):
    round_idx = 0
    def winner(self):
        for p in self.panels:
            if p["done"] and p["done"][0] == 1: return p["name"]
    duration = 30
    name = "03_sort_race"
    hook = "Which sort finishes first?"
    sub = "Guess before it ends"

    def setup(self):
        base = list(range(1, 51)); random.shuffle(base)
        kind = self.round_idx % 4
        if kind == 1: base = list(range(50, 0, -1)); self.sub = "Round 2: numbers reversed"
        elif kind == 2:
            base = list(range(1, 51))
            for _ in range(4):
                a, b = random.randrange(50), random.randrange(50); base[a], base[b] = base[b], base[a]
            self.sub = "Round 3: almost sorted already"
        elif kind == 3: base = [random.choice([10, 20, 30, 40, 50]) for _ in range(50)]; self.sub = "Round 4: only 5 different values"
        self.panels = []
        for nm, fn in [("Bubble", bubble), ("Insertion", insertion), ("Merge", merge_sort), ("Quick", quick)]:
            a = base[:]
            self.panels.append(dict(name=nm, a=a, g=fn(a), hi=-1, done=None, ops=0))
        self.rank = 0

    def frame(self, ctx, i, t):
        if t > 1.0:
            for p in self.panels:
                if p["done"] is not None: continue
                for _ in range(5):
                    try:
                        p["hi"] = next(p["g"]); p["ops"] += 1
                    except StopIteration:
                        self.rank += 1; p["done"] = (self.rank, t); p["hi"] = -1
                        if self.rank == 4: self.end_t = t
                        for f in (523.25, 659.25, 783.99):
                            self.note(t, f * (1.5 if self.rank == 1 else 1), 0.5, "bell")
                        break
                if p["done"] is None and p["hi"] >= 0:
                    self.note(t, 180 + p["a"][p["hi"]] * 14, 0.12, "tick")
        for k, p in enumerate(self.panels):
            px = 40 + (k % 2) * 520; py = 420 + (k // 2) * 690; pw, ph = 480, 600
            ctx.rectangle(px, py, pw, ph); ctx.set_source_rgba(1, 1, 1, 0.04); ctx.fill()
            bw = pw / 50
            for j, v in enumerate(p["a"]):
                bh = v / 50 * (ph - 120)
                if j == p["hi"]: col = (1, 1, 1)
                elif p["done"]: col = (0.35, 0.9, 0.45)
                else: col = hsv(v / 60, 0.7, 1)
                ctx.rectangle(px + j * bw + 1, py + ph - bh, bw - 2, bh); ctx.set_source_rgb(*col); ctx.fill()
            text(ctx, p["name"], px + pw / 2, py + 50, 44)
            text(ctx, f"{p['ops']} steps", px + pw / 2, py + 95, 30, rgb=(0.7, 0.7, 0.75), weight="normal")
            if p["done"]:
                r = p["done"][0]
                text(ctx, f"#{r}", px + pw / 2, py + 330, 140, rgb=(1, 0.85, 0.3) if r == 1 else (1, 1, 1),
                     alpha=min(1, (t - p["done"][1]) * 4))


# ---------------------------------------------------------------- 4. Marble race
class MarbleRace(Reel):
    course = 5200
    def winner(self):
        return self.teams[self.order[0]][0] if self.order else None
    duration = 40
    name = "04_marble_race"
    hook = "Pick a color before it starts"
    sub = "Comment if yours won"
    teams = list(zip(NAMES[:6], PALETTE[:6]))
    labels = False

    def setup(self):
        self.pegs = []
        row = 0
        for y in range(500, self.course - 250, 120):
            off = 60 if row % 2 else 0
            for x in range(120 + off, 980, 125):
                if random.random() < 0.88: self.pegs.append((x, y))
            row += 1
        self.pegs = np.array(self.pegs, float)
        self.m = []
        n = len(self.teams); self.mr = 24 if n <= 8 else 19
        for k in range(n):
            row, col = divmod(k, 7)
            self.m.append(dict(p=np.array([160 + col * 127 + random.uniform(-5, 5), 420.0 + row * 60]), v=np.array([0.0, 0.0]),
                               c=k, fin=None))
        self.order = []; self.cam = 0.0; self.lasthit = 0

    def step(self, t, dt):
        mr, pr = self.mr, 9
        for m in self.m:
            if m["fin"] is not None: continue
            m["v"][1] += 1000 * dt
            m["v"] *= 0.9995
            m["p"] += m["v"] * dt
            x, y = m["p"]
            if x < 40 + mr: m["p"][0] = 40 + mr; m["v"][0] = abs(m["v"][0]) * 0.7
            if x > W - 40 - mr: m["p"][0] = W - 40 - mr; m["v"][0] = -abs(m["v"][0]) * 0.7
            near = np.abs(self.pegs[:, 1] - y) < 40
            for px, py in self.pegs[near]:
                dx, dy = x - px, y - py; d = math.hypot(dx, dy)
                if d < mr + pr and d > 0:
                    nx, ny = dx / d, dy / d
                    vn = m["v"][0] * nx + m["v"][1] * ny
                    if vn < 0:
                        m["v"][0] -= 1.55 * vn * nx; m["v"][1] -= 1.55 * vn * ny
                        m["v"][0] += random.uniform(-25, 25)
                        if t - self.lasthit > 0.07 and m is self.leader:
                            self.note(t, scale_note(int(py / 120) % 10, 0), 0.35); self.lasthit = t
                    m["p"][0] = px + nx * (mr + pr); m["p"][1] = py + ny * (mr + pr)
            if m["p"][1] > self.course:
                m["fin"] = t; self.order.append(m["c"])
                if len(self.order) == min(len(self.m), 6): self.end_t = t
                self.note(t, scale_note(max(0, 12 - len(self.order)), 0), 0.6, "bell")
        live = [m for m in self.m if m["fin"] is None]
        for a in range(len(live)):
            for b in range(a + 1, len(live)):
                A, B = live[a], live[b]; d = B["p"] - A["p"]; dist = np.hypot(*d)
                if 0 < dist < 2 * self.mr:
                    n = d / dist; rel = np.dot(A["v"] - B["v"], n)
                    if rel > 0:
                        A["v"] -= rel * n; B["v"] += rel * n
                    ov = 2 * self.mr - dist; A["p"] -= n * ov / 2; B["p"] += n * ov / 2

    def frame(self, ctx, i, t):
        live = [m for m in self.m if m["fin"] is None]
        self.leader = max(live, key=lambda m: m["p"][1]) if live else self.m[0]
        if t > 1.2:
            for s in range(5): self.step(t, 1 / (5 * FPS))
        target = min(self.course + 200 - H + 300, max(0, self.leader["p"][1] - 900)) if live else self.cam
        self.cam += (target - self.cam) * 0.15
        ctx.save(); ctx.translate(0, -self.cam)
        for px, py in self.pegs:
            if -50 < py - self.cam < H + 50: circle(ctx, px, py, 9, (0.55, 0.55, 0.65))
        ctx.rectangle(0, self.course, W, 14); ctx.set_source_rgb(1, 1, 1); ctx.fill()
        for k in range(0, W, 60):
            ctx.rectangle(k, self.course, 30, 14); ctx.set_source_rgb(0, 0, 0); ctx.fill()
        for m in self.m:
            if m["fin"] is None:
                circle(ctx, m["p"][0], m["p"][1], self.mr, self.teams[m["c"]][1])
                circle(ctx, m["p"][0] - 6, m["p"][1] - 6, 6, (1, 1, 1), 0.5)
                if self.labels:
                    text(ctx, self.teams[m["c"]][0][:3], m["p"][0], m["p"][1] - self.mr - 8, 24)
        ctx.restore()
        prog = min(1, max(0, self.leader["p"][1] / self.course))
        ctx.rectangle(60, 400, 960, 10); ctx.set_source_rgba(1, 1, 1, 0.15); ctx.fill()
        for m in self.m:
            pr = 1 if m["fin"] else min(1, m["p"][1] / self.course)
            circle(ctx, 60 + 960 * pr, 405, 12, self.teams[m["c"]][1])
        if self.order and getattr(self, "show_winner", True):
            text(ctx, f"{self.teams[self.order[0]][0]} WINS", W / 2, 1650, 100, rgb=self.teams[self.order[0]][1])
            text(ctx, "  ".join(f"{k + 1}.{self.teams[c][0][:3]}" for k, c in enumerate(self.order[:6])), W / 2, 1750, 38,
                 weight="normal")
        if t < 1.2:
            text(ctx, str(3 - int(t / 0.4)), W / 2, 900, 200)


# ---------------------------------------------------------------- 5. Battle royale
class BattleRoyale(Reel):
    def winner(self):
        return self.teams[self.win[0]][0] if self.win else None
    duration = 45
    name = "05_battle_royale"
    hook = "Last ball standing wins"
    sub = "Pick one. Don't change it."
    teams = list(zip(NAMES, PALETTE))
    ball_r = 34

    def setup(self):
        self.c = np.array([540.0, 1060.0]); self.R0 = 470
        self.b = []
        n = len(self.teams); r = self.ball_r
        for k in range(n):
            a = k / n * 6.283
            self.b.append(dict(p=self.c + 250 * np.array([math.cos(a), math.sin(a)]),
                               v=np.array([math.cos(a + 1.9), math.sin(a + 1.9)]) * random.uniform(500, 700),
                               hp=100.0, c=k, dead=None, flash=0))
        self.parts = []; self.win = None

    def R(self, t): return max(260, self.R0 - t * 10) if t < 24 else max(130, 260 - (t - 24) * 14)

    def step(self, t, dt):
        live = [b for b in self.b if b["dead"] is None]
        R = self.R(t); r = self.ball_r
        for b in live:
            b["p"] += b["v"] * dt
            d = b["p"] - self.c; dist = np.hypot(*d)
            if dist > R - r:
                n = d / dist; vn = np.dot(b["v"], n)
                if vn > 0: b["v"] -= 2 * vn * n; self.note(t, 140, 0.15, "tick")
                b["p"] = self.c + n * (R - r)
            sp = np.hypot(*b["v"])
            if sp < 450: b["v"] *= 450 / sp
            a = random.uniform(-0.03, 0.03); c, s_ = math.cos(a), math.sin(a)
            b["v"] = np.array([b["v"][0] * c - b["v"][1] * s_, b["v"][0] * s_ + b["v"][1] * c])
            if 2 <= len(live) <= 3:
                others = [o for o in live if o is not b]
                tgt = min(others, key=lambda o: np.hypot(*(o["p"] - b["p"])))["p"]
                d = tgt - b["p"]; b["v"] += d / (np.hypot(*d) + 1) * 900 * dt
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                A, B = live[i], live[j]; d = B["p"] - A["p"]; dist = np.hypot(*d)
                if 0 < dist < 2 * r:
                    n = d / dist; rel = np.dot(A["v"] - B["v"], n)
                    if rel > 0:
                        sa, sb = np.hypot(*A["v"]), np.hypot(*B["v"])
                        A["v"] -= rel * n; B["v"] += rel * n
                        loser = A if sa < sb else B
                        loser["hp"] -= random.uniform(14, 26); loser["flash"] = 6
                        self.note(t, scale_note(random.randint(3, 9), 0), 0.45)
                        if loser["hp"] <= 0: self.kill(loser, t)
                    ov = 2 * r - dist; A["p"] -= n * ov / 2; B["p"] += n * ov / 2
        live = [b for b in self.b if b["dead"] is None]
        if len(live) == 1 and self.win is None:
            self.win = (live[0]["c"], t); self.end_t = t + 0.5
            for f in (523.25, 659.25, 783.99, 1046.5): self.note(t + 0.1, f, 0.5, "bell")

    def kill(self, b, t):
        b["dead"] = t; b["hp"] = 0
        for _ in range(80):
            a = random.random() * 6.283; s = random.uniform(100, 700)
            self.parts.append([*b["p"], math.cos(a) * s, math.sin(a) * s, 1.0, self.teams[b["c"]][1]])
        self.note(t, 65, 1.0, "boom")

    def frame(self, ctx, i, t):
        if t > 1.0 and self.win is None:
            for s in range(6): self.step(t, 1 / (6 * FPS))
        elif self.win is not None:
            for b in self.b:
                if b["dead"] is None: b["v"] *= 0.95; b["p"] += b["v"] / FPS
        R = self.R(t)
        circle(ctx, *self.c, R, (1, 1, 1), 0.5, fill=False, lw=6)
        for b in self.b:
            if b["dead"] is not None: continue
            col = (1, 1, 1) if b["flash"] > 0 else self.teams[b["c"]][1]
            b["flash"] -= 1
            circle(ctx, *b["p"], self.ball_r, col)
            if len(self.teams) > 8:
                text(ctx, self.teams[b["c"]][0][:3], b["p"][0], b["p"][1] + 9, 24, rgb=(0, 0, 0), shadow=False)
            ctx.new_path(); ctx.arc(*b["p"], self.ball_r + 10, -math.pi / 2, -math.pi / 2 + 2 * math.pi * b["hp"] / 100)
            ctx.set_source_rgb(*self.teams[b["c"]][1]); ctx.set_line_width(6); ctx.stroke()
        for p in self.parts:
            p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[2] *= 0.96; p[3] *= 0.96; p[4] -= 1.0 / FPS
            if p[4] > 0: circle(ctx, p[0], p[1], 5, p[5], p[4])
        self.parts = [p for p in self.parts if p[4] > 0]
        # scoreboard
        for k, b in enumerate(self.b):
            x = 70 + (k % 4) * 260; y = 1620 + (k // 4) * 70
            a = 0.25 if b["dead"] is not None else 1
            circle(ctx, x, y - 14, 16, self.teams[b["c"]][1], a)
            text(ctx, f"{self.teams[b['c']][0][:3]} {max(0, int(b['hp']))}", x + 26, y, 30, alpha=a, align="left")
        if self.win:
            c, tw = self.win
            text(ctx, f"{self.teams[c][0]} WINS", W / 2, 1060, 120, rgb=self.teams[c][1], alpha=min(1, (t - tw) * 3))
