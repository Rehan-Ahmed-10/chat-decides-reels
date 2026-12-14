"""Shared framework: cairo drawing piped to ffmpeg, synthesized event audio."""
import cairocffi as cairo, numpy as np, subprocess, os, math, wave, random

W, H, FPS = 1080, 1920, 30
SR = 44100
OUT = os.environ.get("REEL_OUT", os.path.join(os.path.dirname(__file__), "out"))
os.makedirs(OUT, exist_ok=True)

BG = (0.04, 0.04, 0.06)
PALETTE = [(1.0, 0.33, 0.33), (1.0, 0.72, 0.2), (0.35, 0.85, 0.45),
           (0.25, 0.65, 1.0), (0.7, 0.45, 1.0), (1.0, 0.45, 0.8),
           (0.2, 0.9, 0.9), (0.95, 0.95, 0.95)]
NAMES = ["RED", "ORANGE", "GREEN", "BLUE", "PURPLE", "PINK", "CYAN", "WHITE"]

def hsv(h, s=0.85, v=1.0):
    import colorsys
    return colorsys.hsv_to_rgb(h % 1.0, s, v)

def text(ctx, s, x, y, size, rgb=(1, 1, 1), weight="bold", align="center", alpha=1.0, shadow=True, maxw=1000):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    if ext[4] > maxw:
        size = size * maxw / ext[4]; ctx.set_font_size(size); ext = ctx.text_extents(s)
    if align == "center":
        tx = x - ext[4] / 2
    elif align == "right":
        tx = x - ext[4]
    else:
        tx = x
    if shadow:
        ctx.set_source_rgba(0, 0, 0, 0.6 * alpha)
        ctx.move_to(tx + 3, y + 3); ctx.show_text(s)
    ctx.set_source_rgba(*rgb, alpha)
    ctx.move_to(tx, y); ctx.show_text(s)

def circle(ctx, x, y, r, rgb, alpha=1.0, fill=True, lw=4):
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgba(*rgb, alpha)
    if fill:
        ctx.fill()
    else:
        ctx.set_line_width(lw); ctx.stroke()

def fade(ctx, amount, rgb=BG):
    ctx.set_source_rgba(*rgb, amount)
    ctx.paint()


class Reel:
    """Subclass: set name, duration, hook, sub; implement setup() and frame(ctx, i, t)."""
    name = "reel"
    duration = 18
    hook = ""
    sub = ""
    trails = False   # if True, persistent surface `self.trail` is available

    def __init__(self):
        self.events = []   # (t, freq, vol, kind)
        import zlib
        sd = zlib.crc32(self.name.encode()) + getattr(self, "seed", 0)
        random.seed(sd); np.random.seed(sd & 0xffffffff)
        self.end_t = None

    def note(self, t, freq, vol=0.5, kind="pluck"):
        if len(self.events) > 4000:
            return
        self.events.append((t, freq, vol, kind))

    def setup(self): pass
    def frame(self, ctx, i, t): raise NotImplementedError

    def overlay(self, ctx, t):
        g = cairo.LinearGradient(0, 0, 0, 380)
        g.add_color_stop_rgba(0, *BG, 0.95); g.add_color_stop_rgba(0.75, *BG, 0.85); g.add_color_stop_rgba(1, *BG, 0)
        ctx.rectangle(0, 0, W, 380); ctx.set_source(g); ctx.fill()
        if self.hook:
            a = min(1.0, t * 3)
            text(ctx, self.hook, W / 2, 200, 72, alpha=a)
        if self.sub:
            text(ctx, self.sub, W / 2, 280, 44, rgb=(0.8, 0.8, 0.85), weight="normal", alpha=min(1, t * 3))

    def render(self, frames_only=None):
        self.setup()
        n = int(self.duration * FPS)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        if self.trails:
            self.trail = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            tc = cairo.Context(self.trail); tc.set_source_rgb(*BG); tc.paint()
            self.tctx = tc
        tmp = os.path.join(OUT, f".{self.name}.tmp.mp4")
        proc = None
        if frames_only is None:
            proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                                     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                                     "-preset", "veryfast", "-crf", os.environ.get("REEL_CRF", "20"), "-pix_fmt", "yuv420p", tmp],
                                    stdin=subprocess.PIPE)
        nf = 0
        for i in range(n):
            t = i / FPS
            if self.end_t is not None and t > self.end_t + 2.8:
                break
            nf += 1
            ctx.set_source_rgb(*BG); ctx.paint()
            self.frame(ctx, i, t)
            self.overlay(ctx, t)
            if proc:
                surf.flush()
                proc.stdin.write(bytes(surf.get_data()))
            elif i in frames_only:
                surf.write_to_png(os.path.join(OUT, f"{self.name}_f{i}.png"))
        if not proc:
            return
        proc.stdin.close(); proc.wait()
        wav = os.path.join(OUT, f".{self.name}.wav")
        self.synth(wav, nf / FPS); self.length = nf / FPS
        final_tmp = os.path.join(OUT, f".{self.name}.final.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                        final_tmp], check=True)
        os.rename(final_tmp, os.path.join(OUT, f"{self.name}.mp4"))
        os.remove(tmp); os.remove(wav)

    def synth(self, path, dur):
        N = int(dur * SR) + SR
        buf = np.zeros(N, np.float32)
        # soft ambient pad so no reel is silent
        tt = np.arange(N) / SR
        if getattr(self, "pad", "calm") == "none":
            pad = np.zeros(N, np.float32)
        elif getattr(self, "pad", "calm") == "comedy":
            beat = 0.5; ph = (tt % beat) / beat
            pad = 0.03 * np.sin(2 * np.pi * 55 * tt) * np.exp(-ph * 8) + 0.012 * np.sin(2 * np.pi * 392 * tt) * (np.floor(tt / beat) % 4 == 2) * np.exp(-ph * 6)
        elif getattr(self, "pad", "calm") == "horror":
            pad = 0.05 * (np.sin(2 * np.pi * 55 * tt) + 0.8 * np.sin(2 * np.pi * 58.3 * tt) + 0.35 * np.sin(2 * np.pi * 77.8 * tt))
            nz = np.random.randn(N).astype(np.float32)
            k = 400; nz = np.convolve(nz, np.ones(k) / k, mode="same") * 0.9
            pad = pad * (0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * tt)) + nz
        else:
            pad = 0.025 * (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt) + 0.4 * np.sin(2 * np.pi * 220.5 * tt))
            pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * tt)
        buf += pad.astype(np.float32)
        cache = {}
        for (t, f, v, kind) in self.events:
            key = (round(f, 1), kind)
            if key not in cache:
                L = int(SR * (0.6 if kind == "pluck" else 0.12 if kind == "tick" else 0.35 if kind == "knock" else 2.5 if kind == "stinger" else 0.5 if kind in ("whoosh", "scratch") else 1.2))
                x = np.arange(L) / SR
                if kind == "tick":
                    s = np.sin(2 * np.pi * f * x) * np.exp(-x * 60)
                elif kind == "bell":
                    s = (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * f * 2.76 * x)) * np.exp(-x * 3.5)
                elif kind == "knock":
                    s = np.sin(2 * np.pi * f * x) * np.exp(-x * 40) + 0.5 * np.random.randn(L) * np.exp(-x * 90)
                elif kind == "stinger":
                    s = sum(np.sin(2 * np.pi * f * r * x) for r in (1, 1.059, 1.122, 1.414, 2.0, 2.12)) / 3 * np.exp(-x * 1.6)
                    s += np.random.randn(L) * np.exp(-x * 6) * 0.6
                elif kind == "whoosh":
                    s = np.random.randn(L) * np.sin(np.pi * x / x[-1]) ** 2
                    s = np.convolve(s, np.ones(30) / 30, mode="same") * 2.5
                elif kind == "boing":
                    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.sin(2 * np.pi * 9 * x) * np.exp(-x * 4))) / SR) * np.exp(-x * 3)
                elif kind == "ding":
                    s = (np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 2.0 * x)) * np.exp(-x * 2.5)
                elif kind == "scratch":
                    s = np.random.randn(L) * np.exp(-x * 6) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14 * x)))
                elif kind == "boom":
                    s = np.sin(2 * np.pi * f * x * (1 - 0.4 * x)) * np.exp(-x * 4)
                else:
                    s = (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2 * f * x)
                         + 0.15 * np.sin(2 * np.pi * 3 * f * x)) * np.exp(-x * 7)
                s[:64] *= np.linspace(0, 1, 64)
                cache[key] = s.astype(np.float32)
            s = cache[key]
            a = int(t * SR)
            b = min(N, a + len(s))
            buf[a:b] += v * 0.35 * s[:b - a]
        vc = getattr(self, "voice_clips", None)
        if vc:
            vb = np.zeros(N, np.float32); mask = np.zeros(N, np.float32)
            for (t0, x) in vc:
                a = int(t0 * SR); e = min(N, a + len(x))
                vb[a:e] += x[:e - a]; mask[a:e] = 1
            k = 4000; mask = np.convolve(mask, np.ones(k) / k, mode="same")
            buf = buf * (1 - 0.45 * mask) + vb * 0.95
        # gentle compression
        buf = np.tanh(buf * 1.4) * 0.85
        pcm = (buf * 32767).astype(np.int16)
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(pcm.tobytes())

# pentatonic scale for pleasant event notes
PENTA = [261.63, 293.66, 329.63, 392.0, 440.0]
def scale_note(k, base_oct=0):
    o, d = divmod(k, 5)
    return PENTA[d] * (2 ** (o + base_oct))
