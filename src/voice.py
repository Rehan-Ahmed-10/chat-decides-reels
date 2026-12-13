"""Narration with fear effects: normal narrator, ghost whisper, creepy imitation, shaky/tense, demonic scare."""
import numpy as np, wave, io, os, re, hashlib
from scipy.signal import fftconvolve, stft, istft, butter, sosfilt

SR = 44100
VDIR = "/home/claude/voices"
_k = None
CACHE = "/home/claude/voices/cache_k"; os.makedirs(CACHE, exist_ok=True)

def tts(text, voice="bm_george", speed=0.9):
    """Kokoro speech, float32 mono at SR."""
    global _k
    key = hashlib.md5(f"{text}|{voice}|{speed}".encode()).hexdigest()
    p = f"{CACHE}/{key}.npy"
    if os.path.exists(p): return np.load(p)
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro(f"{VDIR}/kokoro-v1.0.onnx", f"{VDIR}/voices-v1.0.bin")
    a, sr = _k.create(text, voice=voice, speed=speed, lang="en-gb" if voice[1] == "f" or voice[0] == "b" else "en-us")
    x = resample(a.astype(np.float32), SR / sr)
    np.save(p, x); return x

def resample(x, factor):
    """Stretch by factor (factor>1 = longer and lower pitch)."""
    n = int(len(x) * factor)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)

def octave_down(text, voice, speed):
    """Same line an octave lower at the same duration (render 2x faster, then stretch 2x)."""
    return resample(tts(text, voice, speed * 2), 2.0)

def fit(y, n):
    y = y[:n]; return np.pad(y, (0, n - len(y)))

def reverb(x, secs=1.8, wet=0.35, seed=0):
    rng = np.random.default_rng(seed)
    n = int(SR * secs); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 3.2); ir[0] = 0
    ir /= np.sqrt((ir ** 2).sum())
    y = fftconvolve(x, ir)[: len(x) + n]
    out = np.zeros(len(y), np.float32); out[: len(x)] += x * (1 - wet)
    return (out + y * wet * 0.6).astype(np.float32)

def whisperize(x):
    f, t, Z = stft(x, SR, nperseg=1024)
    ph = np.exp(1j * np.random.uniform(0, 2 * np.pi, Z.shape))
    _, y = istft(np.abs(Z) * ph, SR, nperseg=1024)
    sos = butter(2, 900, "highpass", fs=SR, output="sos")
    y = sosfilt(sos, y)[: len(x)]
    return np.pad(y, (0, len(x) - len(y))).astype(np.float32)

def tremble(x, depth=0.25, rate=7.0, wobble=0.0025):
    t = np.arange(len(x)) / SR
    idx = np.clip(np.arange(len(x)) + wobble * SR * np.sin(2 * np.pi * 5.3 * t), 0, len(x) - 1)
    y = np.interp(idx, np.arange(len(x)), x)
    return (y * (1 - depth + depth * np.sin(2 * np.pi * rate * t))).astype(np.float32)

def norm(x, peak=0.9):
    m = np.abs(x).max() + 1e-9
    return (x / m * peak).astype(np.float32)

def say(text, style, voice="bm_george"):
    """style: narr | tense | ghost | imitate | scare. Effects kept light so the voice stays natural."""
    clean = re.sub(r"[*\"]", "", text)
    if style == "narr":
        x = reverb(tts(clean, voice, 0.92), 1.2, 0.14)
    elif style == "tense":
        x = reverb(tremble(tts(clean, voice, 0.86), 0.05, 5.0, 0.0), 1.5, 0.22)
    elif style == "ghost":
        base = tts(clean, voice, 0.8)
        x = reverb(base + 0.25 * whisperize(base), 2.2, 0.38)
    elif style == "imitate":
        base = tts(clean, voice, 0.78)
        x = base + 0.3 * whisperize(base) + 0.16 * fit(octave_down(clean, voice, 0.78), len(base))
        x = reverb(x, 2.4, 0.42)
    else:
        base = tts(clean, voice, 0.86)
        x = np.tanh((base + 0.3 * fit(octave_down(clean, voice, 0.86), len(base))) * 1.3)
        x = reverb(x, 1.8, 0.32)
    return norm(x, 0.95 if style == "scare" else 0.85)
