"""Overlays, music and SFX for the Ezhuthachan vs Washington 3D render."""
from base import *
from comedy import outlined, YELLOW
import cv2, os

FR = os.environ.get("FRAMES3D", "/home/claude/r3d/frames")
FPS3D = 12

def pop(x):
    x = max(0.0, min(1.0, x)); return 1 + 0.3 * math.sin(x * math.pi) if x < 1 else 1.0

def card(ctx, s, y, size, col, t0, t, dur=1.6, sub=None):
    if not (t0 <= t < t0 + dur): return
    k = pop((t - t0) / 0.25); a = min(1, (t0 + dur - t) * 4)
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(k, k)
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    while ctx.text_extents(s)[4] > 1000: size -= 4; ctx.set_font_size(size)
    outlined(ctx, s, -ctx.text_extents(s)[4] / 2, 0, size, col, a)
    if sub:
        ctx.set_font_size(size * 0.5); outlined(ctx, sub, -ctx.text_extents(sub)[4] / 2, size * 0.8, size * 0.5, (1, 1, 1), a)
    ctx.restore()

class EzVsWash(Reel):
    name = "ezhuthachan_vs_washington"
    duration = 41
    pad = "comedy"

    def setup(self):
        self.cache = {}
        # SFX timeline
        n = self.note
        n(0.2, 1, 0.8, "whoosh"); n(0.6, 55, 0.9, "boom")
        for r0 in (3.5, 14, 24.5): n(r0, 1, 0.8, "whoosh"); n(r0 + 0.2, 1320, 0.5, "ding")
        for k in range(60): n(4.5 + k * 0.1, 3000 + random.randint(0, 800), 0.06, "tick")   # frantic stylus scratching
        for k in range(8): n(5.0 + k * 0.6, 800, 0.08, "tick")                                  # slow quill
        n(10.0, 60, 0.9, "boom"); n(10.0, 1, 0.7, "scratch")                                    # ink splat
        n(12.5, 1320, 0.6, "ding"); n(12.7, 1760, 0.5, "ding")                                  # point E
        for k in range(30): n(14.5 + k * 0.14, 180 + 40 * (k % 2), 0.12, "tick")              # rowing
        for k in range(5): n(18.7 + k * 1.1, 110, 0.3, "boing")                                 # snoring
        n(23.2, 1320, 0.6, "ding"); n(23.4, 1760, 0.5, "ding")                                  # point W
        for k in range(6): n(24.8 + k * 0.5, 90, 0.9, "knock")                                  # chopping
        n(27.3, 70, 1.0, "boom")                                                                # tree falls
        n(28.6, 1, 0.6, "whoosh")
        for k in range(12): n(29.5 + k * 0.2, 300 + k * 60, 0.25, "pluck")                      # magic growing
        n(32.9, 300, 1.0, "boing"); n(32.9, 50, 1.0, "boom"); n(33.0, 1975, 0.6, "ding")         # BONK
        for k in range(6): n(34.0 + k * 0.12, 2200 + 300 * (k % 2), 0.3, "tick")                # parrot squawk
        n(35.8, 1320, 0.6, "ding"); n(36.0, 1760, 0.5, "ding")                                  # point E
        for f in (523.25, 659.25, 783.99, 1046.5): n(36.3, f, 0.5, "bell")
        # bouncy melody over the beat
        scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33]
        rnd = random.Random(7); patt = [rnd.choice(scale) for _ in range(16)]
        b = 0
        while b * 0.25 < self.duration - 1:
            if b % 2 == 0 or rnd.random() < 0.3: n(b * 0.25, patt[b % 16], 0.16, "pluck")
            b += 1

    def frame3d(self, t):
        f = min(int(t * FPS3D), 491)
        while f >= 0 and not os.path.exists(f"{FR}/f{f:04d}.png"): f -= 1
        if f in self.cache: return self.cache[f]
        img = cv2.imread(f"{FR}/f{f:04d}.png")
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
        blur = cv2.GaussianBlur(img, (0, 0), 2.0); img = cv2.addWeighted(img, 1.5, blur, -0.5, 0)
        bgra = np.empty((H, W, 4), np.uint8); bgra[..., :3] = img; bgra[..., 3] = 255
        self.cache = {f: bgra}; return bgra

    def frame(self, ctx, i, t):
        bgra = self.frame3d(t)
        surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
        ctx.set_source_surface(surf, 0, 0); ctx.paint()
        if 32.9 <= t < 33.05: fade(ctx, 0.7, (1, 1, 1))   # bonk flash

    def overlay(self, ctx, t):
        # top bar with names and score
        g = cairo.LinearGradient(0, 0, 0, 330); g.add_color_stop_rgba(0, 0, 0, 0, 0.75); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.rectangle(0, 0, W, 330); ctx.set_source(g); ctx.fill()
        e = (1 if t >= 12.5 else 0) + (1 if t >= 35.8 else 0); w = 1 if t >= 23.2 else 0
        outlined(ctx, "EZHUTHACHAN", 40, 120, 52, (1, 0.8, 0.3))
        ctx.set_font_size(52); outlined(ctx, "WASHINGTON", W - 40 - ctx.text_extents("WASHINGTON")[4], 120, 52, (0.6, 0.8, 1))
        sc_ = f"{e} - {w}"; ctx.set_font_size(110)
        k = 1.0
        for tp in (12.5, 23.2, 35.8):
            if tp <= t < tp + 0.4: k = pop((t - tp) / 0.4)
        ctx.save(); ctx.translate(W / 2, 260); ctx.scale(k, k)
        outlined(ctx, sc_, -ctx.text_extents(sc_)[4] / 2, 0, 110, (1, 1, 1)); ctx.restore()
        # cards and gags
        card(ctx, "EZHUTHACHAN", 1340, 110, (1, 0.8, 0.3), 0.0, t, 3.4)
        card(ctx, "vs", 1450, 80, (1, 1, 1), 0.4, t, 3.0)
        card(ctx, "GEORGE WASHINGTON", 1560, 90, (0.6, 0.8, 1), 0.8, t, 2.6)
        card(ctx, "ROUND 1", 1380, 130, YELLOW, 3.5, t, 1.6, "WRITING")
        card(ctx, "Palm leaf: 9000 words/min", 1620, 58, (1, 1, 1), 5.5, t, 2.5)
        card(ctx, "Quill: 4 words/min", 1620, 58, (1, 1, 1), 8.0, t, 2.0)
        card(ctx, "SPLAT!", 1380, 150, (0.3, 0.3, 0.35), 10.0, t, 1.4)
        card(ctx, "POINT: EZHUTHACHAN", 1400, 80, (1, 0.8, 0.3), 12.5, t, 1.5)
        card(ctx, "ROUND 2", 1380, 130, YELLOW, 14.0, t, 1.6, "BOAT RACE")
        card(ctx, "Snake boat + parrot power", 1620, 58, (1, 1, 1), 15.6, t, 2.5)
        card(ctx, "...the parrot fell asleep", 1620, 62, (1, 1, 1), 18.7, t, 3.0)
        if 18.7 <= t < 23.5:
            for k2 in range(3):
                ph = (t * 0.8 + k2 / 3) % 1
                text(ctx, "z", 380 + 40 * k2 + ph * 50, 1180 - ph * 200, 50 + 20 * k2, rgb=(1, 1, 1), alpha=1 - ph)
        card(ctx, "POINT: WASHINGTON", 1400, 80, (0.6, 0.8, 1), 23.2, t, 1.3)
        card(ctx, "ROUND 3", 1380, 130, YELLOW, 24.5, t, 1.6, "TREES")
        card(ctx, "\"I cannot tell a lie...\"", 1620, 60, (0.6, 0.8, 1), 27.6, t, 1.8)
        card(ctx, "Kerala coconut tree:", 1560, 60, (1, 0.8, 0.3), 29.5, t, 3.2, "grows anywhere")
        card(ctx, "BONK!", 1150, 190, (1, 0.35, 0.2), 32.9, t, 1.3)
        card(ctx, "WIG STOLEN", 1600, 90, (1, 1, 1), 34.2, t, 1.6)
        card(ctx, "POINT: EZHUTHACHAN", 1400, 80, (1, 0.8, 0.3), 35.8, t, 1.2)
        if t >= 37.0:
            a = min(1, (t - 37.0) * 3)
            ctx.rectangle(0, 1330, W, 420); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill()
            k3 = pop((t - 37.0) / 0.3)
            ctx.save(); ctx.translate(W / 2, 1450); ctx.scale(k3, k3)
            s = "EZHUTHACHAN WINS 2-1"; sz = 96
            ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(sz)
            while ctx.text_extents(s)[4] > 900: sz -= 4; ctx.set_font_size(sz)
            outlined(ctx, s, -ctx.text_extents(s)[4] / 2, 0, sz, (1, 0.8, 0.3), a); ctx.restore()
            s2 = "Rematch? Comment E or W"; ctx.set_font_size(60)
            outlined(ctx, s2, W / 2 - ctx.text_extents(s2)[4] / 2, 1560, 60, (1, 1, 1), a)
            text(ctx, "@chat.decidestv", W / 2, 1660, 42, rgb=(0.85, 0.85, 0.9), alpha=a, weight="normal")


class EzRematch(EzVsWash):
    name = "ezhuthachan_vs_washington_rematch"
    duration = 40

    def setup(self):
        global FR
        FR = "/home/claude/r3d/frames_rm"
        self.cache = {}
        n = self.note
        n(0.2, 1, 0.8, "whoosh"); n(0.6, 55, 0.9, "boom")
        for r0 in (3.5, 14, 24.5): n(r0, 1, 0.8, "whoosh"); n(r0 + 0.2, 1320, 0.5, "ding")
        for k in range(14): n(4.0 + k * 0.4, 90, 0.5, "knock")                     # tug grunts
        for k in range(6): n(9.1 + k * 0.13, 2400 + 300 * (k % 2), 0.35, "tick")   # peck peck
        n(9.9, 300, 1.0, "boing"); n(10.2, 1, 0.7, "whoosh"); n(10.7, 55, 0.9, "boom")
        n(11.5, 1320, 0.6, "ding"); n(11.7, 1760, 0.5, "ding")
        for t0, ok in ((15.7, 1), (16.7, 1), (17.7, 0), (18.5, 1), (19.5, 1), (20.5, 0), (21.3, 1)):
            n(t0, 1, 0.4, "whoosh")
            n(t0 + 0.05, 600 if ok else 200, 0.6, "ding" if ok else "boing")
        n(22.5, 1320, 0.6, "ding"); n(22.7, 1760, 0.5, "ding")
        for k in range(20): n(25.0 + k * 0.15, 700 + 40 * (k % 4), 0.06, "tick")    # chai pouring
        n(28.0, 1, 0.8, "whoosh"); n(29.5, 60, 1.0, "boom"); n(29.6, 1, 0.8, "scratch")
        for k in range(8): n(31.0 + k * 0.3, 2200 + 200 * (k % 3), 0.2, "tick")     # parrot hmm
        n(33.5, 300, 0.8, "boing")
        for f in (392, 466, 392, 349): n(34.0 + 0.25 * [0, 1, 2, 3][[392, 466, 392, 349].index(f)], f, 0.4, "bell")
        for f in (523.25, 659.25, 783.99): n(36.3, f, 0.45, "bell")
        scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33]
        rnd = random.Random(11); patt = [rnd.choice(scale) for _ in range(16)]; b = 0
        while b * 0.25 < self.duration - 1:
            if b % 2 == 0 or rnd.random() < 0.3: n(b * 0.25, patt[b % 16], 0.16, "pluck")
            b += 1

    def frame3d(self, t):
        f = min(int(t * FPS3D), 479)
        while f >= 0 and not os.path.exists(f"{FR}/f{f:04d}.png"): f -= 1
        if f in self.cache: return self.cache[f]
        img = cv2.imread(f"{FR}/f{f:04d}.png")
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
        blur = cv2.GaussianBlur(img, (0, 0), 2.0); img = cv2.addWeighted(img, 1.5, blur, -0.5, 0)
        bgra = np.empty((H, W, 4), np.uint8); bgra[..., :3] = img; bgra[..., 3] = 255
        self.cache = {f: bgra}; return bgra

    def frame(self, ctx, i, t):
        bgra = self.frame3d(t)
        surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
        ctx.set_source_surface(surf, 0, 0); ctx.paint()
        if 9.9 <= t < 10.05: fade(ctx, 0.6, (1, 1, 1))

    def overlay(self, ctx, t):
        g = cairo.LinearGradient(0, 0, 0, 330); g.add_color_stop_rgba(0, 0, 0, 0, 0.75); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.rectangle(0, 0, W, 330); ctx.set_source(g); ctx.fill()
        e = 1 if t >= 11.5 else 0; w = 1 if t >= 22.5 else 0
        outlined(ctx, "EZHUTHACHAN", 40, 120, 52, (1, 0.8, 0.3))
        ctx.set_font_size(52); outlined(ctx, "WASHINGTON", W - 40 - ctx.text_extents("WASHINGTON")[4], 120, 52, (0.6, 0.8, 1))
        sc_ = f"{e} - {w}"; ctx.set_font_size(110); k = 1.0
        for tp in (11.5, 22.5):
            if tp <= t < tp + 0.4: k = pop((t - tp) / 0.4)
        ctx.save(); ctx.translate(W / 2, 260); ctx.scale(k, k); outlined(ctx, sc_, -ctx.text_extents(sc_)[4] / 2, 0, 110, (1, 1, 1)); ctx.restore()
        card(ctx, "THE REMATCH", 1360, 120, YELLOW, 0.0, t, 3.4, "Ezhuthachan vs George Washington")
        card(ctx, "ROUND 1", 1380, 130, YELLOW, 3.5, t, 1.6, "TUG OF WAR")
        card(ctx, "The parrot has entered the chat", 1620, 54, (1, 1, 1), 7.8, t, 2.0)
        card(ctx, "PECK!", 1300, 150, (0.4, 1, 0.4), 9.2, t, 1.0)
        card(ctx, "POINT: EZHUTHACHAN", 1400, 80, (1, 0.8, 0.3), 11.5, t, 1.5)
        card(ctx, "ROUND 2", 1380, 130, YELLOW, 14.0, t, 1.6, "COCONUT CATCH")
        card(ctx, "Tricorn hat = cheat code", 1620, 58, (0.6, 0.8, 1), 18.6, t, 2.4)
        card(ctx, "POINT: WASHINGTON", 1400, 80, (0.6, 0.8, 1), 22.5, t, 1.5)
        card(ctx, "ROUND 3", 1380, 130, YELLOW, 24.5, t, 1.6, "TEA TIME")
        card(ctx, "Kerala pulled chai", 1560, 58, (1, 0.8, 0.3), 26.2, t, 1.8)
        card(ctx, "vs the Boston Tea Party", 1630, 58, (0.6, 0.8, 1), 28.0, t, 2.2)
        card(ctx, "SPLASH!", 1300, 150, (0.4, 0.75, 1), 29.5, t, 1.2)
        card(ctx, "The parrot judges...", 1620, 58, (1, 1, 1), 31.0, t, 2.4)
        card(ctx, "DRAW!", 1300, 170, (1, 0.35, 0.2), 33.8, t, 2.2)
        if t >= 36.2:
            a = min(1, (t - 36.2) * 3)
            ctx.rectangle(0, 1330, W, 420); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill()
            s = "REMATCH ENDS 1-1"; ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(92)
            outlined(ctx, s, W / 2 - ctx.text_extents(s)[4] / 2, 1450, 92, YELLOW, a)
            s2 = "You pick the DECIDER round"; ctx.set_font_size(58)
            outlined(ctx, s2, W / 2 - ctx.text_extents(s2)[4] / 2, 1550, 58, (1, 1, 1), a)
            text(ctx, "Comment below @chat.decidestv", W / 2, 1650, 42, rgb=(0.85, 0.85, 0.9), alpha=a, weight="normal")
