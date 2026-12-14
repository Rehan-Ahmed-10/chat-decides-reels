"""2D cartoon comedy reels: shaded characters, lip-synced voices, visual gags, bold captions."""
from base import *
from chars import person, default, SKIN, ell, rgrad, lgrad, mix
from comedy import outlined, YELLOW
import voice as V

VOICES = {"n": ("bm_george", 1.02), "dad": ("hm_omega", 0.95), "amma": ("hf_alpha", 0.95),
          "ammachi": ("hf_beta", 0.88), "son": ("am_puck", 1.05)}

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def pop(x):   # overshoot pop-in 0..1
    x = max(0.0, min(1.0, x)); return 1 + 0.25 * math.sin(x * math.pi) if x < 1 else 1.0

# ------------------------------------------------------------------ backgrounds and props
def wall(ctx, top=(0.62, 0.72, 0.68), bot=(0.5, 0.6, 0.56), floor_y=1350, floor=(0.55, 0.42, 0.32)):
    g = cairo.LinearGradient(0, 0, 0, floor_y); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    ctx.rectangle(0, 0, W, floor_y); ctx.set_source(g); ctx.fill()
    g = cairo.LinearGradient(0, floor_y, 0, H); g.add_color_stop_rgb(0, *mix(floor, 1.1)); g.add_color_stop_rgb(1, *mix(floor, 0.7))
    ctx.rectangle(0, floor_y, W, H - floor_y); ctx.set_source(g); ctx.fill()
    ctx.rectangle(0, floor_y - 18, W, 18); ctx.set_source_rgb(*mix(floor, 0.6)); ctx.fill()

def tint(ctx, rgb, a):
    if a > 0: ctx.set_source_rgba(*rgb, a); ctx.paint()

def vignette(ctx, a=0.55):
    g = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a); ctx.set_source(g); ctx.paint()

def bedroom(ctx, t, night=1.0, heat=0.0, ac_on=True):
    top = (0.25, 0.3, 0.42) if night else (0.85, 0.8, 0.68)
    wall(ctx, top, mix(top, 0.8), 1350, (0.45, 0.33, 0.25))
    # window with moon
    ctx.rectangle(90, 420, 260, 340); ctx.set_source_rgb(0.4, 0.3, 0.22); ctx.fill()
    ctx.rectangle(105, 435, 230, 310); ctx.set_source_rgb(*((0.05, 0.08, 0.2) if night else (0.6, 0.8, 0.95))); ctx.fill()
    if night: circle(ctx, 260, 520, 40, (0.95, 0.93, 0.8))
    else: circle(ctx, 250, 520, 50, (1, 0.85, 0.3))
    # wall clock
    circle(ctx, 540, 470, 70, (0.95, 0.95, 0.92)); circle(ctx, 540, 470, 70, (0.3, 0.2, 0.15), fill=False, lw=8)
    # AC unit
    ctx.rectangle(640, 380, 380, 130); ctx.set_source(lgrad(0, 380, 0, 510, (0.95, 0.95, 0.96))); ctx.fill()
    ctx.rectangle(660, 470, 340, 18); ctx.set_source_rgb(0.75, 0.77, 0.8); ctx.fill()
    circle(ctx, 990, 405, 7, (0.2, 0.6, 1) if ac_on else (1, 0.2, 0.2))
    if ac_on:
        ctx.set_source_rgba(0.6, 0.85, 1, 0.5); ctx.set_line_width(5)
        for k in range(5):
            y = 520 + ((t * 120 + k * 40) % 200)
            ctx.move_to(680 + k * 60, y); ctx.curve_to(700 + k * 60, y + 20, 660 + k * 60, y + 40, 680 + k * 60, y + 60); ctx.stroke()
    # heat: orange tint + dunes rising
    if heat > 0:
        tint(ctx, (1, 0.45, 0.1), 0.35 * heat)

def clock_hands(ctx, t, hrs=2.0, spin=0.0):
    a1 = (hrs / 12) * 2 * math.pi + spin * t * 0.4; a2 = (hrs % 1) * 2 * math.pi + spin * t * 5
    ctx.set_source_rgb(0.15, 0.1, 0.1); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(9); ctx.move_to(540, 470); ctx.line_to(540 + 35 * math.sin(a1), 470 - 35 * math.cos(a1)); ctx.stroke()
    ctx.set_line_width(5); ctx.move_to(540, 470); ctx.line_to(540 + 55 * math.sin(a2), 470 - 55 * math.cos(a2)); ctx.stroke()

def bed(ctx, x=80, y=1050, w=920, blanket=(0.55, 0.25, 0.3)):
    ctx.rectangle(x, y - 160, 40, 420); ctx.set_source_rgb(0.4, 0.26, 0.16); ctx.fill()   # headboard
    ctx.rectangle(x, y, w, 170); ctx.set_source(lgrad(0, y, 0, y + 170, (0.92, 0.9, 0.86))); ctx.fill()
    ctx.rectangle(x, y + 170, w, 90); ctx.set_source_rgb(0.42, 0.28, 0.18); ctx.fill()
    return blanket

def blanket(ctx, x0, x1, y, col=(0.55, 0.25, 0.3), h=150):
    ctx.move_to(x0, y + 30); ctx.curve_to(x0 + 100, y - 30, x1 - 200, y - 40, x1, y)
    ctx.line_to(x1, y + h); ctx.line_to(x0, y + h); ctx.close_path()
    ctx.set_source(lgrad(0, y - 40, 0, y + h, col, 1.15, 0.8)); ctx.fill()

def pillow(ctx, x, y):
    ctx.set_source(rgrad(x, y, 120, (0.97, 0.97, 0.95))); ell(ctx, x, y, 120, 55); ctx.fill()

def zzz(ctx, x, y, t):
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1
        text(ctx, "z", x + 40 * k + ph * 60, y - ph * 160, 50 + 30 * k, rgb=(1, 1, 1), alpha=1 - ph)

def dunes(ctx, t, rise):
    if rise <= 0: return
    for layer, (col, amp, sp) in enumerate([((0.85, 0.62, 0.32), 60, 0.3), ((0.93, 0.72, 0.4), 45, 0.5)]):
        base = H - rise * (500 - layer * 150)
        ctx.move_to(0, H)
        for x in range(0, W + 40, 40):
            ctx.line_to(x, base + amp * math.sin(x / 170 + t * sp + layer))
        ctx.line_to(W, H); ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()

def camel(ctx, x, y, s=1.0, t=0.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_source_rgb(0.35, 0.22, 0.12)
    ell(ctx, 0, 0, 120, 55); ctx.fill(); ell(ctx, -40, -50, 45, 40); ctx.fill(); ell(ctx, 40, -45, 40, 35); ctx.fill()
    ctx.set_line_width(28); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(100, -10); ctx.line_to(150, -110); ctx.stroke(); ell(ctx, 170, -120, 35, 20); ctx.fill()
    ctx.set_line_width(18)
    for k, lx in enumerate((-80, -40, 50, 90)):
        sw = 20 * math.sin(t * 6 + k * 1.6)
        ctx.move_to(lx, 30); ctx.line_to(lx + sw, 150); ctx.stroke()
    ctx.restore()

def thermometer(ctx, x, y, level, label=None):
    ctx.set_source_rgb(0.95, 0.95, 0.95); ctx.rectangle(x - 22, y - 260, 44, 260); ctx.fill(); circle(ctx, x, y + 10, 40, (0.95, 0.95, 0.95))
    circle(ctx, x, y + 10, 30, (0.9, 0.1, 0.1)); ctx.set_source_rgb(0.9, 0.1, 0.1)
    ctx.rectangle(x - 12, y - 250 * level, 24, 250 * level + 10); ctx.fill()
    if label: outlined(ctx, label, x + 50, y - 230 * level, 70, (1, 0.3, 0.2))

def remote(ctx, x, y, ang=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
    ctx.rectangle(-18, -70, 36, 110); ctx.set_source_rgb(0.92, 0.92, 0.94); ctx.fill()
    circle(ctx, 0, -50, 9, (0.9, 0.15, 0.15)); ctx.restore()

def chai(ctx, x, y):
    ctx.move_to(x - 30, y - 40); ctx.line_to(x + 30, y - 40); ctx.line_to(x + 22, y + 30); ctx.line_to(x - 22, y + 30); ctx.close_path()
    ctx.set_source_rgba(0.9, 0.95, 1, 0.8); ctx.fill()
    ctx.rectangle(x - 26, y - 25, 52, 52); ctx.set_source_rgb(0.75, 0.5, 0.28); ctx.fill()
    for k in range(3):
        ctx.set_source_rgba(1, 1, 1, 0.4); ctx.set_line_width(4)
        ctx.move_to(x - 15 + k * 15, y - 50); ctx.curve_to(x - 5 + k * 15, y - 80, x - 25 + k * 15, y - 100, x - 15 + k * 15, y - 130); ctx.stroke()

def bubble(ctx, x, y, s, size=56, col=(1, 1, 1)):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    w = ctx.text_extents(s)[4] + 60; h = size + 50
    ctx.set_source_rgb(*col)
    ctx.new_path(); ctx.arc(x - w / 2 + 30, y - h / 2 + 30, 30, math.pi, 1.5 * math.pi); ctx.arc(x + w / 2 - 30, y - h / 2 + 30, 30, 1.5 * math.pi, 2 * math.pi)
    ctx.arc(x + w / 2 - 30, y + h / 2 - 30, 30, 0, 0.5 * math.pi); ctx.line_to(x + 20, y + h / 2); ctx.line_to(x - 10, y + h / 2 + 40)
    ctx.line_to(x - 10, y + h / 2); ctx.arc(x - w / 2 + 30, y + h / 2 - 30, 30, 0.5 * math.pi, math.pi); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(0.1, 0.1, 0.1); ctx.move_to(x - w / 2 + 30, y + size * 0.35); ctx.show_text(s)

def rays(ctx, x, y, t, col=(1, 0.9, 0.4), a=0.5):
    for k in range(14):
        ang = k / 14 * 2 * math.pi + t * 0.5
        ctx.move_to(x, y); ctx.line_to(x + 1400 * math.cos(ang - 0.08), y + 1400 * math.sin(ang - 0.08))
        ctx.line_to(x + 1400 * math.cos(ang + 0.08), y + 1400 * math.sin(ang + 0.08)); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill()

def saree_stack(ctx, x, y, n, w=260, h=22, seed=0):
    rng = random.Random(seed)
    for k in range(n):
        c = hsv(rng.random(), 0.75, 0.9)
        ctx.rectangle(x - w / 2 + rng.uniform(-10, 10), y - (k + 1) * h, w, h - 2); ctx.set_source(lgrad(0, 0, 0, 1, c)); ctx.set_source_rgb(*c); ctx.fill()
        ctx.set_source_rgb(0.95, 0.75, 0.2); ctx.rectangle(x - w / 2 + rng.uniform(-10, 10), y - (k + 1) * h + h - 7, w, 4); ctx.fill()

def shop(ctx):
    wall(ctx, (0.95, 0.85, 0.65), (0.85, 0.7, 0.5), 1350, (0.55, 0.35, 0.22))
    for row in range(4):
        ctx.rectangle(40, 300 + row * 230, 1000, 16); ctx.set_source_rgb(0.45, 0.28, 0.15); ctx.fill()
        for col in range(5):
            saree_stack(ctx, 140 + col * 200, 300 + row * 230, 8, 170, 24, seed=row * 7 + col)
    ctx.rectangle(0, 300, W, 1); ctx.set_source_rgba(0, 0, 0, 0); ctx.fill()

def counter(ctx, y=1250):
    ctx.rectangle(0, y, W, 420); ctx.set_source(lgrad(0, y, 0, y + 420, (0.55, 0.33, 0.18))); ctx.fill()
    ctx.rectangle(0, y, W, 30); ctx.set_source_rgb(0.68, 0.45, 0.27); ctx.fill()

def kitchen(ctx):
    wall(ctx, (0.93, 0.88, 0.75), (0.85, 0.78, 0.62), 1300, (0.6, 0.45, 0.3))
    for i in range(12):
        for j in range(5):
            ctx.rectangle(i * 92 + 4, 380 + j * 92, 86, 86); ctx.set_source_rgba(1, 1, 1, 0.25); ctx.fill()
    ctx.rectangle(0, 330, W, 22); ctx.set_source_rgb(0.5, 0.33, 0.2); ctx.fill()   # shelf
    for k, x in enumerate((130, 540, 950)):   # pots with steam on the shelf
        ctx.set_source(lgrad(0, 250, 0, 330, (0.72, 0.72, 0.75))); ell(ctx, x, 300, 70, 40); ctx.fill()
        ctx.rectangle(x - 70, 290, 140, 40); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(6)
        ctx.move_to(x - 20, 250); ctx.curve_to(x, 200, x - 40, 170, x - 10, 120); ctx.stroke()

def table(ctx, y=1330):
    ctx.rectangle(-20, y, W + 40, 80); ctx.set_source(lgrad(0, y, 0, y + 80, (0.5, 0.3, 0.17))); ctx.fill()
    ctx.rectangle(-20, y + 80, W + 40, 600); ctx.set_source_rgb(0.32, 0.2, 0.12); ctx.fill()

def plate(ctx, x, y, food=0.0, t=0.0):
    ctx.set_source(rgrad(x, y, 190, (0.2, 0.55, 0.2))); ell(ctx, x, y, 190, 50); ctx.fill()   # banana-leaf green plate
    if food > 0:
        h = 60 + 600 * food
        ctx.move_to(x - 160 - 60 * food, y)
        ctx.curve_to(x - 120, y - h * 0.9, x - 40, y - h, x, y - h)
        ctx.curve_to(x + 40, y - h, x + 120, y - h * 0.9, x + 160 + 60 * food, y); ctx.close_path()
        ctx.set_source(rgrad(x, y - h * 0.6, h, (0.97, 0.95, 0.88))); ctx.fill()
        ctx.set_source_rgba(0.85, 0.5, 0.1, 0.8)
        for k in range(int(6 + 20 * food)):
            rng = random.Random(k)
            ell(ctx, x + rng.uniform(-120, 120) * (0.6 + food), y - rng.uniform(10, h * 0.8), 18, 10); ctx.fill()

def ladle(ctx, x, y, ang=0.6):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
    ctx.set_source_rgb(0.55, 0.55, 0.58); ctx.set_line_width(12); ctx.move_to(0, 0); ctx.line_to(0, -170); ctx.stroke()
    ell(ctx, 0, -190, 42, 30); ctx.fill(); ctx.restore()

def lab(ctx):
    wall(ctx, (0.78, 0.83, 0.86), (0.66, 0.72, 0.76), 1400, (0.5, 0.52, 0.55))
    ctx.rectangle(110, 360, 860, 560); ctx.set_source_rgb(0.12, 0.25, 0.18); ctx.fill()
    ctx.rectangle(110, 360, 860, 560); ctx.set_source_rgb(0.45, 0.3, 0.15); ctx.set_line_width(18); ctx.stroke()
    for k, (s, y) in enumerate([("E = mc²", 450), ("∫ amma dx = ?", 560), ("charger in drawer?", 670), ("AMMA = ???", 820)]):
        text(ctx, s, 540, y, 64 if k < 3 else 96, rgb=(0.95, 0.95, 0.9), shadow=False)

def stage(ctx, t):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.55, 0.05, 0.1); g.add_color_stop_rgb(1, 0.3, 0.02, 0.05)
    ctx.set_source(g); ctx.paint()
    for k in range(9):
        x = 60 + k * 120
        for j in range(14):
            circle(ctx, x + 6 * math.sin(j + t), 80 + j * 52, 22, (1, 0.6 + 0.2 * (j % 2), 0.05))
    wall(ctx, (0.55, 0.05, 0.1), (0.4, 0.03, 0.08), 1450, (0.75, 0.55, 0.2))

def soul(ctx, p, x, y, s, t):
    ctx.push_group(); person(ctx, p, x, y, s, t); ctx.pop_group_to_source(); ctx.paint_with_alpha(0.4)

# ------------------------------------------------------------------ reel base
class Toon(Reel):
    pad = "comedy"
    duration = 90
    zoom = 1.22
    lines = []   # (speaker, text, [sfx], extra_hold_seconds)
    outro = ""

    def setup(self):
        self.T = []; self.env = []; self.voice_clips = []; self.cues = []; t = 0.35
        ml = getattr(self, "ml_lines", None)
        for li_, (spk, txt, sfx, hold) in enumerate(self.lines):
            if ml:
                import ml_voice
                a = ml_voice.tts(ml[li_], "female" if spk in ("amma", "ammachi") else "male")
            else:
                vname, spd = VOICES[spk]
                a = V.tts(txt.replace("*", ""), vname, spd)
            a = V.norm(V.reverb(a, 0.5, 0.05), 0.85 if spk == "n" else 0.9)
            d = len(a) / SR
            self.voice_clips.append((t, a))
            hop = SR // FPS
            rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
            self.env.append(np.clip(rms / (rms.max() + 1e-6) * 1.4, 0, 1))
            words = txt.split(); chunks, cur = [], []
            for w in words:
                cur.append(w)
                if len(cur) == 3 or w.rstrip("*")[-1:] in ",.?!:": chunks.append(cur); cur = []
            if cur: chunks.append(cur)
            total = sum(len(w) + 1 for w in words); acc = 0
            for c in chunks:
                n = sum(len(w) + 1 for w in c)
                self.cues.append(dict(a=t + d * acc / total, b=t + d * (acc + n) / total + 0.05, words=c, spk=spk)); acc += n
            for s in sfx:
                f = {"boing": 300, "ding": 1320, "whoosh": 1, "scratch": 1, "boom": 50, "knock": 90}[s]
                self.note(t + (0.0 if s in ("whoosh", "scratch") else d * 0.85), f, 0.75, s)
            self.T.append((t, d, d + 0.35 + hold, spk))
            t += d + 0.35 + hold
        self.story_end = t
        self.extra_setup()

    def extra_setup(self): pass

    def line(self, t):
        for i, (a, d, full, spk) in enumerate(self.T):
            if a <= t < a + full: return i, t - a, d
        return len(self.T) - 1, t - self.T[-1][0], self.T[-1][1]

    def talking(self, spk, t):
        for i, (a, d, full, s) in enumerate(self.T):
            if s == spk and a <= t < a + d:
                k = int((t - a) * FPS); e = self.env[i]
                return float(e[min(k, len(e) - 1)])
        return 0.0

    def cam(self, ctx, t, zoom=1.0, cx=W / 2, cy=H / 2, shake=0.0):
        ctx.translate(W / 2 + (random.uniform(-shake, shake) if shake else 0), H / 2 + (random.uniform(-shake, shake) if shake else 0))
        ctx.scale(zoom, zoom); ctx.translate(-cx, -cy)

    def frame(self, ctx, i, t):
        li, lt, d = self.line(t)
        ctx.save()
        ctx.translate(W / 2, H / 2); ctx.scale(self.zoom, self.zoom); ctx.translate(-W / 2, -880)
        self.scene(ctx, t, li, lt, d); ctx.restore()
        # cut flash on new line
        if lt < 0.1 and t > 0.5: fade(ctx, 0.35 * (1 - lt / 0.1), (1, 1, 1))
        vignette(ctx, 0.35)
        active = [c for c in self.cues if c["a"] <= t < c["b"]][-1:]
        for c in active:
            if True:
                s = " ".join(w.strip("*") for w in c["words"])
                size = 86
                ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
                while ctx.text_extents(s)[4] > 960: size -= 4; ctx.set_font_size(size)
                k = 1 + 0.14 * max(0, 1 - (t - c["a"]) / 0.1)
                ctx.save(); ctx.translate(W / 2, 1620); ctx.scale(k, k)
                x = -ctx.text_extents(s)[4] / 2
                for w in c["words"]:
                    col = YELLOW if w.startswith("*") else ((0.6, 0.95, 1) if c["spk"] != "n" else (1, 1, 1))
                    ww = w.strip("*"); outlined(ctx, ww, x, 0, size, col); x += ctx.text_extents(ww + " ")[4]
                ctx.restore()
        if t > self.story_end:
            if self.end_t is None: self.end_t = t + 0.2
            a = min(1, (t - self.story_end) * 3)
            fade(ctx, 0.6 * a, (0, 0, 0))
            sz = 88; ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(sz)
            rows, cur = [], ""
            for w in self.outro.split():
                tt = (cur + " " + w).strip()
                if ctx.text_extents(tt)[4] > 940 and cur: rows.append(cur); cur = w
                else: cur = tt
            rows.append(cur)
            for k, r in enumerate(rows):
                ctx.set_font_size(sz); outlined(ctx, r, W / 2 - ctx.text_extents(r)[4] / 2, 900 + k * 105, sz, YELLOW, a)
            text(ctx, "@chat.decidestv", W / 2, 920 + len(rows) * 105, 44, rgb=(0.85, 0.85, 0.9), alpha=a, weight="normal")

    def overlay(self, ctx, t): pass


# ------------------------------------------------------------------ 1. Gulf dad and the AC
DAD = dict(hair="dad", mustache=True, outfit="vest", belly=0.8, legs=True, lower="lungi", lower_col=(0.25, 0.4, 0.55), skin=SKIN["med"])
SON = dict(hair="short", outfit="tshirt", cloth=(0.85, 0.3, 0.25), skin=SKIN["light"])

class T1GulfDad(Toon):
    name = "t1_gulf_dad_ac"
    outro = "Tag the dad who does this"
    lines = [("n", "It's 2 AM. The whole house is asleep.", [], 0.2),
             ("n", "Except *one* *man.*", ["ding"], 0.3),
             ("n", "Your dad. He can hear a sound nobody else can hear.", ["whoosh"], 0.0),
             ("n", "The sound of the *electricity* *meter.*", ["scratch"], 0.3),
             ("n", "*Click.* AC off. Mission complete.", ["ding"], 0.4),
             ("n", "Now your room slowly becomes the *Empty* *Quarter.*", ["whoosh"], 0.6),
             ("n", "3 AM. You wake up. Sweating. Confused. *Betrayed.*", ["scratch"], 0.5),
             ("dad", "It was too *cold,* no?", [], 0.4),
             ("n", "It was *41* *degrees.*", ["boing"], 0.9)]

    def scene(self, ctx, t, li, lt, d):
        if li in (0, 1):
            z = 1.0 if li == 0 else 1.0 + 1.3 * ease(lt / 0.5)
            self.cam(ctx, t, z, 300 if li == 1 else W / 2, 960 if li == 1 else H / 2)
            bedroom(ctx, t); clock_hands(ctx, t, 2.0); bed(ctx); pillow(ctx, 260, 1000)
            awake = li == 1 and lt > 0.35
            p = default(DAD, eye_open=1.8 if awake else 0.0, brow=1.3 if awake else 0, pupil=(0.6, 0) if awake else (0, 0),
                        mouth_open=0.0, smile=-0.2 if awake else 0.2, lean=-90, legs=False)
            person(ctx, p, 290, 960, 0.9, t)
            blanket(ctx, 360, 1000, 980, (0.45, 0.3, 0.55))
            if not awake: zzz(ctx, 360, 860, t)
        elif li == 2:
            self.cam(ctx, t, 1.25, W / 2, 1000)
            bedroom(ctx, t); clock_hands(ctx, t, 2.02); bed(ctx); pillow(ctx, 260, 1000)
            p = default(DAD, legs=False, eye_squint=0.8, pupil=(0.9, -0.3), brow=0.3, brow_angry=0.6, smile=-0.3,
                        armR=(165, 70), tilt=-12)
            person(ctx, p, 470, 760, 1.0, t)
            blanket(ctx, 200, 1000, 1080, (0.45, 0.3, 0.55))
            for k in range(3):   # sound waves arriving
                r = 60 + ((t * 200 + k * 70) % 220)
                ctx.new_path(); ctx.arc(900, 600, r, math.pi * 0.7, math.pi * 1.3)
                ctx.set_source_rgba(1, 1, 0.6, 1 - r / 280); ctx.set_line_width(8); ctx.stroke()
        elif li == 3:
            sh = 6 if lt > 0.6 else 0
            self.cam(ctx, t, 1.0, shake=sh)
            wall(ctx, (0.55, 0.55, 0.5), (0.45, 0.45, 0.4), 1500, (0.4, 0.4, 0.38))
            ctx.rectangle(240, 330, 600, 700); ctx.set_source(lgrad(0, 330, 0, 1030, (0.85, 0.87, 0.9))); ctx.fill()
            ctx.rectangle(300, 420, 480, 170); ctx.set_source_rgb(0.1, 0.12, 0.1); ctx.fill()
            val = 1234.5 + (t - self.T[3][0]) ** 2 * 900
            text(ctx, f"{val:08.1f}", 540, 540, 92, rgb=(0.3, 1, 0.4), shadow=False)
            text(ctx, "kWh", 540, 650, 44, rgb=(0.2, 0.2, 0.2), shadow=False)
            ctx.new_path(); ctx.arc(540, 850, 120, 0, 2 * math.pi); ctx.set_source_rgb(0.95, 0.95, 0.95); ctx.fill()
            ang = t * 25; ctx.set_source_rgb(0.9, 0.1, 0.1); ctx.set_line_width(12)
            ctx.move_to(540, 850); ctx.line_to(540 + 100 * math.cos(ang), 850 + 100 * math.sin(ang)); ctx.stroke()
            for k in range(10):   # money flying away
                ph = (lt * 0.9 + k * 0.1) % 1
                x = 540 + (k - 5) * 90 + 300 * ph * ((-1) ** k); y = 700 - ph * 700
                ctx.save(); ctx.translate(x, y); ctx.rotate(ph * 6 + k)
                ctx.rectangle(-60, -30, 120, 60); ctx.set_source_rgb(0.45, 0.75, 0.45); ctx.fill()
                text(ctx, "OMR", 0, 12, 30, rgb=(0.1, 0.35, 0.1), shadow=False); ctx.restore()
            p = default(DAD, legs=False, eye_open=1.7, brow=1.4, mouth_open=0.9, smile=-0.6, sweat=1.0, armL=(150, 30), armR=(150, 30))
            person(ctx, p, 540, 1290, 0.85, t)
        elif li == 4:
            self.cam(ctx, t, 1.0)
            off = lt > d * 0.25
            bedroom(ctx, t, ac_on=not off); clock_hands(ctx, t, 2.05)
            x = 150 + min(1, lt / (d * 0.25)) * 330
            hop = abs(math.sin(lt * 9)) * 30 if not off else 0
            p = default(DAD, eye_squint=0.5 if not off else 0, pupil=(0.8, -0.4), smile=0.5 if off else 0.0, brow_angry=0.4 if not off else 0,
                        armR=(150, 20), armL=(40, 60) if not off else (150, 140), walk=lt * 9, lean=-6 if not off else 0,
                        sunglasses=lt > d * 0.6)
            h = person(ctx, p, x, 640 - hop, 0.95, t)
            remote(ctx, h[1][0], h[1][1] - 40, 0.3)
            if not off:
                for k in range(3):
                    text(ctx, "tiptoe", x - 220, 1400 - k * 70 + 20 * math.sin(t * 8 + k), 34, rgb=(1, 1, 1), alpha=0.6)
            if off and lt < d * 0.45:
                ctx.set_source_rgba(1, 0.3, 0.3, 0.9); ctx.set_line_width(10); ctx.new_path(); ctx.arc(830, 450, 120 * (lt - d * 0.25) * 6, 0, 2 * math.pi); ctx.stroke()
        elif li == 5:
            prog = ease(lt / (d + 0.6))
            self.cam(ctx, t, 1.0 + 0.1 * prog)
            bedroom(ctx, t, heat=prog, ac_on=False); clock_hands(ctx, t, 2.4, spin=1); bed(ctx); pillow(ctx, 260, 1000)
            thermometer(ctx, 230, 1250, 0.3 + 0.7 * prog, f"{int(24 + 17 * prog)}°C")
            camel(ctx, -300 + prog * 1700, 830, 0.9, t)
            p = default(SON, eye_open=0.0, sweat=prog, smile=-0.3 * prog, lean=-90, legs=False)
            person(ctx, p, 290, 960, 0.9, t)
            blanket(ctx, 360, 1000, 980, (0.25, 0.45, 0.7))
            dunes(ctx, t, prog * 0.9)
        elif li == 6:
            beats = [0.0, 0.28, 0.5, 0.72]
            stage_ = sum(lt > b * d for b in beats)
            z = 1.0 + 0.25 * stage_ + (0.6 if stage_ >= 4 else 0)
            self.cam(ctx, t, z, W / 2, 700, shake=10 if stage_ >= 4 else 0)
            bedroom(ctx, t, heat=1.0, ac_on=False); dunes(ctx, t, 0.4)
            p = default(SON, legs=False, eye_open=1.7 if stage_ in (2, 3) else (0.6 if stage_ >= 4 else 1.0), sweat=1.0,
                        pupil=((math.sin(t * 20) * 0.6) if stage_ == 3 else 0, 0), brow=1.2 if stage_ in (2, 3) else 0,
                        brow_angry=1.4 if stage_ >= 4 else 0, smile=-0.8, tears=0.5 if stage_ >= 4 else 0,
                        mouth_open=0.4 if stage_ == 2 else 0, armL=(20, 10), armR=(20, 10))
            person(ctx, p, 540, 720, 1.25, t)
            ctx.set_source_rgba(0.5, 0.75, 1, 0.7); ctx.rectangle(0, 1250 - 200 * min(1, lt / d), W, 900); ctx.fill()   # sweat flood
            if stage_ >= 4: tint(ctx, (0.8, 0, 0), 0.25)
        elif li == 7:
            self.cam(ctx, t, 1.15, W / 2, 900)
            bedroom(ctx, t, night=0, ac_on=False); table(ctx, 1330)
            p = default(DAD, legs=False, smile=0.9, eye_squint=0.4, mouth_open=self.talking("dad", t), armR=(70, 100), tilt=6, brow=0.4)
            h = person(ctx, p, 540, 700, 1.05, t)
            chai(ctx, h[1][0] + 10, h[1][1] - 30)
        else:
            self.cam(ctx, t, 1.0 + 0.15 * ease(lt / 0.4), W / 2, 800)
            bedroom(ctx, t, night=0, heat=0.6, ac_on=False)
            circle(ctx, 880, 330, 150 + 10 * math.sin(t * 5), (1, 0.8, 0.2))
            p = default(SON, legs=False, eye_open=0.45, smile=-0.1, sweat=0.6, brow=-0.2,
                        eye_squint=0.3 * (1 if int(t * 6) % 3 == 0 else 0))
            person(ctx, p, 540, 760, 1.15, t)
            k = pop(lt / 0.3)
            ctx.save(); ctx.translate(540, 1170); ctx.scale(k, k); outlined(ctx, "41°C", -230, 0, 200, (1, 0.35, 0.2)); ctx.restore()


# ------------------------------------------------------------------ 2. Amma finds it in 2 seconds
AMMA = dict(hair="bun", outfit="nightie", cloth=(0.85, 0.45, 0.55), cloth2=(1, 1, 0.9), bindi=True, earrings=True,
            legs=True, lower="dress", skin=SKIN["med"])

def messy_room(ctx, t):
    wall(ctx, (0.6, 0.7, 0.85), (0.5, 0.58, 0.72), 1350, (0.5, 0.38, 0.28))
    ctx.rectangle(700, 700, 300, 650); ctx.set_source(lgrad(700, 0, 1000, 0, (0.55, 0.38, 0.22))); ctx.fill()   # wardrobe
    for k in range(3):
        ctx.rectangle(720, 740 + k * 200, 260, 170); ctx.set_source_rgb(0.48, 0.32, 0.18); ctx.fill()
        circle(ctx, 950, 825 + k * 200, 10, (0.85, 0.7, 0.3))

class T2AmmaFinds(Toon):
    name = "t2_amma_finds_it"
    outro = "Tag someone whose amma does this"
    lines = [("n", "You have been searching for your charger for *20* *minutes.*", ["whoosh"], 0.2),
             ("n", "Under the bed. Inside the bag. Inside your *soul.*", ["boing"], 0.4),
             ("n", "Then you make a *fatal* mistake. You shout:", [], 0.0),
             ("son", "Amma, have you seen my charger?", [], 0.3),
             ("amma", "If *I* come there and *find* it...", ["scratch"], 0.6),
             ("n", "And she *comes.*", ["boom"], 1.0),
             ("n", "*Two* *seconds.* Exactly where you looked. *Three* *times.*", ["ding"], 0.5),
             ("n", "Scientists still *can't* *explain* it.", ["boing"], 0.4),
             ("n", "And you will hear about it until your *wedding.*", [], 0.9)]

    def extra_setup(self):
        rng = random.Random(3)
        self.clothes = [(rng.uniform(0, 1), rng.uniform(-1, 1), rng.random()) for _ in range(14)]
        for k in range(4): self.note(self.T[5][0] + 0.2 + k * 0.45, 45, 0.9, "boom")
        for f in (523.25, 659.25, 783.99, 1046.5): self.note(self.T[6][0] + 0.3, f, 0.5, "bell")

    def scene(self, ctx, t, li, lt, d):
        if li == 0:
            self.cam(ctx, t); messy_room(ctx, t)
            circle(ctx, 540, 470, 70, (0.95, 0.95, 0.92)); clock_hands(ctx, t, 4.0, spin=6)
            p = default(SON, legs=False, eye_open=1.4, brow=0.8, smile=-0.5, sweat=0.6,
                        armL=(120 + 40 * math.sin(t * 12), 30), armR=(120 + 40 * math.cos(t * 12), 30), lean=6 * math.sin(t * 6))
            person(ctx, p, 400, 760, 1.0, t)
            for k, (ph, dx, c) in enumerate(self.clothes):   # clothes flying
                q = (lt * 0.8 + ph) % 1
                x = 400 + dx * 700 * q; y = 900 - 900 * q + 1200 * q * q
                ctx.save(); ctx.translate(x, y); ctx.rotate(q * 8 + k)
                ctx.rectangle(-50, -35, 100, 70); ctx.set_source_rgb(*hsv(c, 0.6, 0.9)); ctx.fill(); ctx.restore()
        elif li == 1:
            part = min(2, int(lt / (d / 3)))
            self.cam(ctx, t); messy_room(ctx, t)
            if part == 0:   # legs sticking out from under the bed
                bed(ctx, 60, 1150, 960, (0.3, 0.3, 0.6))
                for k in range(2):
                    kick = 40 * math.sin(t * 14 + k * 3)
                    ctx.set_source_rgb(*SKIN["light"]); ctx.set_line_width(46); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    ctx.move_to(650, 1330 + k * 55); ctx.line_to(980, 1300 + k * 70 + kick); ctx.stroke()
                    ctx.set_source_rgb(0.95, 0.95, 0.95); ell(ctx, 1000, 1300 + k * 70 + kick, 40, 26); ctx.fill()
            elif part == 1:  # head inside a backpack
                p = default(SON, legs=False, armL=(30, 40), armR=(30, 40), lean=25)
                person(ctx, p, 540, 760, 1.0, t)
                ctx.set_source(lgrad(400, 0, 700, 0, (0.2, 0.45, 0.3))); ell(ctx, 520, 700, 150, 170); ctx.fill()
                ctx.set_source_rgb(0.15, 0.3, 0.2); ctx.rectangle(420, 760, 200, 20); ctx.fill()
            else:            # soul leaves body to search
                p = default(SON, legs=False, eye_open=0.0, smile=-0.2, armL=(5, 5), armR=(5, 5))
                person(ctx, p, 540, 820, 1.0, t)
                sp = default(SON, legs=False, eye_open=1.3, pupil=(math.sin(t * 4), 0), armR=(140, 20))
                soul(ctx, sp, 540 + 120 * math.sin(t * 2), 480 - 120 * ease((lt - 2 * d / 3) / (d / 3)), 0.9, t)
        elif li in (2, 3):
            self.cam(ctx, t, 1.1, W / 2, 850); messy_room(ctx, t)
            yell = self.talking("son", t)
            p = default(SON, legs=False, mouth_open=yell * 1.3, eye_open=1.2, brow=0.9, armL=(135, 25), armR=(135, 25), tilt=-8, lean=-4)
            person(ctx, p, 540, 760, 1.05, t)
            if li == 3:
                for k in range(3):
                    r = 120 + ((t * 300 + k * 80) % 300)
                    ctx.new_path(); ctx.arc(540, 820, r, -0.5, 0.5); ctx.set_source_rgba(1, 1, 1, 1 - r / 420); ctx.set_line_width(10); ctx.stroke()
        elif li == 4:
            flash = (int(lt * 10) % 7 == 0 and lt > 0.5)
            self.cam(ctx, t, 1.0 + 0.2 * ease(lt / d), W / 2, 800, shake=4)
            wall(ctx, (0.25, 0.05, 0.05), (0.15, 0.02, 0.02), 1350, (0.2, 0.12, 0.1))
            rays(ctx, 540, 600, t, (1, 0.1, 0.05), 0.25)
            ctx.rectangle(270, 250, 540, 1100); ctx.set_source_rgb(0.08, 0.04, 0.04); ctx.fill()   # doorway
            p = default(AMMA, eye_squint=0.8, brow_angry=1.4, smile=-0.4, mouth_open=self.talking("amma", t),
                        armL=(40, 90), armR=(40, 90))
            person(ctx, p, 540, 560, 1.0, t)
            if flash: tint(ctx, (1, 1, 1), 0.5)
        elif li == 5:
            prog = lt / (d + 1.0)
            z = 0.55 + 0.9 * prog
            self.cam(ctx, t, 1.0); messy_room(ctx, t)
            sp = default(SON, legs=False, eye_open=1.6, brow=1.3, smile=-0.8, sweat=1.0, mouth_open=0.3)
            person(ctx, sp, 200 + random.uniform(-6, 6), 900, 0.8, t)
            p = default(AMMA, eye_squint=0.6, brow_angry=1.0, smile=-0.2, walk=prog * 9, armL=(15 + 10 * math.sin(prog * 9), 10), armR=(15 - 10 * math.sin(prog * 9), 10))
            ctx.save(); ctx.translate(640, 1500); ctx.scale(z, z); person(ctx, p, 0, -900, 1.0, t); ctx.restore()
            ctx.set_source_rgba(1, 1, 1, 0.25); ctx.set_line_width(6)
            for k in range(12):   # wind lines
                y = (k * 160 + t * 900) % H
                ctx.move_to(W, y); ctx.line_to(W - 300, y + 20); ctx.stroke()
        elif li == 6:
            self.cam(ctx, t, 1.05, W / 2, 900); messy_room(ctx, t)
            up = ease((lt - 0.3) / 1.0)
            rays(ctx, 850, 1000 - 250 * up, t, (1, 0.9, 0.4), 0.35 * up)
            p = default(AMMA, smile=0.6, eye_squint=0.4, brow=0.2, armR=(95, 10), legs=False)
            person(ctx, p, 560, 640, 1.0, t)
            ctx.rectangle(720, 900, 260, 60); ctx.set_source_rgb(0.4, 0.26, 0.14); ctx.fill()   # drawer pulled out
            ctx.set_source_rgb(0.97, 0.97, 0.97); ctx.rectangle(820, 980 - 250 * up, 60, 90); ctx.fill()   # charger
            ctx.set_line_width(8); ctx.move_to(850, 1070 - 250 * up); ctx.curve_to(870, 1150 - 250 * up, 820, 1200, 850, 1300); ctx.stroke()
            for prong in (835, 865):
                ctx.rectangle(prong - 5, 950 - 250 * up, 10, 30); ctx.set_source_rgb(0.75, 0.75, 0.75); ctx.fill()
            sp = default(SON, legs=False, eye_open=1.8, brow=1.4, mouth_open=1.2, smile=-0.2)
            person(ctx, sp, 200, 1150, 0.75, t)
        elif li == 7:
            self.cam(ctx, t); lab(ctx)
            for k, x in enumerate((300, 780)):
                p = default(hair="uncle" if k else "dad", outfit="coat", cloth=(0.95, 0.95, 0.97), glasses=True, mustache=k == 0,
                            skin=SKIN["light"] if k else SKIN["dark"], hair_col=(0.5, 0.5, 0.5),
                            armR=(165, 110) if k == 0 else (15, 10), armL=(15, 10) if k == 0 else (165, 110),
                            tilt=10 * math.sin(t * 3 + k), pupil=(0, -1), brow=1.0, smile=-0.4)
                person(ctx, p, x, 1130, 0.9, t)
                outlined(ctx, "?", x + 60, 980 - 20 * math.sin(t * 4 + k), 110, YELLOW)
        else:
            self.cam(ctx, t, 1.0); stage(ctx, t)
            groom = default(SON, outfit="shirt", cloth=(0.98, 0.95, 0.85), legs=False, eye_open=0.6, smile=-0.3, brow=-0.3)
            h = person(ctx, groom, 360, 760, 1.0, t)
            for k in range(16):   # marigold garland
                a = math.pi * (0.1 + 0.8 * k / 15)
                circle(ctx, 360 + 120 * math.cos(a), 900 + 160 * math.sin(a), 18, (1, 0.55 + 0.25 * (k % 2), 0.05))
            p = default(AMMA, legs=False, cloth=(0.75, 0.1, 0.2), outfit="saree", cloth2=(0.95, 0.75, 0.2),
                        armR=(120, 120 + 20 * math.sin(t * 10)), eye_squint=0.4, brow_angry=0.6, mouth_open=0.4 + 0.3 * math.sin(t * 9))
            person(ctx, p, 760, 760, 0.95, t)
            bubble(ctx, 600, 430, "...and the CHARGER!", 44)


# ------------------------------------------------------------------ 3. Just 5 minutes
AMMA_SAREE = dict(hair="bun", outfit="saree", cloth=(0.15, 0.45, 0.6), cloth2=(0.95, 0.75, 0.2), bindi=True, earrings=True, skin=SKIN["med"])
UNCLE = dict(hair="uncle", mustache=True, outfit="shirt", cloth=(0.95, 0.9, 0.6), skin=SKIN["dark"])

class T3FiveMinutes(Toon):
    name = "t3_just_5_minutes"
    outro = "Tag the one who says just 5 minutes"
    lines = [("amma", "Just *five* *minutes.* I'll only look.", [], 0.4),
             ("n", "Minute one. She asks for something *simple.*", ["ding"], 0.2),
             ("n", "Minute forty. There are *200* *sarees* on the counter.", ["boing"], 0.4),
             ("n", "Your phone dies. You start a *new* *life* on that stool.", ["scratch"], 0.9),
             ("n", "Minute ninety. She compares two sarees. They are the *same* *saree.*", ["boing"], 0.6),
             ("amma", "Nothing nice here. Let's go to the *next* *shop.*", ["scratch"], 0.6),
             ("n", "The next shop... is *next* *door.*", ["boing"], 1.0)]

    def timer(self, ctx, label):
        ctx.rectangle(160, 220, 290, 105); ctx.set_source_rgba(0, 0, 0, 0.65); ctx.fill()
        text(ctx, label, 305, 295, 58, rgb=(1, 0.3, 0.3), shadow=False)

    def scene(self, ctx, t, li, lt, d):
        if li == 0:
            self.cam(ctx, t, 1.05, W / 2, 900); shop(ctx)
            sp = default(SON, legs=False, eye_open=0.6, smile=-0.3, brow=-0.3)
            person(ctx, sp, 800, 860, 0.85, t)
            p = default(AMMA_SAREE, legs=False, smile=0.9, eye_squint=0.3, mouth_open=self.talking("amma", t), armR=(120, 100 + 15 * math.sin(t * 6)))
            person(ctx, p, 420, 760, 1.05, t)
            self.timer(ctx, "00:05")
        elif li in (1, 2):
            self.cam(ctx, t); shop(ctx)
            n = 1 if li == 1 else int(1 + 60 * ease(lt / (d * 0.8)))
            u = default(UNCLE, legs=False, smile=0.9, mouth_open=0.3 if li == 1 else 0.0, armL=(80, 60), armR=(80, 60),
                        eye_open=1.0 if li == 1 else 1.5, sweat=0.0 if li == 1 else 1.0)
            uy = 820 if li == 1 else 820
            person(ctx, u, 700, uy, 0.95, t)
            counter(ctx, 1250)
            saree_stack(ctx, 700, 1250, n, 520, 26, seed=5)
            if li == 2 and n > 40:   # only uncle's waving hand visible over the pile
                ctx.set_source_rgb(*SKIN["dark"]); circle(ctx, 700 + 20 * math.sin(t * 10), 1250 - n * 26 - 30, 30, SKIN["dark"])
                k = pop((lt - d * 0.8) / 0.3)
                ctx.save(); ctx.translate(300, 500); ctx.scale(k, k); outlined(ctx, "200", -120, 0, 150, YELLOW); ctx.restore()
            self.timer(ctx, "01:00" if li == 1 else "40:00")
        elif li == 3:
            prog = ease(lt / (d + 0.9))
            self.cam(ctx, t, 1.1, W / 2, 900); shop(ctx)
            ctx.rectangle(420, 1150, 240, 30); ctx.set_source_rgb(0.4, 0.25, 0.15); ctx.fill()   # stool
            for lx in (440, 640): ctx.rectangle(lx - 10, 1180, 20, 200); ctx.fill()
            sp = default(SON, legs=False, eye_open=0.5, smile=-0.4, beard=prog, hair_col=(0.08, 0.06, 0.05),
                         armR=(60, 90), tilt=-5)
            h = person(ctx, sp, 540, 760, 1.0, t)
            batt = max(0, 1 - lt / 1.2)   # phone battery drains
            ctx.rectangle(h[1][0] - 35, h[1][1] - 70, 70, 120); ctx.set_source_rgb(0.1, 0.1, 0.1); ctx.fill()
            ctx.rectangle(h[1][0] - 25, h[1][1] - 60 + 100 * (1 - batt), 50, 100 * batt); ctx.set_source_rgb(1, 0.2, 0.2) if batt < 0.3 else ctx.set_source_rgb(0.3, 1, 0.4); ctx.fill()
            if prog > 0.55:   # bird's nest on head
                ctx.set_source_rgb(0.5, 0.35, 0.15); ell(ctx, 540, 650, 80, 30); ctx.fill()
                circle(ctx, 560, 610, 28, (0.3, 0.6, 0.9)); circle(ctx, 572, 602, 5, (0, 0, 0))
                ctx.move_to(585, 612); ctx.line_to(610, 616); ctx.line_to(585, 622); ctx.set_source_rgb(1, 0.7, 0.1); ctx.fill()
            self.timer(ctx, f"DAY {1 + int(prog * 3)}")
        elif li == 4:
            self.cam(ctx, t, 1.0 + 0.15 * ease(lt / d), W / 2, 850); shop(ctx)
            p = default(AMMA_SAREE, legs=False, eye_squint=0.6, brow_angry=0.5, pupil=(math.sin(t * 3), 0), smile=-0.1,
                        armL=(95, 0), armR=(95, 0))
            h = person(ctx, p, 540, 700, 1.0, t)
            for side in (-1, 1):
                hx, hy = h[side]
                ctx.rectangle(hx - 80, hy - 20, 160, 300); ctx.set_source(lgrad(hx - 80, 0, hx + 80, 0, (0.85, 0.1, 0.15))); ctx.fill()
                ctx.rectangle(hx - 80, hy + 240, 160, 22); ctx.set_source_rgb(0.95, 0.75, 0.2); ctx.fill()
            if lt > d * 0.6:
                for side in (-1, 1):
                    ctx.set_source_rgba(1, 0.9, 0.1, 1); ctx.set_line_width(8); ctx.new_path(); ctx.arc(h[side][0], h[side][1] + 120, 110, 0, 6.3); ctx.stroke()
                outlined(ctx, "0 differences", 230, 1400, 74, YELLOW)
            self.timer(ctx, "90:00")
        elif li == 5:
            self.cam(ctx, t); shop(ctx); counter(ctx, 1250)
            fall = ease((lt - d * 0.6) / 0.5)
            u = default(UNCLE, legs=False, eye_open=0.0 if fall > 0.3 else 1.6, smile=-0.6, lean=-80 * fall, armL=(60, 30), armR=(60, 30))
            person(ctx, u, 820 + 100 * fall, 800 + 300 * fall, 0.9, t)
            p = default(AMMA_SAREE, legs=False, smile=0.2, mouth_open=self.talking("amma", t), eye_squint=0.3, armR=(30, 20), armL=(110, 40))
            person(ctx, p, 330, 760, 1.0, t)
            self.timer(ctx, "91:00")
        else:
            pan = ease(lt / 1.0) * 900
            ctx.translate(-pan, 0)
            # current shop front then the next shop right beside it
            for k in range(2):
                x0 = k * 1000
                ctx.rectangle(x0, 0, 1000, H); ctx.set_source(lgrad(x0, 0, x0 + 1000, 0, (0.92, 0.85, 0.7) if k == 0 else (0.9, 0.78, 0.85))); ctx.fill()
                ctx.rectangle(x0 + 60, 250, 880, 180); ctx.set_source_rgb(0.6, 0.08, 0.12) if k else ctx.set_source_rgb(0.15, 0.35, 0.55); ctx.fill()
                text(ctx, "SAREE PALACE" if k else "SILK HOUSE", x0 + 500, 370, 90, rgb=(1, 0.85, 0.3))
                for col in range(4): saree_stack(ctx, x0 + 170 + col * 220, 1000, 14, 170, 26, seed=k * 10 + col)
            ctx.rectangle(0, 1350, 2100, 600); ctx.set_source_rgb(0.5, 0.45, 0.4); ctx.fill()
            sp = default(SON, legs=True, lower="lungi", lower_col=(0.2, 0.2, 0.25), tears=min(1, lt), smile=-0.9, eye_open=0.3,
                         brow=1.0, armL=(10, 5), armR=(10, 5), lean=4)
            person(ctx, sp, 700 + pan, 700, 0.75, t)
            p = default(AMMA_SAREE, legs=True, lower="dress", cloth2=(0.95, 0.75, 0.2), smile=0.8, walk=lt * 7, armR=(100, 40))
            person(ctx, p, 1100 + pan * 0.9, 700, 0.75, t)


# ------------------------------------------------------------------ 4. Never tell ammachi you're not hungry
AMMACHI = dict(hair="grey_bun", hair_col=(0.85, 0.85, 0.83), outfit="mundu", cloth=(0.97, 0.96, 0.9), cloth2=(0.88, 0.68, 0.18),
               glasses=True, wrinkles=True, skin=SKIN["dark"])
GRANDSON = dict(hair="short", outfit="tshirt", cloth=(0.3, 0.65, 0.4), skin=SKIN["med"])

class T4Ammachi(Toon):
    name = "t4_ammachi_not_hungry"
    outro = "Tag someone who can't say no to ammachi"
    lines = [("n", "Rule number one. Never say *I'm* *not* *hungry* to ammachi.", ["ding"], 0.3),
             ("n", "To her, it means: please give me *double.*", ["ding"], 0.4),
             ("n", "You finish one plate. She hears: he is *starving.*", ["whoosh"], 0.5),
             ("n", "You cover the plate with your hands. *Rookie* *mistake.*", [], 0.2),
             ("n", "She serves *around* your hands.", ["boing"], 0.6),
             ("son", "Enough! Enough!", [], 0.1),
             ("ammachi", "Just a *little,* mone.", [], 0.4),
             ("n", "A little is *one* *more* *kilo.*", ["boing"], 0.6),
             ("n", "And then... *payasam.*", ["boom"], 1.2)]

    def scene(self, ctx, t, li, lt, d):
        food = {0: 0.15, 1: 0.15, 2: 0.0, 3: 0.0, 4: 0.5, 5: 0.6, 6: 0.75, 7: 1.0}.get(li, 0)
        if li == 4: food = 0.05 + 0.5 * ease(lt / d)
        if li == 6: food = 0.6 + 0.15 * ease(lt / d)
        if li == 7: food = 0.75 + 0.35 * pop(lt / 0.5) - 0.1
        if li < 8:
            z = 1.0 if li not in (2, 7) else 1.08
            self.cam(ctx, t, z, W / 2, 1000); kitchen(ctx)
            am = default(AMMACHI, smile=0.8, eye_squint=0.3, armL=(30, 15), armR=(20, 10), mouth_open=self.talking("ammachi", t))
            if li == 1: am.update(eye_open=1.5, brow=1.0, smile=1.0)
            if li == 2: am.update(eye_open=1.7, brow=1.4, mouth_open=0.8, smile=-0.3, armR=(160, 150))
            if li == 3: am.update(eye_squint=0.8, smile=0.4, brow_angry=0.5)
            if li in (4, 6): am.update(armL=(30 + 20 * math.sin(t * 9), 25))
            h = person(ctx, am, 690, 690, 1.0, t)
            ladle(ctx, h[-1][0], h[-1][1], -2.84 + (0.3 * math.sin(t * 9) if li in (4, 6) else 0))
            if li in (4, 6):   # rice flying from the ladle onto the plate
                for k in range(6):
                    q = (t * 2.5 + k / 6) % 1
                    x = h[-1][0] - 60 - 160 * q; y = h[-1][1] + 160 - 120 * math.sin(q * math.pi) + 120 * q
                    circle(ctx, x, y, 16, (0.97, 0.95, 0.88))
            gs = default(GRANDSON, legs=False, smile=0.2, mouth_open=self.talking("son", t))
            if li in (3, 4, 5): gs.update(armL=(120, 100), armR=(120, 100), brow=0.8, eye_open=1.2, smile=-0.4)
            if li == 7: gs.update(eye_open=1.7, brow=1.5, mouth_open=1.0, sweat=1)
            person(ctx, gs, 270, 900, 0.9, t)
            table(ctx, 1330)
            plate(ctx, 380, 1340, food, t)
            if li in (3, 4, 5):   # grandson's hands over the plate
                for k in (-1, 1):
                    circle(ctx, 380 + k * 60, 1300 - 120 * food, 40, GRANDSON["skin"])
            if li == 0:
                k = pop(lt / 0.3)
                ctx.save(); ctx.translate(540, 330); ctx.scale(k, k); outlined(ctx, "RULE #1", -260, 0, 130, YELLOW); ctx.restore()
            if li == 1:
                ctx.rectangle(80, 230, 920, 330); ctx.set_source_rgba(1, 1, 1, 0.92); ctx.fill()
                text(ctx, "\"I'm not hungry\"", 540, 330, 60, rgb=(0.2, 0.2, 0.2), shadow=False)
                text(ctx, "↓ ammachi translation ↓", 540, 410, 40, rgb=(0.5, 0.5, 0.5), shadow=False, weight="normal")
                if lt > 0.8: text(ctx, "PLEASE GIVE ME DOUBLE", 540, 510, 70, rgb=(0.85, 0.1, 0.1), shadow=False)
            if li == 2 and lt > 0.6:   # thought bubble: skeleton-thin grandson
                for r, (x, y) in ((20, (700, 420)), (35, (640, 360))): circle(ctx, x, y, r, (1, 1, 1))
                ell(ctx, 420, 250, 260, 170); ctx.set_source_rgb(1, 1, 1); ctx.fill()
                thin = default(GRANDSON, legs=False, eye_open=0.6, smile=-0.6, belly=-0.7, skin=SKIN["med"], tears=0.3)
                ctx.save(); ctx.translate(420, 150); ctx.scale(0.55, 0.55); ctx.scale(0.6, 1.0); person(ctx, thin, 0, 0, 1.0, t); ctx.restore()
            if li == 7:
                k = pop(lt / 0.4)
                ctx.save(); ctx.translate(380, 650); ctx.scale(k, k); outlined(ctx, "+1 KG", -200, 0, 140, (1, 0.35, 0.2)); ctx.restore()
        else:
            self.cam(ctx, t, 1.0 + 0.2 * ease(lt / d), W / 2, 1100, shake=5 if lt > 0.8 else 0)
            kitchen(ctx)
            ctx.rectangle(0, 1300, W, 700); ctx.set_source_rgb(0.6, 0.45, 0.3); ctx.fill()
            gs = default(GRANDSON, legs=False, belly=2.2, eye_open=1.8 if lt > 0.8 else 0.5, brow=1.5 if lt > 0.8 else 0,
                         mouth_open=0.8 if lt > 0.8 else 0, sweat=1 if lt > 0.8 else 0, lean=-90)
            person(ctx, gs, 230, 1230, 0.85, t)
            enter = ease(lt / 0.8)
            am = default(AMMACHI, smile=1.0, eye_squint=0.4, armL=(45, 70), armR=(45, 70))
            h = person(ctx, am, 1300 - 500 * enter, 700, 1.0, t)
            bx, by = (h[-1][0] + h[1][0]) / 2, (h[-1][1] + h[1][1]) / 2
            by += 170
            rays(ctx, bx, by - 40, t, (1, 0.85, 0.4), 0.3 * enter)
            ctx.set_source(rgrad(bx, by, 160, (0.85, 0.8, 0.75))); ell(ctx, bx, by, 170, 80); ctx.fill()
            ctx.set_source_rgb(0.85, 0.6, 0.35); ell(ctx, bx, by - 30, 150, 40); ctx.fill()
            outlined(ctx, "PAYASAM", bx - 170, by - 140, 64, YELLOW)


# ------------------------------------------------------------------ Malayalam-narrated versions (English subtitles)
class M1(T1GulfDad):
    name = "m1_gulf_dad_ac_ml"
    ml_lines = ["രാത്രി രണ്ട് മണി. വീട്ടിൽ എല്ലാവരും നല്ല ഉറക്കം.",
                "ഒരാൾ ഒഴികെ.",
                "നിങ്ങളുടെ ഉപ്പ. ആർക്കും കേൾക്കാൻ പറ്റാത്ത ഒരു ശബ്ദം ഉപ്പ മാത്രം കേട്ടു.",
                "കറന്റ് മീറ്റർ കറങ്ങുന്ന ശബ്ദം!",
                "ക്ലിക്ക്. എസി ഓഫ്. മിഷൻ കംപ്ലീറ്റ്.",
                "ഇനി നിങ്ങളുടെ റൂം പതുക്കെ ഒരു മരുഭൂമിയായി മാറും.",
                "പുലർച്ചെ മൂന്ന് മണി. നിങ്ങൾ ഞെട്ടി എണീക്കുന്നു. വിയർപ്പ്. കൺഫ്യൂഷൻ. ചതി!",
                "നല്ല തണുപ്പായിരുന്നു, അല്ലേ?",
                "നാല്പത്തിയൊന്ന് ഡിഗ്രി ആയിരുന്നു."]

class M2(T2AmmaFinds):
    name = "m2_amma_finds_it_ml"
    ml_lines = ["ഇരുപത് മിനിറ്റായി നിങ്ങൾ ചാർജർ തപ്പുന്നു.",
                "കട്ടിലിനടിയിൽ. ബാഗിനുള്ളിൽ. ആത്മാവിനുള്ളിൽ വരെ.",
                "അപ്പോഴാണ് നിങ്ങൾ ആ വലിയ തെറ്റ് ചെയ്യുന്നത്. നിങ്ങൾ വിളിച്ചു ചോദിക്കുന്നു:",
                "അമ്മേ, എന്റെ ചാർജർ കണ്ടോ?",
                "ഞാൻ അങ്ങോട്ട് വന്ന് കണ്ടുപിടിച്ചാൽ ഉണ്ടല്ലോ...",
                "അമ്മ വരുന്നു.",
                "രണ്ട് സെക്കന്റ്. നിങ്ങൾ മൂന്ന് വട്ടം നോക്കിയ അതേ സ്ഥലത്ത്.",
                "ശാസ്ത്രജ്ഞർക്ക് ഇന്നും ഇതിന് ഉത്തരമില്ല.",
                "ഇനി കല്യാണം വരെ ഇത് കേൾക്കേണ്ടി വരും."]

class M3(T3FiveMinutes):
    name = "m3_just_5_minutes_ml"
    ml_lines = ["അഞ്ചു മിനിറ്റ് മതി. ഞാൻ ഒന്ന് നോക്കിയിട്ട് വരാം.",
                "ഒന്നാം മിനിറ്റ്. സിമ്പിൾ ആയിട്ട് എന്തെങ്കിലും മതി എന്ന് പറയുന്നു.",
                "നാല്പതാം മിനിറ്റ്. കൗണ്ടറിൽ ഇരുന്നൂറ് സാരി.",
                "ഫോണിന്റെ ചാർജ് തീർന്നു. ആ സ്റ്റൂളിൽ നിങ്ങൾ പുതിയൊരു ജീവിതം തുടങ്ങുന്നു.",
                "തൊണ്ണൂറാം മിനിറ്റ്. രണ്ട് സാരി താരതമ്യം ചെയ്യുന്നു. രണ്ടും ഒരേ സാരി.",
                "ഇവിടെ ഒന്നും കൊള്ളില്ല. നമുക്ക് അടുത്ത കടയിൽ നോക്കാം.",
                "അടുത്ത കട... തൊട്ടടുത്താണ്."]

class M4(T4Ammachi):
    name = "m4_ammachi_not_hungry_ml"
    ml_lines = ["ഒന്നാമത്തെ നിയമം. അമ്മച്ചിയോട് ഒരിക്കലും വിശപ്പില്ല എന്ന് പറയരുത്.",
                "അമ്മച്ചിക്ക് അതിന്റെ അർത്ഥം: എനിക്ക് ഡബിൾ വേണം.",
                "ഒരു പ്ലേറ്റ് തീർത്താൽ അമ്മച്ചി കേൾക്കുന്നത്: പാവം കുട്ടി, പട്ടിണിയാ.",
                "നിങ്ങൾ കൈ കൊണ്ട് പ്ലേറ്റ് മൂടുന്നു. തുടക്കക്കാരന്റെ തെറ്റ്.",
                "അമ്മച്ചി കൈക്ക് ചുറ്റും വിളമ്പും.",
                "മതി! മതി!",
                "ഇത്തിരി കൂടി, മോനേ.",
                "ഇത്തിരി എന്ന് പറഞ്ഞാൽ, ഒരു കിലോ കൂടി.",
                "എന്നിട്ട്... പായസം."]
