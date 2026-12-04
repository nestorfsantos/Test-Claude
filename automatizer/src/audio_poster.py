"""Entrada sonora del póster (4 s) + pista de la versión Save the Cat = mezcla de 49 s."""
import sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "reel" / "src"))  # antes que src/ (allí hay otro audio.py)
import audio as L  # noqa: E402
import audio_v2 as V  # noqa: E402

SR = L.SR; P = 4.0; N = int(P * SR); tt = np.arange(N) / SR
rng = np.random.default_rng(21)
s = np.zeros(N)
f = L.hz(33)  # dron grave en La
drone = L.lp(2 * ((f * tt) % 1) - 1 + 2 * ((f * 1.007 * tt) % 1) - 1, 260) * np.minimum(1, tt / 0.6)
s += drone * 0.25
L.place(s, V.riser(0.9), 0.08, 0.35)
L.place(s, V.boom(), 1.0, 0.85)                            # golpe del título
n = int(1.2 * SR); x = np.arange(n) / SR                    # brillo que recorre las letras
L.place(s, L.hp(rng.standard_normal(n), 6000) * np.sin(np.pi * x / x[-1]) ** 2 * 0.25 + np.sin(2 * np.pi * 2637 * x) * np.exp(-x / 0.5) * 0.08, 1.35, 1.0)
for k, (m, b, d) in enumerate([(57, 0, 0.5), (60, 0.5, 0.5), (64, 1.0, 1.5)]):   # guiño del motivo de guitarra
    L.place(s, L.ks_pluck(L.hz(m), d * 0.5 + 0.8, 0.5, seed=950 + k) * 0.5, 2.0 + b * 0.5, 0.5)
L.place(s, L.whoosh(0.45, 33), 3.5, 0.3)
s = L.reverb(s, 2.5, 0.3, 9) * (1 - np.clip((tt - 3.55) / 0.4, 0, 1) * 0.85)
s = np.tanh(s * 1.3) * 0.75

with wave.open(str(ROOT / "build" / "mix_v3.wav"), "rb") as w:
    v3 = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768
st = np.concatenate([np.stack([s, s], 1), v3])
with wave.open(str(ROOT / "build" / "mix_v4.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -0.98, 0.98) * 32767).astype(np.int16).tobytes())
print("mezcla v4:", round(len(st) / SR, 2), "s")
