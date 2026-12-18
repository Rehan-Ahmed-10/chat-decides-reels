"""Shared look for the zombie reel: depth fog from the mist alpha, bloom, teal/orange grade, vignette, grain."""
import cv2, numpy as np, os

def grade(path, W=1080, H=1920, t=0.0, rng=None):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    rgb = im[..., :3].astype(np.float32) / 65535.0
    mp = os.path.join(os.path.dirname(path), "m" + os.path.basename(path)[1:])
    mist = cv2.imread(mp, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535.0
    if mist.ndim == 3: mist = mist[..., 0]
    # sRGB-encoded "Standard" output -> back to linear mist value
    mist = np.where(mist <= 0.04045, mist / 12.92, ((mist + 0.055) / 1.055) ** 2.4)
    rgb = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_CUBIC); mist = cv2.resize(mist, (W, H))
    # depth fog: warm near the burning horizon (top of frame), cold lower down
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    fogc = (np.array([0.10, 0.17, 0.30], np.float32)[None, None] * (1 - yy[..., None]) +
            np.array([0.10, 0.12, 0.14], np.float32)[None, None] * yy[..., None])          # BGR
    f = (np.clip(mist, 0, 1) ** 1.3 * 0.8)[..., None]
    # fog scatters light: add blurred image into fog
    glow = cv2.GaussianBlur(rgb, (0, 0), 25)
    rgb = rgb * (1 - f) + (fogc * 0.45 + glow * 0.55) * f
    # bloom
    hi = np.clip(rgb - 0.55, 0, None)
    rgb += cv2.GaussianBlur(hi, (0, 0), 8) * 0.9 + cv2.GaussianBlur(hi, (0, 0), 40) * 0.8
    # grade: crush blacks a bit, teal shadows, orange highlights
    lum = rgb.mean(axis=2, keepdims=True)
    rgb = rgb + (np.array([0.035, 0.02, -0.01], np.float32) * (1 - np.clip(lum * 2, 0, 1)))
    rgb = (rgb - 0.015) * 1.08
    rgb = np.clip(rgb, 0, None); rgb = rgb / (1 + rgb * 0.25) * 1.2
    # vignette
    xx = np.linspace(-1, 1, W, dtype=np.float32)[None]; y2 = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    rgb *= (1 - 0.45 * np.clip((xx ** 2 * 0.9 + y2 ** 2 * 0.6), 0, 1))[..., None]
    # grain
    rng = rng or np.random.default_rng(int(t * 1000))
    g = rng.normal(0, 0.022, (H // 2, W // 2)).astype(np.float32)
    rgb += cv2.resize(g, (W, H))[..., None]
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
