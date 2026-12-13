from base import *
import cv2

def blit_rgb(ctx, img_rgb_u8, x, y):
    """Draw an HxWx3 uint8 RGB array onto ctx at (x, y)."""
    h, w, _ = img_rgb_u8.shape
    bgra = np.empty((h, w, 4), np.uint8)
    bgra[..., 0] = img_rgb_u8[..., 2]; bgra[..., 1] = img_rgb_u8[..., 1]; bgra[..., 2] = img_rgb_u8[..., 0]
    bgra[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, w, h, w * 4)
    ctx.set_source_surface(surf, x, y); ctx.paint()


# ---------------------------------------------------------------- 10. Slime mold builds Oman's roads
CITIES = {"Muscat": (23.59, 58.41), "Sohar": (24.35, 56.71), "Nizwa": (22.93, 57.53), "Sur": (22.57, 59.53),
          "Salalah": (17.02, 54.09), "Ibri": (23.23, 56.52), "Duqm": (19.66, 57.70), "Buraimi": (24.25, 55.79),
          "Ibra": (22.69, 58.53), "Rustaq": (23.39, 57.42), "Haima": (19.96, 56.28), "Khasab": (26.18, 56.25)}

class SlimeOman(Reel):
    name = "10_slime_mold_oman"
    duration = 24
    hook = "Slime mold vs Oman's roads"
    sub = "No map given. Just food at each city."
    S = 3   # sim cell = 3 px

    def proj(self, lat, lon):
        x = 90 + (lon - 53.6) / 6.4 * 900
        y = 1820 - (lat - 16.6) / 9.9 * 1360
        return x, y

    def setup(self):
        self.gw, self.gh = W // self.S, H // self.S
        self.trail = np.zeros((self.gh, self.gw), np.float32)
        self.food = np.zeros_like(self.trail)
        self.cpix = {}
        for c, (la, lo) in CITIES.items():
            x, y = self.proj(la, lo); self.cpix[c] = (x, y)
            cv2.circle(self.food, (int(x / self.S), int(y / self.S)), 4, 1.0, -1)
        N = 60000
        # spawn agents at random cities
        keys = list(self.cpix.values())
        idx = np.random.randint(0, len(keys), N)
        base = np.array(keys)[idx] / self.S
        self.pos = base + np.random.randn(N, 2) * 3
        self.ang = np.random.rand(N) * 2 * np.pi
        self.lut = np.zeros((256, 1, 3), np.uint8)
        for v in range(256):
            f = v / 255
            self.lut[v, 0] = (int(255 * min(1, f * 1.6)), int(255 * min(1, f * 1.1) ** 1.3), int(255 * f ** 3 * 0.6))
        self.flash = {}

    def sense(self, a, dist=9):
        x = (self.pos[:, 0] + np.cos(a) * dist).astype(np.int32) % self.gw
        y = (self.pos[:, 1] + np.sin(a) * dist).astype(np.int32) % self.gh
        return self.trail[y, x]

    def step(self):
        sa, ra = 0.5, 0.35
        f = self.sense(self.ang); l = self.sense(self.ang + sa); r = self.sense(self.ang - sa)
        rnd = np.random.rand(len(self.ang))
        turn = np.where((l > f) & (l > r), ra, np.where((r > f) & (r > l), -ra, np.where((f < l) & (f < r), (rnd - 0.5) * 2 * ra, 0)))
        self.ang += turn
        self.pos[:, 0] += np.cos(self.ang) * 1.2; self.pos[:, 1] += np.sin(self.ang) * 1.2
        # bounce off the region border
        out = (self.pos[:, 0] < 10) | (self.pos[:, 0] > self.gw - 10) | (self.pos[:, 1] < 125) | (self.pos[:, 1] > self.gh - 15)
        self.ang[out] += np.pi
        np.clip(self.pos[:, 0], 10, self.gw - 10, out=self.pos[:, 0]); np.clip(self.pos[:, 1], 125, self.gh - 15, out=self.pos[:, 1])
        xi = self.pos[:, 0].astype(np.int32); yi = self.pos[:, 1].astype(np.int32)
        np.add.at(self.trail, (yi, xi), 0.6)
        self.trail += self.food * 3.0
        self.trail = cv2.blur(self.trail, (3, 3)) * 0.92

    def frame(self, ctx, i, t):
        for _ in range(3): self.step()
        v = np.clip(self.trail * 18, 0, 255).astype(np.uint8)
        col = cv2.applyColorMap(v, self.lut) if False else self.lut[v, 0]
        big = cv2.resize(col, (W, H), interpolation=cv2.INTER_LINEAR)
        blit_rgb(ctx, big, 0, 0)
        if i % 30 == 0 and t > 0.5:
            c = random.choice(list(self.cpix)); self.flash[c] = t
            self.note(t, scale_note(random.randint(3, 10), 0), 0.35, "bell")
        for c, (x, y) in self.cpix.items():
            fl = max(0, 1 - (t - self.flash.get(c, -9)) * 2)
            circle(ctx, x, y, 11 + 8 * fl, (1, 1, 1))
            text(ctx, c, x + (22 if x < 900 else -22), y + 10, 30, align="left" if x < 900 else "right")
        if t > 14:
            text(ctx, "It drew a road network", W / 2, 1880 - 40, 50, rgb=(1, 0.85, 0.3), alpha=min(1, (t - 14) * 2))


# ---------------------------------------------------------------- 11. Ant colonies race
class AntRace(Reel):
    round_idx = 0
    def winner(self):
        return "RED" if self.col[0]["score"] >= self.col[1]["score"] else "BLUE"
    name = "11_ant_colony_race"
    duration = 26
    hook = "Two ant colonies. One food pile."
    sub = "Fast scouts (red) vs strong trails (blue)"
    S = 4

    def setup(self):
        self.gw, self.gh = W // self.S, H // self.S
        fx = [W / 2, 300, 780, 540][self.round_idx % 4]; fy = [640, 700, 700, 1100][self.round_idx % 4]
        self.food_xy = np.array([fx / self.S, fy / self.S])
        self.food = 1500
        self.col = []
        nests = [np.array([200 / self.S, 1650 / self.S]), np.array([880 / self.S, 1650 / self.S])]
        # (speed, pheromone strength, randomness)
        params = [(2.4, 0.6, 0.55), (2.0, 1.4, 0.35)]
        rgb = [(1, 0.35, 0.35), (0.35, 0.65, 1)]
        for k in range(2):
            N = 900
            self.col.append(dict(nest=nests[k], pos=np.tile(nests[k], (N, 1)) + np.random.randn(N, 2),
                                 ang=np.random.rand(N) * 6.283, carry=np.zeros(N, bool),
                                 ph=np.zeros((self.gh, self.gw), np.float32), sp=params[k][0], st=params[k][1],
                                 rn=params[k][2], score=0, rgb=rgb[k]))

    def sense(self, c, a, d=6):
        x = np.clip((c["pos"][:, 0] + np.cos(a) * d).astype(int), 0, self.gw - 1)
        y = np.clip((c["pos"][:, 1] + np.sin(a) * d).astype(int), 0, self.gh - 1)
        return c["ph"][y, x]

    def step(self, t):
        for k, c in enumerate(self.col):
            pos, ang, carry = c["pos"], c["ang"], c["carry"]
            # searching ants follow pheromone toward food
            f = self.sense(c, ang); l = self.sense(c, ang + 0.6); r = self.sense(c, ang - 0.6)
            turn = np.where((l > f) & (l > r), 0.4, np.where(r > f, -0.4, 0.0))
            turn += (np.random.rand(len(ang)) - 0.5) * c["rn"]
            # carrying ants head home
            home = np.arctan2(c["nest"][1] - pos[:, 1], c["nest"][0] - pos[:, 0])
            diff = (home - ang + np.pi) % (2 * np.pi) - np.pi
            turn = np.where(carry, diff * 0.3 + (np.random.rand(len(ang)) - 0.5) * 0.2, turn)
            ang += turn
            pos[:, 0] += np.cos(ang) * c["sp"]; pos[:, 1] += np.sin(ang) * c["sp"]
            out = (pos[:, 0] < 2) | (pos[:, 0] > self.gw - 3) | (pos[:, 1] < 100) | (pos[:, 1] > self.gh - 3)
            ang[out] += np.pi
            np.clip(pos[:, 0], 2, self.gw - 3, out=pos[:, 0]); np.clip(pos[:, 1], 100, self.gh - 3, out=pos[:, 1])
            # pick up food
            if self.food > 0:
                d = np.hypot(*(pos - self.food_xy).T)
                got = (~carry) & (d < 12)
                n = min(int(got.sum()), self.food)
                if n:
                    ids = np.where(got)[0][:n]; carry[ids] = True; self.food -= n; ang[ids] += np.pi
            # drop at nest
            d = np.hypot(*(pos - c["nest"]).T)
            home_now = carry & (d < 10)
            nh = int(home_now.sum())
            if nh:
                carry[home_now] = False; ang[home_now] += np.pi; c["score"] += nh
                if random.random() < 0.5: self.note(t, scale_note(4 + k * 3 + random.randint(0, 2), 0), 0.3)
            xi = pos[carry, 0].astype(int); yi = pos[carry, 1].astype(int)
            np.add.at(c["ph"], (yi, xi), c["st"])
            c["ph"] = cv2.blur(c["ph"], (3, 3)) * 0.985

    def frame(self, ctx, i, t):
        if t > 1.0:
            for _ in range(2): self.step(t)
        img = np.zeros((self.gh, self.gw, 3), np.float32)
        for c in self.col:
            p = np.clip(c["ph"] * 25, 0, 140)
            for ch in range(3): img[..., ch] += p * c["rgb"][ch]
        img = np.clip(img + np.array(BG) * 255, 0, 255).astype(np.uint8)
        blit_rgb(ctx, cv2.resize(img, (W, H), interpolation=cv2.INTER_LINEAR), 0, 0)
        circle(ctx, self.food_xy[0] * self.S, self.food_xy[1] * self.S, 20 + 40 * self.food / 1500, (0.4, 0.95, 0.5))
        text(ctx, f"FOOD {self.food}", W / 2, self.food_xy[1] * self.S - 80, 36, rgb=(0.5, 1, 0.6))
        for c in self.col:
            pts = c["pos"] * self.S
            ctx.set_source_rgb(*c["rgb"])
            for x, y in pts[::2]:
                ctx.rectangle(x - 2, y - 2, 4, 4)
            ctx.fill()
            circle(ctx, c["nest"][0] * self.S, c["nest"][1] * self.S, 30, c["rgb"], fill=False, lw=6)
            text(ctx, str(c["score"]), c["nest"][0] * self.S, c["nest"][1] * self.S + 110, 70, rgb=c["rgb"])
        if self.food <= 0 and all(not c["carry"].any() for c in self.col) and self.end_t is None:
            self.end_t = t
            for f in (523.25, 659.25, 783.99): self.note(t, f, 0.5, "bell")
        if self.end_t is not None:
            w = max(self.col, key=lambda c: c["score"])
            nm = "RED" if w is self.col[0] else "BLUE"
            text(ctx, f"{nm} WINS", W / 2, 1100, 120, rgb=w["rgb"])


# ---------------------------------------------------------------- 14. Evolution in 20 seconds
class Evolution(Reel):
    name = "14_evolution_20s"
    duration = 26
    hook = "They start dumb. Watch them learn."
    sub = "Each generation copies the best"

    def setup(self):
        self.N, self.L = 80, 140
        self.genes = (np.random.rand(self.N, self.L, 2) - 0.5) * 2
        self.target = np.array([540.0, 560.0])
        self.walls = [(220, 1150, 640, 30), (300, 880, 780, 30)]
        self.gen = 1; self.reset(); self.hist = []

    def reset(self):
        self.pos = np.tile([540.0, 1720.0], (self.N, 1)); self.vel = np.zeros((self.N, 2))
        self.alive = np.ones(self.N, bool); self.hit = np.zeros(self.N, bool); self.k = 0
        self.best_t = np.full(self.N, self.L, float)

    def step(self):
        k = self.k
        m = self.alive & ~self.hit
        self.vel[m] += self.genes[m, k] * 1.4
        sp = np.hypot(*self.vel.T); f = sp > 22; self.vel[f] *= (22 / sp[f])[:, None]
        self.pos[m] += self.vel[m]
        for (x, y, w, h) in self.walls:
            inw = (self.pos[:, 0] > x) & (self.pos[:, 0] < x + w) & (self.pos[:, 1] > y) & (self.pos[:, 1] < y + h)
            self.alive &= ~inw
        oob = (self.pos[:, 0] < 0) | (self.pos[:, 0] > W) | (self.pos[:, 1] < 420) | (self.pos[:, 1] > H)
        self.alive &= ~oob
        d = np.hypot(*(self.pos - self.target).T)
        newhit = (d < 40) & ~self.hit
        self.best_t[newhit] = k; self.hit |= newhit
        self.k += 1

    def evolve(self, t):
        d = np.hypot(*(self.pos - self.target).T)
        fit = 1 / (d + 1) ** 2
        fit[self.hit] *= 10 * (self.L / (self.best_t[self.hit] + 1))
        fit[~self.alive] *= 0.1
        reached = int(self.hit.sum())
        self.hist.append(reached)
        self.note(t, scale_note(min(14, reached // 5), 0), 0.5, "bell")
        p = fit / fit.sum()
        a = np.random.choice(self.N, self.N, p=p); b = np.random.choice(self.N, self.N, p=p)
        cut = np.random.randint(0, self.L, self.N)
        mask = np.arange(self.L)[None, :] < cut[:, None]
        child = np.where(mask[..., None], self.genes[a], self.genes[b])
        mut = np.random.rand(self.N, self.L) < 0.012
        child[mut] = (np.random.rand(int(mut.sum()), 2) - 0.5) * 2
        self.genes = child; self.gen += 1; self.reset()

    def frame(self, ctx, i, t):
        if t > 0.8:
            for _ in range(7):
                if self.k >= self.L: self.evolve(t); break
                self.step()
        for (x, y, w, h) in self.walls:
            ctx.rectangle(x, y, w, h); ctx.set_source_rgb(0.55, 0.55, 0.65); ctx.fill()
        circle(ctx, *self.target, 40, (0.4, 0.95, 0.5), 0.25); circle(ctx, *self.target, 18, (0.4, 0.95, 0.5))
        for j in range(self.N):
            c = (0.4, 0.95, 0.5) if self.hit[j] else ((1, 1, 1) if self.alive[j] else (1, 0.35, 0.35))
            circle(ctx, self.pos[j, 0], self.pos[j, 1], 7, c, 0.9 if self.alive[j] else 0.4)
        text(ctx, f"Generation {self.gen}", W / 2, 1830, 64, rgb=(1, 0.85, 0.3))
        last = self.hist[-1] if self.hist else 0
        text(ctx, f"Reached the goal: {last}/{self.N}", W / 2, 470, 40, rgb=(0.8, 0.9, 0.85), weight="normal")
        # mini chart of progress
        for j, v in enumerate(self.hist[-30:]):
            h = v / self.N * 120
            ctx.rectangle(60 + j * 16, 1760 - h - 40, 12, h); ctx.set_source_rgba(0.4, 0.95, 0.5, 0.6); ctx.fill()
