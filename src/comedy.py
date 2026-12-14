"""Relatable-comedy reels in the 3D-cartoon style: Wan clips as footage, narrator voiceover,
big bold word-by-word captions, cartoon sound effects."""
from base import *
import os, glob, cv2, re

CLIPS_ROOT = os.environ.get("WAN_CLIPS", "")
YELLOW = (1.0, 0.86, 0.15)

def cover(f, w=W, h=H):
    fh, fw = f.shape[:2]; sc = max(w / fw, h / fh)
    f = cv2.resize(f, (int(fw * sc + 1), int(fh * sc + 1)), interpolation=cv2.INTER_LINEAR)
    y = (f.shape[0] - h) // 2; x = (f.shape[1] - w) // 2
    return f[y:y + h, x:x + w]

def blit(ctx, img_bgr):
    h, w = img_bgr.shape[:2]
    bgra = np.empty((h, w, 4), np.uint8); bgra[..., :3] = img_bgr; bgra[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, w, h, w * 4)
    ctx.set_source_surface(surf, 0, 0); ctx.paint()

def outlined(ctx, s, x, y, size, rgb, alpha=1.0):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    ctx.move_to(x, y); ctx.text_path(s)
    ctx.set_source_rgba(0, 0, 0, 0.85 * alpha); ctx.set_line_width(size * 0.14); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve(); ctx.set_source_rgba(*rgb, alpha); ctx.fill()


class Comedy(Reel):
    pad = "comedy"
    voice = "bm_george"
    speed = 1.05
    lines = []      # (shot_index starting at 1, text, optional sfx name)
    outro = "Tag someone who does this"
    duration = 75

    def setup(self):
        import voice as V
        self.cues = []; t = 0.3
        for shot, txt, *sfx in self.lines:
            clean = txt.replace("*", "")
            a = V.tts(clean, self.voice, self.speed)
            a = V.norm(V.reverb(a, 0.6, 0.06), 0.85)
            d = len(a) / SR
            self.voice_clips = getattr(self, "voice_clips", []) + [(t, a)]
            words = txt.split()
            # caption chunks of up to 3 words, timed by character share of the spoken line
            chunks, cur = [], []
            for w in words:
                cur.append(w)
                if len(cur) == 3 or w[-1] in ",.?!:": chunks.append(cur); cur = []
            if cur: chunks.append(cur)
            total = sum(len(w) + 1 for w in words); acc = 0
            for c in chunks:
                n = sum(len(w) + 1 for w in c)
                self.cues.append(dict(a=t + d * acc / total, b=t + d * (acc + n) / total, words=c, shot=shot))
                acc += n
            for s in sfx:
                at = t + (0 if s in ("whoosh", "scratch") else d)
                f = {"boing": 300, "ding": 1320, "whoosh": 1, "scratch": 1, "boom": 50}[s]
                self.note(at, f, 0.7, s)
            self.cues[-1]["b"] = t + d + 0.25
            t += d + 0.3
        self.story_end = t
        self.shot_at = []
        for c in self.cues:
            if not self.shot_at or self.shot_at[-1][1] != c["shot"]: self.shot_at.append((c["a"], c["shot"]))
        self.frames = {}
        d = os.path.join(CLIPS_ROOT, self.name)
        for f in glob.glob(os.path.join(d, "*.mp4")):
            k = int(os.path.basename(f).split(".")[0]); cap = cv2.VideoCapture(f); fr = []
            while True:
                ok, im = cap.read()
                if not ok: break
                fr.append(cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2)) if im.shape[1] > 900 else im)
            self.frames[k] = fr

    def current_shot(self, t):
        cur = self.shot_at[0]
        for s in self.shot_at:
            if s[0] <= t: cur = s
        return cur

    def frame(self, ctx, i, t):
        start, shot = self.current_shot(t)
        fr = self.frames.get(shot)
        lt = t - start
        if fr:
            n = len(fr); p = int(lt * 24) % (2 * n - 1)
            img = fr[p if p < n else 2 * n - 2 - p]
            z = 1.0 + 0.04 * min(1, lt / 4)       # slow push-in
            img = cover(img, int(W * z), int(H * z))
            oy = (img.shape[0] - H) // 2; ox = (img.shape[1] - W) // 2
            blit(ctx, np.ascontiguousarray(img[oy:oy + H, ox:ox + W]))
        else:  # placeholder until the Wan clips exist
            ctx.set_source_rgb(*hsv(shot / 6, 0.35, 0.35)); ctx.paint()
            text(ctx, f"[shot {shot}]", W / 2, 700, 60, rgb=(1, 1, 1), alpha=0.5)
        if lt < 0.12 and t > 0.5: fade(ctx, 0.6 * (1 - lt / 0.12), (1, 1, 1))   # punchy cut flash
        for c in self.cues:
            if c["a"] <= t < c["b"]:
                s = " ".join(w.strip("*") for w in c["words"])
                size = 84
                ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
                while ctx.text_extents(s)[4] > 960: size -= 4; ctx.set_font_size(size)
                pop = 1 + 0.12 * max(0, 1 - (t - c["a"]) / 0.12)
                ctx.save(); ctx.translate(W / 2, 1180); ctx.scale(pop, pop)
                x = -ctx.text_extents(s)[4] / 2
                for w in c["words"]:
                    col = YELLOW if w.startswith("*") else (1, 1, 1)
                    ww = w.strip("*")
                    outlined(ctx, ww, x, 0, size, col)
                    x += ctx.text_extents(ww + " ")[4]
                ctx.restore()
        if t > self.story_end + 0.2:
            if self.end_t is None: self.end_t = t + 0.4
            a = min(1, (t - self.story_end - 0.2) * 3)
            fade(ctx, 0.55 * a, (0, 0, 0))
            outlined(ctx, self.outro, W / 2 - ctx.text_extents(self.outro)[4] / 2 if False else 0, 0, 1, (1, 1, 1), 0)
            sz = 64
            ctx.set_font_size(sz)
            while ctx.text_extents(self.outro)[4] > 960: sz -= 4; ctx.set_font_size(sz)
            outlined(ctx, self.outro, W / 2 - ctx.text_extents(self.outro)[4] / 2, 980, sz, YELLOW, a)

    def overlay(self, ctx, t): pass


class GulfDadAC(Comedy):
    name = "c1_gulf_dad_ac"
    outro = "Tag the dad who does this"
    lines = [(1, "It's 2 AM. The whole house is asleep."),
             (1, "Except *one* *man.*", "ding"),
             (2, "Your dad. He has heard a sound only he can hear.", "whoosh"),
             (2, "The sound of the *electricity* *meter.*"),
             (4, "*Click.* AC off. Mission complete.", "ding"),
             (3, "Now your room slowly becomes the *Empty* *Quarter.*", "whoosh"),
             (5, "3 AM. You wake up. Sweating. Confused. *Betrayed.*", "scratch"),
             (4, "Morning. He says: \"It was too *cold,* no?\""),
             (5, "It was *41* *degrees.*", "boing")]

class AmmaFindsIt(Comedy):
    name = "c2_amma_finds_it"
    outro = "Tag someone whose amma does this"
    lines = [(1, "You have been searching for your charger for *20* *minutes.*"),
             (1, "Under the bed. Inside the bag. Inside your *soul.*", "whoosh"),
             (2, "Then you make a mistake. You say: \"Amma, have you seen my charger?\""),
             (2, "She says: \"If *I* come there and *find* it...\"", "scratch"),
             (3, "And she comes.", "whoosh"),
             (4, "*Two* *seconds.* Exactly where you looked. *Three* *times.*", "ding"),
             (5, "Scientists still *can't* *explain* it.", "boing"),
             (2, "And you'll hear about it until your *wedding.*")]

class JustFiveMinutes(Comedy):
    name = "c3_just_5_minutes"
    outro = "Tag the one who says \"just 5 minutes\""
    lines = [(1, "Amma says: \"*Just* *5* *minutes.* I'll only look.\""),
             (2, "Minute 1: she asks for \"something *simple.*\"", "whoosh"),
             (2, "Minute 40: there are *200* *sarees* on the counter.", "boing"),
             (3, "Your phone dies. You start a *new* *life* on the stool.", "scratch"),
             (4, "Minute 90: she compares two sarees. They are the *same* *saree.*"),
             (5, "Final decision: \"Nothing nice here. Let's go to the *next* *shop.*\"", "ding"),
             (5, "The next shop... is *next* *door.*", "boing")]

class AmmachiNotHungry(Comedy):
    name = "c4_ammachi_not_hungry"
    outro = "Tag someone who can't say no to ammachi"
    lines = [(1, "Rule number one: never say \"I'm *not* *hungry*\" to ammachi."),
             (2, "To her, it means: \"Please give me *double.*\"", "ding"),
             (2, "You finish one plate. She hears: \"He's *starving.*\"", "whoosh"),
             (3, "You cover the plate with your hands. *Rookie* *mistake.*"),
             (3, "She serves *around* your hands.", "boing"),
             (4, "You say: \"Enough, enough!\" She says: \"Just a *little.*\""),
             (4, "A little is *one* *more* *kilo.*", "scratch"),
             (5, "And then... *payasam.*", "boing")]
