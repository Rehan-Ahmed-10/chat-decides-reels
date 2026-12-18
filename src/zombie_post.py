"""Zombie decision reel: grade the Blender frames, interpolate to 24 fps, add story cards, countdown and sound.
Run: python3 zombie_post.py <frames_dir> <out_dir>"""
import sys, os, subprocess, math, random, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
FR, OUTD = sys.argv[1], sys.argv[2]
os.environ["REEL_OUT"] = OUTD
import base
from base import *
from comedy import outlined
from zgrade import grade

base.FPS = 24
FPS = 24
RED = (1.0, 0.22, 0.18); AMBER = (1.0, 0.72, 0.25); PALE = (0.86, 0.86, 0.9)

def pop(x):
    x = max(0.0, min(1.0, x)); return 1 + 0.25 * math.sin(x * math.pi) if x < 1 else 1.0

def centered(ctx, s, y, size, rgb, a=1.0, maxw=960):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    while ctx.text_extents(s)[4] > maxw: size -= 2; ctx.set_font_size(size)
    outlined(ctx, s, W / 2 - ctx.text_extents(s)[4] / 2, y, size, rgb, a)

def card(ctx, t, t0, t1, lines):
    """lines: list of (text, y, size, rgb). Pops in, fades out."""
    if not (t0 <= t < t1): return
    a = min(1, (t - t0) * 5, (t1 - t) * 4); k = pop((t - t0) / 0.3)
    ctx.save(); ctx.translate(W / 2, 0); ctx.scale(k, 1); ctx.translate(-W / 2, 0)
    for (s, y, size, rgb) in lines: centered(ctx, s, y, size, rgb, a)
    ctx.restore()

def badge(ctx, t, t0, t1, letter, title, sub):
    if not (t0 <= t < t1): return
    a = min(1, (t - t0) * 5, (t1 - t) * 4); k = pop((t - t0) / 0.35)
    cy = 1300
    ctx.save(); ctx.translate(W / 2, cy); ctx.scale(k, k)
    ctx.arc(0, 0, 105, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill_preserve()
    ctx.set_source_rgba(*RED, a); ctx.set_line_width(8); ctx.stroke()
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(130)
    e = ctx.text_extents(letter); outlined(ctx, letter, -e[4] / 2 - e[0], e[3] / 2, 130, (1, 1, 1), a)
    ctx.restore()
    centered(ctx, title, cy + 220, 92, (1, 1, 1), a)
    centered(ctx, sub, cy + 300, 48, PALE, a)


class ZombieChoice(Reel):
    name = "zombie_choice_part1"
    duration = 26.0
    pad = "horror"

    def setup(self):
        # graded + motion-interpolated plate
        g = os.path.join(OUTD, ".zgraded"); os.makedirs(g, exist_ok=True)
        files = sorted(f for f in os.listdir(FR) if f.startswith("f") and f.endswith(".png"))
        for i, f in enumerate(files):
            dst = os.path.join(g, f"g{i:04d}.png")
            if not os.path.exists(dst):
                cv2.imwrite(dst, grade(os.path.join(FR, f), t=i / 8))
        self.plate = os.path.join(OUTD, ".zplate.mp4")
        if not os.path.exists(self.plate):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", os.path.join(g, "g%04d.png"),
                            "-vf", "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                            "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", self.plate], check=True)
        self.cap = cv2.VideoCapture(self.plate); self.last = None
        R = random.Random(3)
        self.rain = [(R.uniform(0, W), R.uniform(0, H), R.uniform(900, 1500), R.uniform(30, 70)) for _ in range(140)]
        self.embers = [(R.uniform(0, W), R.uniform(0, H), R.uniform(30, 90), R.uniform(0, 6.28), R.uniform(2, 5)) for _ in range(40)]
        n = self.note
        # cuts
        for tc in (0.0, 5.0, 9.0, 12.0, 15.0, 18.0): n(tc, 1, 0.6, "whoosh")
        n(0.05, 45, 1.0, "boom")
        # option stingers
        for tc in (9.05, 12.05, 15.05): n(tc, 110, 0.55, "stinger"); n(tc, 1320, 0.35, "ding")
        # heartbeat, speeding up toward the end
        tb = 0.6
        while tb < 25.5:
            n(tb, 52, 0.9, "boom"); n(tb + 0.22, 48, 0.65, "boom")
            tb += 1.0 if tb < 18 else max(0.42, 1.0 - (tb - 18) * 0.08)
        # countdown ticks
        for k in range(7): n(18.5 + k, 1800, 0.5, "tick"); n(18.5 + k, 900, 0.4, "knock")
        n(25.5, 70, 1.0, "stinger")

    def plate_frame(self, i):
        ok, fr = self.cap.read()
        if ok: self.last = fr
        img = self.last
        # handheld micro-shake + rain intensity
        dx = int(3 * math.sin(i * 0.37) + 2 * math.sin(i * 1.13)); dy = int(3 * math.sin(i * 0.29 + 1))
        img = np.roll(img, (dy, dx), axis=(0, 1))
        bgra = np.empty((H, W, 4), np.uint8); bgra[..., :3] = img; bgra[..., 3] = 255
        return bgra

    def frame(self, ctx, i, t):
        bgra = self.plate_frame(i)
        surf = cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
        ctx.set_source_surface(surf, 0, 0); ctx.paint()
        # rain streaks
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for (x, y, v, ln) in self.rain:
            yy = (y + v * t) % (H + 200) - 100; xx = (x - 0.18 * v * t) % W
            ctx.move_to(xx, yy); ctx.line_to(xx - 0.18 * ln, yy + ln)
            ctx.set_source_rgba(0.75, 0.8, 0.9, 0.16); ctx.set_line_width(2); ctx.stroke()
        # embers drifting up
        for (x, y, v, ph, r) in self.embers:
            yy = (y - v * t) % H; xx = x + 25 * math.sin(t * 1.3 + ph)
            fl = 0.5 + 0.5 * math.sin(t * 9 + ph)
            ctx.arc(xx, yy, r, 0, 2 * math.pi); ctx.set_source_rgba(1, 0.5, 0.15, 0.25 + 0.45 * fl); ctx.fill()
        # cut flashes
        for tc in (5.0, 9.0, 12.0, 15.0, 18.0):
            if tc <= t < tc + 0.08: fade(ctx, 0.55, (1, 1, 1))
        # red pulse in the final countdown
        if t >= 18.5:
            p = 0.5 + 0.5 * math.sin(t * (6 + (t - 18.5)))
            g = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1200)
            g.add_color_stop_rgba(0, 0.6, 0, 0, 0); g.add_color_stop_rgba(1, 0.6, 0, 0, 0.35 * p)
            ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()

    def overlay(self, ctx, t):
        # cinematic bars
        ctx.set_source_rgba(0, 0, 0, 1); ctx.rectangle(0, 0, W, 70); ctx.fill(); ctx.rectangle(0, H - 70, W, 70); ctx.fill()
        card(ctx, t, 0.0, 5.0, [("DAY 1 OF THE OUTBREAK", 330, 76, RED), ("The city fell in 3 hours.", 410, 50, PALE)])
        card(ctx, t, 1.8, 5.0, [("You are the last one on this street.", 1500, 50, (1, 1, 1))])
        card(ctx, t, 5.0, 9.0, [("THEY HEARD YOU.", 330, 84, RED), ("38 of them. Coming your way.", 410, 50, PALE)])
        card(ctx, t, 6.6, 9.0, [("You have 3 ways out.", 1500, 58, (1, 1, 1))])
        badge(ctx, t, 9.0, 12.0, "A", "THE CAR", "Keys inside. A quarter tank of fuel.")
        badge(ctx, t, 12.0, 15.0, "B", "THE ROOFTOP", "Fire escape. 9 floors up. No way down.")
        badge(ctx, t, 15.0, 18.0, "C", "THE METRO", "Dark tunnels. Something down there is breathing.")
        if 18.0 <= t:
            a = min(1, (t - 18.0) * 4)
            ctx.rectangle(80, 230, W - 160, 300); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill()
            centered(ctx, "A  THE CAR", 320, 62, (1, 1, 1), a)
            centered(ctx, "B  THE ROOFTOP", 405, 62, (1, 1, 1), a)
            centered(ctx, "C  THE METRO", 490, 62, (1, 1, 1), a)
            if t < 25.5:
                left = max(0, int(math.ceil(25.5 - t)))
                frac = (25.5 - t) - math.floor(25.5 - t)
                k = 1 + 0.35 * max(0, frac - 0.7) / 0.3
                ctx.save(); ctx.translate(W / 2, 1150); ctx.scale(k, k)
                ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(300)
                s = str(left); e = ctx.text_extents(s)
                outlined(ctx, s, -e[4] / 2 - e[0], e[3] / 2, 300, RED, 1.0); ctx.restore()
                centered(ctx, "CHOOSE BEFORE THEY REACH YOU", 1480, 56, (1, 1, 1), a)
            else:
                b = min(1, (t - 25.5) * 5)
                centered(ctx, "COMMENT  A,  B  OR  C", 1180, 92, AMBER, b)
                centered(ctx, "Most-liked comment decides Part 2", 1290, 52, (1, 1, 1), b)
                text(ctx, "@chat.decidestv", W / 2, 1390, 44, rgb=PALE, alpha=b, weight="normal")

    def render(self, frames_only=None):
        self.end_t = None
        super().render(frames_only)
        if frames_only: return
        # add groans + distant siren + rain bed on top of the base mix
        path = os.path.join(OUTD, f"{self.name}.mp4")
        wav = os.path.join(OUTD, ".z_extra.wav")
        N = int((self.duration + 1) * SR); tt = np.arange(N) / SR; buf = np.zeros(N, np.float32)
        rng = np.random.default_rng(5)
        rain = rng.standard_normal(N).astype(np.float32); rain = np.convolve(rain, np.ones(6) / 6, mode="same") * 0.05
        buf += rain
        siren = 0.03 * np.sin(2 * np.pi * np.cumsum(650 + 180 * np.sin(2 * np.pi * 0.35 * tt)) / SR) * (tt < 9)
        buf += siren.astype(np.float32)
        for k in range(16):
            t0 = 3.0 + k * 1.4 + rng.uniform(-0.4, 0.4)
            if t0 > 25.0: break
            L = int(SR * rng.uniform(0.9, 1.6)); x = np.arange(L) / SR
            f0 = rng.uniform(70, 120) * (1 - 0.3 * x / x[-1])
            saw = 2 * ((np.cumsum(f0) / SR) % 1) - 1
            nz = rng.standard_normal(L) * 0.6
            s = (saw + nz) * np.clip(np.sin(np.pi * x / x[-1]), 0, 1) ** 1.5
            s = np.convolve(s, np.ones(18) / 18, mode="same")          # muffle
            vol = 0.12 + 0.2 * min(1, t0 / 24)                         # closer over time
            a = int(t0 * SR); e = min(N, a + L); buf[a:e] += (vol * s[:e - a]).astype(np.float32)
        pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
        tmp = path + ".mix.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-i", wav, "-filter_complex",
                        "[0:a][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]", "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, path); os.remove(wav)


if __name__ == "__main__":
    ZombieChoice().render([int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None)
