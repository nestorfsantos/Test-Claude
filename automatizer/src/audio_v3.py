"""Automatizer v3 (Save the Cat, 45 s): música instrumental que sigue el arco de la historia. 120 BPM, compás = 2 s."""
import sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "reel" / "src"))  # antes que src/ (allí hay otro audio.py)
import audio as L  # noqa: E402
import audio_v2 as V  # noqa: E402  (bombo, caja, impactos, guitarra distorsionada)
import pyloudnorm as pyln  # noqa: E402

SR = L.SR; DUR = 45.0; N = int(SR * DUR); BEAT = 0.5; BAR = 2.0
B = dict(open=0, theme=4, setup=6, catalyst=10, debate=13, break2=16, bstory=18, fun=20, mid=28, bad=30, dark=34, break3=36, finale=38, final=43)
tt = np.arange(N) / SR
rng = np.random.default_rng(5)
hz = L.hz
ROOTS = [45, 41, 36, 43]


def ramp(a, b): return np.clip((tt - a) / (b - a), 0, 1)
def win(a, b, f=0.15): return ramp(a - f, a) * (1 - ramp(b - f, b))


def main():
    pad = np.zeros(N); drums = np.zeros(N); bass = np.zeros(N); gtr = np.zeros(N); lead = np.zeros(N); fx = np.zeros(N); pulse = np.zeros(N)
    for bar in range(int(DUR / BAR) + 1):
        t0 = bar * BAR; root = ROOTS[bar % 4]
        n = int(BAR * SR); x = np.arange(n) / SR
        chord = [root + 12, root + 19, root + 24, root + 28 if bar % 4 != 3 else root + 26]
        s = sum(np.sin(2 * np.pi * hz(m) * x + 0.3 * np.sin(2 * np.pi * 0.25 * x)) for m in chord)
        L.place(pad, s * np.minimum(1, np.minimum(x / 0.4, (BAR - x) / 0.4)), t0, 0.05)
        for e in range(8):  # pulso electrónico sobrio (corcheas)
            n2 = int(BEAT / 2 * SR); x2 = np.arange(n2) / SR
            L.place(pulse, np.sin(2 * np.pi * hz(root + 24) * x2) * np.exp(-x2 / 0.06), t0 + e * BEAT / 2, 0.12 if e % 2 else 0.18)
    pad = L.reverb(pad, 3.0, 0.4, 6)
    # batería: entra en el acto 2, se va en los malos/noche oscura, vuelve en el final
    for b in range(int(DUR / BEAT)):
        t0 = b * BEAT
        full = (B["break2"] <= t0 < B["bad"]) or (B["finale"] <= t0 < DUR - 1.5)
        half = (B["catalyst"] <= t0 < B["break2"]) or (B["bad"] <= t0 < B["dark"])
        if full:
            L.place(drums, V.kick(), t0, 0.9)
            if b % 2: L.place(drums, V.snare(), t0, 0.5)
            L.place(drums, V.hat(), t0 + BEAT / 2, 0.2); L.place(drums, V.hat(), t0 + BEAT / 4, 0.1); L.place(drums, V.hat(), t0 + 3 * BEAT / 4, 0.1)
        elif half and b % 2 == 0:
            L.place(drums, V.kick(), t0, 0.6)
    for start in (B["break2"] - 1.0, B["finale"] - 1.0):  # redobles
        for i in range(16): L.place(drums, V.snare(), start + i * BEAT / 4, 0.1 + 0.03 * i)
    # bajo con bombeo en las secciones fuertes
    pump = np.ones(N)
    for e in range(int(DUR / (BEAT / 2))):
        t0 = e * BEAT / 2; root = ROOTS[int(t0 // BAR) % 4]
        n = int(BEAT / 2 * SR); x = np.arange(n) / SR; f = hz(root - 12)
        L.place(bass, L.lp(2 * ((f * x) % 1) - 1 + 0.5 * (2 * ((f * 1.005 * x) % 1) - 1), 700) * np.exp(-x / 0.2), t0, 0.5)
    for b in range(int(DUR / BEAT)):
        i = int(b * BEAT * SR); n = int(0.25 * SR); j = min(N, i + n); pump[i:j] = 0.3 + 0.7 * (np.arange(j - i) / n) ** 0.6
    bass = np.tanh(bass * 2) * pump
    # guitarras distorsionadas en «diversión y juegos» y en el final
    pattern = [0, 0.75, 1.5, 2.0, 2.75, 3.0, 3.5]
    for bar in range(int(DUR / BAR)):
        t0 = bar * BAR
        if not ((B["fun"] <= t0 < B["bad"]) or (B["finale"] <= t0 < B["final"] + 1)): continue
        for j, p in enumerate(pattern):
            L.place(gtr, V.power_chord(ROOTS[bar % 4], 0.35, seed=bar * 10 + j), t0 + p * BEAT, 0.42)
    L.place(gtr, V.power_chord(45, 2.6, 990), B["final"] + 1.0, 0.5)
    # motivo de guitarra: limpio al inicio (tema), oscuro en la noche, saturado en el final
    riff = [(57, 0, 0.5), (60, 0.5, 0.5), (62, 1.0, 0.5), (64, 1.5, 1.0), (67, 2.5, 0.5), (64, 3.0, 1.5)]
    for t0, drive in ((B["theme"], 1.0), (B["break2"], 2.0), (B["finale"], 3.0)):
        for k, (m, b, d) in enumerate(riff):
            s = L.ks_pluck(hz(m), d * BEAT + 0.7, 0.6, seed=700 + k)
            L.place(lead, np.tanh(s * drive) * 0.5, t0 + b * BEAT, 0.5)
    for k, (m, b, d) in enumerate([(64, 0, 1.0), (62, 1.0, 1.0), (57, 2.0, 2.0)]):  # noche oscura
        L.place(lead, L.ks_pluck(hz(m), d * BEAT + 1.2, 0.3, seed=800 + k) * 0.6, B["dark"] + b * BEAT, 0.5)
    dl = int(BEAT * 0.75 * SR); e = np.zeros_like(lead); e[dl:] = lead[:-dl] * 0.35; lead = L.reverb(lead + e, 2.0, 0.28, 7)
    # efectos de historia
    for h in (B["catalyst"], B["break2"], B["fun"], B["mid"], B["finale"]):
        L.place(fx, V.boom(), h, 0.6 if h in (B["break2"], B["finale"]) else 0.4); L.place(fx, L.whoosh(0.35, int(h)), h - 0.3, 0.3)
    L.place(fx, V.riser(1.9), B["break2"] - 2.0, 0.3)
    L.place(fx, V.riser(2.0), B["break3"], 0.45)
    for i, d in enumerate((0.2, 1.0, 1.9)): L.place(fx, L.pop(820), B["catalyst"] + d, 0.2)          # mensajes del cliente
    for i, d in enumerate((-0.4, 0.1, 1.0)): L.place(fx, L.pop(700 + i * 60), B["bstory"] + d, 0.15)
    for i in range(40): L.place(fx, L.pop(800 + (i * 37) % 400), B["fun"] + 0.6 + (B["mid"] - 0.5 - B["fun"] - 0.6) * ((i * 17 % 40) / 40), 0.05)
    L.place(fx, L.chime(880) * 0.6 + L.chime(1318.5) * 0.4, B["mid"], 0.2)
    for i in range(4): L.place(fx, V.soft_hit(70) if hasattr(V, "soft_hit") else L.soft_hit(70), B["bad"] + 0.7 + i * 0.6, 0.35)
    L.place(fx, L.paper(0.6, seed=3), B["theme"] + 0.05, 0.25); L.place(fx, L.paper(0.6, seed=4), B["break3"] - 0.3, 0.25)
    L.place(fx, L.phone_pickup(7), B["final"] + 0.8, 0.25)
    # arreglo por secciones
    g_pad = 1 - 0.5 * win(B["fun"], B["bad"]) - 0.4 * win(B["finale"], DUR)
    g_pulse = 0.6 * win(0, B["setup"], 0.01) + win(B["setup"], B["dark"]) * (1 - 0.5 * win(B["bstory"], B["bad"])) + win(B["finale"], B["final"] + 1.5)
    g_bass = 0.45 * win(B["catalyst"], B["break2"]) + win(B["break2"], B["bad"]) + 0.6 * win(B["bad"], B["dark"]) + win(B["finale"], DUR - 1.0)
    mix = pad * g_pad + pulse * g_pulse + drums * 0.9 + bass * 0.55 * g_bass + gtr * 0.55 + lead * 0.6 + fx
    mix *= 1 + 0.9 * win(0, B["catalyst"], 0.01)  # apertura con presencia (que no pasen de largo)
    mix *= 1 - 0.5 * win(B["dark"], B["break3"])  # noche oscura: casi silencio
    mix *= 1 - ramp(DUR - 0.9, DUR - 0.05)
    loud = pyln.Meter(SR).integrated_loudness(np.stack([mix, mix], 1))
    g = 10 ** ((-13 - loud) / 20); mix = np.tanh(mix * g / 0.9) * 0.9
    wide = np.roll((gtr * 0.55 + lead * 0.4 + pad * 0.5) * g * 0.35, int(0.014 * SR))
    st = np.clip(np.stack([mix + wide, mix - wide], 1), -0.98, 0.98)
    with wave.open(str(ROOT / "build" / "mix_v3.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print("mezcla v3:", round(pyln.Meter(SR).integrated_loudness(st), 1), "LUFS")
    for a, b2 in ((0, 10), (10, 16), (16, 20), (20, 30), (30, 34), (34, 36), (36, 38), (38, 45)):
        seg = st[int(a * SR):int(b2 * SR), 0]; print(f"  {a:>2}-{b2:<2}s {20*np.log10(np.sqrt(np.mean(seg**2))+1e-9):6.1f} dB")


if __name__ == "__main__":
    main()
