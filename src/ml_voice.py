"""Malayalam speech with AI4Bharat Indic-TTS (FastPitch + HiFi-GAN), cached, returned at 44.1 kHz."""
import numpy as np, os, hashlib, warnings
warnings.filterwarnings("ignore")
D = "/home/claude/voices/ml"; CACHE = "/home/claude/voices/cache_ml"; os.makedirs(CACHE, exist_ok=True)
_s = None

def tts(text, speaker="male"):
    global _s
    key = hashlib.md5(f"{text}|{speaker}".encode()).hexdigest(); p = f"{CACHE}/{key}.npy"
    if os.path.exists(p): return np.load(p)
    if _s is None:
        from TTS.utils.synthesizer import Synthesizer
        _s = Synthesizer(tts_checkpoint=f"{D}/fastpitch/best_model.pth", tts_config_path=f"{D}/fastpitch/config_local.json",
                         tts_speakers_file=f"{D}/fastpitch/speakers.pth", vocoder_checkpoint=f"{D}/hifigan/best_model.pth",
                         vocoder_config=f"{D}/hifigan/config.json", use_cuda=False)
    w = np.array(_s.tts(text, speaker_name=speaker), np.float32)
    sr = _s.output_sample_rate; n = int(len(w) * 44100 / sr)
    x = np.interp(np.linspace(0, len(w) - 1, n), np.arange(len(w)), w).astype(np.float32)
    np.save(p, x); return x
