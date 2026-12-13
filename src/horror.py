"""Original short horror stories as code-made reels: typed text, dark animated scene, drone, scare at the twist."""
from base import *
import os

RED = (0.85, 0.12, 0.12)

def wrap(ctx, s, size, maxw=920):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if ctx.text_extents(t)[4] > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines


STYLE = {"!": "scare", "~": "ghost", "%": "imitate", "^": "tense"}

def parse(line):
    st = STYLE.get(line[0], "narr")
    if line[0] in STYLE: line = line[1:]
    words = [(w.strip("*"), w.startswith("*")) for w in line.split()]
    return st, words

def layout(ctx, words, size, maxw=920):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    sp = ctx.text_extents(" ")[4] or size * 0.28
    rows, cur, cw = [], [], 0
    for w, e in words:
        ww = ctx.text_extents(w)[4]
        if cur and cw + sp + ww > maxw:
            rows.append((cur, cw)); cur, cw = [], 0
        cur.append((w, e, ww)); cw += (sp if len(cur) > 1 else 0) + ww
    if cur: rows.append((cur, cw))
    return rows, sp


class VideoBG:
    """Plays the story's Wan clips behind the text: each shot gets an equal slice of the story,
    slowed down and ping-ponged so 5 s clips fill the time; darkened for readability."""
    def __init__(self, folder, story_len):
        import glob
        self.files = sorted(glob.glob(os.path.join(folder, "*.mp4")), key=lambda p: int(os.path.basename(p).split(".")[0]))
        self.slice = story_len / max(1, len(self.files)); self.cur = -1; self.frames = []

    def load(self, k):
        import cv2
        cap = cv2.VideoCapture(self.files[k]); fr = []
        while True:
            ok, f = cap.read()
            if not ok: break
            h, w = f.shape[:2]; sc = max(540 / w, 960 / h)
            f = cv2.resize(f, (int(w * sc + 1), int(h * sc + 1)), interpolation=cv2.INTER_AREA)
            y = (f.shape[0] - 960) // 2; x = (f.shape[1] - 540) // 2
            fr.append(cv2.cvtColor(f[y:y + 960, x:x + 540], cv2.COLOR_BGR2RGB))
        self.frames = fr or [np.zeros((960, 540, 3), np.uint8)]; self.cur = k

    def draw(self, ctx, t, inten):
        import cv2
        if not self.files: return False
        k = min(len(self.files) - 1, int(max(0, t) / self.slice))
        if k != self.cur: self.load(k)
        lt = max(0, t) - k * self.slice
        n = len(self.frames); p = int(lt * 30 * 0.6) % (2 * n - 1)
        f = self.frames[p if p < n else 2 * n - 2 - p]
        img = cv2.resize(f, (W, H), interpolation=cv2.INTER_LINEAR)
        img = cv2.convertScaleAbs(img, alpha=0.5 - 0.12 * inten)
        # fade between shots
        edge = min(lt, self.slice - lt)
        if edge < 0.5: img = cv2.convertScaleAbs(img, alpha=max(0.0, edge / 0.5))
        blit_rgb(ctx, img, 0, 0)
        return True

def blit_rgb(ctx, img, x, y):
    h, w, _ = img.shape
    bgra = np.empty((h, w, 4), np.uint8)
    bgra[..., 0] = img[..., 2]; bgra[..., 1] = img[..., 1]; bgra[..., 2] = img[..., 0]; bgra[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, w, h, w * 4)
    ctx.set_source_surface(surf, x, y); ctx.paint()

CLIPS_ROOT = os.environ.get("WAN_CLIPS", "")


class Horror(Reel):
    pad = "horror"
    title = ""
    lines = []
    knock_at = []
    alt_voice = "bf_emma"
    alt_styles = ()
    outro = ""
    duration = 90

    def setup(self):
        import voice
        self.sched = []; self.voice_clips = []; t = 2.4
        for k, raw in enumerate(self.lines):
            st, words = parse(raw)
            vname = self.alt_voice if st in self.alt_styles else "bm_george"
            clip = voice.say(" ".join(w for w, _ in words), st, vname)
            dur = len(clip) / SR
            self.voice_clips.append((t + 0.1, clip * 0.85))
            speak = dur * 0.82
            hold = dur + (0.9 if st in ("ghost", "imitate") else 0.45) + (2.0 if k in self.knock_at else 0)
            if k in self.knock_at:
                for j in range(3): self.note(t + dur + 0.2 + j * 0.45, 90, 0.95, "knock")
            self.sched.append(dict(a=t, b=t + hold, st=st, words=words, speak=speak, k=k))
            t += hold
        self.story_end = t
        self.scare_t = None
        self.grain = []
        for _ in range(6):
            a = (np.random.rand(H // 2, W // 2) * 38).astype(np.uint8)
            a = cv2_resize(a)
            bgra = np.zeros((H, W, 4), np.uint8); bgra[..., 3] = a
            bgra[..., 0] = bgra[..., 1] = bgra[..., 2] = (a.astype(np.uint16) * 200 // 255).astype(np.uint8)
            surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
            self.grain.append((surf, bgra))
        self.vig = cairo.RadialGradient(W / 2, H / 2, 300, W / 2, H / 2, 1150)
        self.vig.add_color_stop_rgba(0, 0, 0, 0, 0); self.vig.add_color_stop_rgba(1, 0, 0, 0, 0.92)
        self.shown = set(); self.next_beat = 3.0
        self.bg = None
        d = os.path.join(CLIPS_ROOT, self.name) if CLIPS_ROOT else ""
        if d and os.path.isdir(d):
            self.bg = VideoBG(d, self.story_end)

    def scene(self, ctx, t, inten): pass

    def eyes(self, ctx, t0, t):
        a = max(0, 1 - (t - t0) / 1.4)
        if a <= 0: return
        sc = 1 + (t - t0) * 0.6
        fade(ctx, 0.85 * a, (0, 0, 0))
        ctx.save(); ctx.translate(W / 2, 680); ctx.scale(sc, sc)
        for dx in (-150, 150):
            ctx.save(); ctx.translate(dx, 0); ctx.scale(1, 0.45)
            ctx.arc(0, 0, 95, 0, 6.283); ctx.restore()
            ctx.set_source_rgba(0.95, 0.93, 0.85, a); ctx.fill()
            circle(ctx, dx, 0, 30, (0.6, 0, 0), a); circle(ctx, dx, 0, 12, (0, 0, 0), a)
        ctx.restore()

    def draw_line(self, ctx, L, t, alpha, flick):
        st = L["st"]
        size = {"scare": 86, "ghost": 58, "imitate": 60}.get(st, 62)
        base_col = {"scare": RED, "ghost": (0.72, 0.8, 0.9), "imitate": (0.8, 0.75, 0.85)}.get(st, (0.93, 0.92, 0.9))
        rows, sp = layout(ctx, L["words"], size)
        total = sum(len(w) + 1 for w, _ in L["words"])
        shown = int(total * min(1, (t - L["a"]) / max(0.3, L["speak"])))
        jit = {"scare": 9, "imitate": 3.5, "tense": 1.6, "ghost": 0}.get(st, 0)
        y0 = 1000 - (len(rows) - 1) * size * 0.65
        n = 0
        for ri, (row, rw) in enumerate(rows):
            x = W / 2 - rw / 2; y = y0 + ri * size * 1.3
            for (w, emph, ww) in row:
                if n >= shown: return
                part = w[:max(0, shown - n)]
                j = jit + (4 if emph else 0)
                dx = random.uniform(-j, j) if j else 0; dy = random.uniform(-j, j) if j else 0
                col = RED if emph else base_col
                a = alpha
                if st == "ghost": a *= 0.55 + 0.45 * abs(math.sin(t * 2.3 + n))
                if flick: a *= 0.5
                if emph or st == "scare":
                    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
                    for gx in (-3, 3):   # red ghosting behind scary words
                        ctx.set_source_rgba(0.6, 0, 0, 0.35 * a); ctx.move_to(x + dx + gx, y + dy); ctx.show_text(part)
                text(ctx, part, x + dx, y + dy, size, rgb=col, align="left", alpha=a)
                x += ww + sp; n += len(w) + 1

    def frame(self, ctx, i, t):
        inten = min(1.0, t / max(1, self.story_end))
        shake = 0
        if self.scare_t is not None and t - self.scare_t < 0.8:
            shake = 26 * (1 - (t - self.scare_t) / 0.8)
        ctx.save()
        if shake: ctx.translate(random.uniform(-shake, shake), random.uniform(-shake, shake))
        flick = random.random() < 0.03 + 0.07 * inten
        if self.bg and self.bg.draw(ctx, t, inten):
            g = cairo.LinearGradient(0, 700, 0, 1320)
            for p, a in ((0, 0), (0.25, 0.55), (0.75, 0.55), (1, 0)): g.add_color_stop_rgba(p, 0, 0, 0, a)
            ctx.rectangle(0, 700, W, 620); ctx.set_source(g); ctx.fill()
        else:
            self.scene(ctx, t, inten)
        for L in self.sched:
            if L["a"] <= t < L["b"]:
                if L["k"] not in self.shown:
                    self.shown.add(L["k"])
                    if L["st"] == "scare":
                        self.scare_t = t
                        self.note(t, 55, 1.0, "boom"); self.note(t, 233, 0.9, "stinger")
                self.draw_line(ctx, L, t, min(1, (L["b"] - t) * 4), flick)
        if self.scare_t is not None:
            self.eyes(ctx, self.scare_t + 0.15, t)
        ctx.restore()
        if t >= self.next_beat and t < self.story_end:
            self.note(t, 48, 0.45 + 0.4 * inten, "boom"); self.note(t + 0.22, 44, 0.3 + 0.3 * inten, "boom")
            self.next_beat = t + max(0.55, 1.6 - 1.1 * inten)
        if t > self.story_end + 1.0:
            a = min(1, (t - self.story_end - 1.0) * 2)
            fade(ctx, 0.7 * a, (0, 0, 0))
            for li, ln in enumerate(wrap(ctx, self.outro, 58)):
                text(ctx, ln, W / 2, 980 + li * 76, 58, rgb=(1, 0.85, 0.3), alpha=a)
            text(ctx, "@chat.decidestv", W / 2, 1300, 40, rgb=(0.7, 0.7, 0.75), alpha=a, weight="normal")
            if self.end_t is None: self.end_t = t + 2.2
        g, _ = self.grain[i % len(self.grain)]
        ctx.set_source_surface(g, 0, 0); ctx.paint_with_alpha(0.5)
        ctx.set_source(self.vig); ctx.paint()
        if flick: fade(ctx, 0.35, (0, 0, 0))

    def overlay(self, ctx, t):
        g = cairo.LinearGradient(0, 0, 0, 380)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.9); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.rectangle(0, 0, W, 380); ctx.set_source(g); ctx.fill()
        text(ctx, self.title, W / 2, 210, 76, rgb=RED)
        text(ctx, "Sound ON. Don't watch alone.", W / 2, 290, 40, rgb=(0.75, 0.75, 0.78), weight="normal")


def cv2_resize(a):
    import cv2
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_NEAREST)


# ---------------------------------------------------------------- stories
class VoiceNote(Horror):
    name = "h1_the_voice_note"
    title = "THE VOICE NOTE"
    lines = ["My grandmother passed away last March.",
             "Last night at 3:12 AM, her WhatsApp sent me a *voice* *note*.",
             "It was her voice. Soft. Tired. Exactly how I remember it.",
             "~\"Habibi... listen carefully.\"",
             "~\"Someone will knock on your door tonight. It will sound like me.\"",
             "~\"Do *not* open the door.\"",
             "^The voice note ended. Then I heard *knocking*.",
             "^Three soft knocks. Then her voice, right outside...",
             "%\"Habibi... it's cold out here. Open the door.\"",
             "^I didn't move. I didn't *breathe*.",
             "^My phone buzzed. A new voice note. Same number.",
             "!\"Why didn't you open it? I said *DO* open the door.\""]
    knock_at = [6]
    alt_styles = ("ghost", "imitate", "scare")
    outro = "Which one was really her? Comment below"

    def scene(self, ctx, t, inten):
        # dim phone with a voice-note bubble and live waveform
        ctx.rectangle(240, 470, 600, 1080); ctx.set_source_rgba(0.08, 0.09, 0.11, 0.9); ctx.fill()
        ctx.rectangle(240, 470, 600, 1080); ctx.set_source_rgba(1, 1, 1, 0.08); ctx.set_line_width(4); ctx.stroke()
        ctx.rectangle(300, 1360, 480, 110); ctx.set_source_rgba(0.1, 0.3, 0.2, 0.6); ctx.fill()
        for k in range(36):
            h = 8 + 34 * abs(math.sin(t * 6 + k * 0.7)) * (0.3 + 0.7 * inten)
            ctx.rectangle(360 + k * 11, 1415 - h / 2, 6, h)
        ctx.set_source_rgba(0.6, 0.9, 0.7, 0.5); ctx.fill()
        text(ctx, "Teta", 540, 540, 34, rgb=(0.7, 0.7, 0.7), weight="normal")
        text(ctx, "online", 540, 580, 26, rgb=(0.3, 0.8, 0.4), weight="normal", alpha=0.6 + 0.4 * math.sin(t * 3))


class TenthFloor(Horror):
    name = "h2_the_10th_floor"
    title = "THE 10TH FLOOR"
    lines = ["My building has 9 floors. I've lived on the 9th for six years.",
             "Tonight the lift had a new button.",
             "^*Ten.*",
             "Same font. Same scratches. Like it was always there.",
             "^I didn't press it. The lift went up *anyway*.",
             "^The doors opened onto my own hallway. My door. My name on it.",
             "^Except my lights were *on*.",
             "^Through the peephole, someone was sitting on my sofa.",
             "^Watching my TV. Wearing *my* clothes.",
             "%He turned around... slowly...",
             "!...and put a finger to his *lips*."]
    outro = "Would you knock? Comment YES or NO"

    def scene(self, ctx, t, inten):
        ctx.rectangle(330, 470, 420, 1080); ctx.set_source_rgba(0.1, 0.1, 0.12, 0.9); ctx.fill()
        lit = 10 if t > self.sched[2]["a"] else 9
        for n in range(1, 11):
            if n == 10 and t < self.sched[1]["a"]: continue
            y = 1460 - (n - 1) * 100
            on = (n == lit) and (int(t * 3) % 2 == 0 or n == 9)
            circle(ctx, 540, y, 38, (0.9, 0.2, 0.15) if on else (0.25, 0.25, 0.28), 0.85)
            text(ctx, str(n), 540, y + 13, 34, rgb=(0, 0, 0) if on else (0.6, 0.6, 0.6), shadow=False)


class DesertRoad(Horror):
    name = "h3_the_desert_road"
    title = "THE DESERT ROAD"
    lines = ["3 AM on the road to Salalah. Nothing for 200 kilometres.",
             "A man was standing by the road. *Waving*.",
             "No car. No camel. No house. Just him.",
             "I didn't stop. You *never* stop out there.",
             "^100 kilometres later... the same man. Same white dishdasha. Still *waving*.",
             "^I pushed it to 170.",
             "^At the petrol station in Haima, the worker looked at my car and went pale.",
             "%\"Why did you let him ride with you?\"",
             "^I laughed. \"I'm alone.\"",
             "^He just pointed at my *back* *seat*.",
             "^I didn't turn around. I looked in the *mirror*.",
             "!He was *waving*."]
    outro = "Never stop on the desert road. Tag someone who drives at night."

    def scene(self, ctx, t, inten):
        hy = 820
        g = cairo.LinearGradient(0, hy, 0, H)
        g.add_color_stop_rgba(0, 0.05, 0.04, 0.03, 1); g.add_color_stop_rgba(1, 0.25, 0.2, 0.12, 1)
        ctx.move_to(540, hy); ctx.line_to(1080 + 400, H); ctx.line_to(-400, H); ctx.close_path()
        ctx.set_source(g); ctx.fill()
        for k in range(12):   # road dashes rushing toward the viewer
            z = ((k / 12) + t * 0.9) % 1.0
            y = hy + (H - hy) * z ** 2; w = 4 + 30 * z ** 2; h = 10 + 120 * z ** 2
            ctx.rectangle(540 - w / 2, y, w, h); ctx.set_source_rgba(0.9, 0.85, 0.6, 0.7 * z); ctx.fill()
        # the waving man appears at the horizon in two moments
        for idx in (1, 4):
            a, b = self.sched[idx]["a"], self.sched[idx]["b"]
            if a <= t < b + 1:
                z = min(1, (t - a) / (b - a + 1))
                y = hy + (H - hy) * z ** 2 * 0.5; s = 0.2 + 1.6 * z ** 2
                x = 540 + 380 * z ** 2
                ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
                ctx.rectangle(-18, -120, 36, 120); ctx.set_source_rgba(0.85, 0.85, 0.8, 0.8); ctx.fill()
                circle(ctx, 0, -138, 18, (0.15, 0.12, 0.1))
                ang = math.sin(t * 8) * 0.5
                ctx.move_to(14, -110); ctx.line_to(14 + 60 * math.cos(-1.2 + ang), -110 + 60 * math.sin(-1.2 + ang))
                ctx.set_line_width(10); ctx.set_source_rgba(0.85, 0.85, 0.8, 0.8); ctx.stroke()
                ctx.restore()


class TwoPeople(Horror):
    name = "h4_two_people_detected"
    title = "2 PEOPLE DETECTED"
    lines = ["I live alone. I put a smart camera in my living room for peace of mind.",
             "Tonight at 2:47 AM, it sent a notification.",
             "^\"Person detected in Living Room.\"",
             "Probably a shadow. It happens.",
             "I opened the live feed. *Empty* room.",
             "^Another notification... \"*Two* people detected in Living Room.\"",
             "^I zoomed in. Still *empty*.",
             "^Then the camera slowly turned... towards the hallway.",
             "^Towards my *bedroom*.",
             "%I'm in bed right now... typing this.",
             "!\"Two people detected in *Bedroom*.\""]
    outro = "Check your camera tonight. Comment if you're still awake."

    def scene(self, ctx, t, inten):
        pan = 0
        if t > self.sched[7]["a"]: pan = min(1, (t - self.sched[7]["a"]) / 4) * 260
        ctx.save(); ctx.translate(-pan, 0)
        ctx.rectangle(60, 470, 960 + pan * 2, 1080); ctx.set_source_rgba(0.12, 0.14, 0.12, 0.85); ctx.fill()
        ctx.rectangle(160, 1150, 460, 160); ctx.set_source_rgba(0.22, 0.24, 0.22, 0.9); ctx.fill()   # sofa
        ctx.rectangle(700, 820, 240, 150); ctx.set_source_rgba(0.05, 0.05, 0.05, 0.9); ctx.fill()     # tv
        ctx.rectangle(1080, 640, 160, 560); ctx.set_source_rgba(0.05, 0.05, 0.05, 0.95); ctx.fill()   # hallway
        ctx.restore()
        if int(t * 2) % 2 == 0: circle(ctx, 110, 530, 12, (1, 0.1, 0.1))
        text(ctx, "LIVE", 135, 542, 32, rgb=(1, 1, 1), align="left", weight="normal")
        ss = int(t) % 60
        text(ctx, f"02:{47 + int(t) // 60:02d}:{ss:02d}", 980, 542, 30, rgb=(0.9, 0.9, 0.9), align="right", weight="normal")
        # detection boxes on empty space
        if t > self.sched[2]["a"]:
            ctx.rectangle(260, 900, 170, 380); ctx.set_source_rgba(0.2, 1, 0.3, 0.7); ctx.set_line_width(4); ctx.stroke()
        if t > self.sched[5]["a"] and t < self.sched[7]["a"] + 2:
            ctx.rectangle(470, 880, 170, 400); ctx.set_source_rgba(0.2, 1, 0.3, 0.7); ctx.set_line_width(4); ctx.stroke()


class MirrorRule(Horror):
    name = "h5_the_mirror_rule"
    title = "THE MIRROR RULE"
    lines = ["My hostel had one rule written on the bathroom door:",
             "^\"Do *not* look in the mirror after 3 AM.\"",
             "Everyone joked about it.",
             "Tonight I woke up at 3:04. I needed water.",
             "^I walked past the bathroom with my eyes on the floor.",
             "%Then my roommate whispered from inside... \"Come look at this.\"",
             "^I almost opened the door.",
             "^Then my phone lit up. A message from my roommate:",
             "\"Sorry bro, staying at my cousin's tonight. Back tomorrow.\"",
             "^The whisper came again. *Closer* to the door.",
             "!\"Come... *LOOK*.\""]
    outro = "Part 2 is up to you. Comment OPEN or RUN"

    def scene(self, ctx, t, inten):
        ctx.rectangle(300, 520, 480, 1000); ctx.set_source_rgba(0.09, 0.08, 0.08, 0.95); ctx.fill()
        ctx.rectangle(300, 520, 480, 1000); ctx.set_source_rgba(0.3, 0.25, 0.2, 0.5); ctx.set_line_width(8); ctx.stroke()
        circle(ctx, 730, 1040, 14, (0.5, 0.45, 0.3), 0.8)
        # light under the door, flickering more as tension rises
        a = 0.25 + 0.5 * inten * (0.6 + 0.4 * math.sin(t * 17) * math.sin(t * 5.3))
        g = cairo.LinearGradient(0, 1520, 0, 1600)
        g.add_color_stop_rgba(0, 0.95, 0.9, 0.6, a); g.add_color_stop_rgba(1, 0.95, 0.9, 0.6, 0)
        ctx.rectangle(300, 1516, 480, 90); ctx.set_source(g); ctx.fill()
        # shadow of feet once the whisper comes closer
        if t > self.sched[9]["a"]:
            for dx in (440, 600):
                ctx.rectangle(dx, 1516, 50, 26); ctx.set_source_rgba(0, 0, 0, 0.9); ctx.fill()
