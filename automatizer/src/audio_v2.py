"""Automatizer v2: pista instrumental potente de 17 s a 120 BPM, sin narración.
Secciones (compás = 2 s): intro 0–2 · golpe 2 · def 4 · demanda 6–10 · auto 10 · quiebre 12–14 · golpe final 14."""
import sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "reel" / "src"))
import audio as L  # noqa: E402
import pyloudnorm as pyln  # noqa: E402

SR = L.SR; DUR = 17.0; N = int(SR * DUR); BEAT = 0.5; BAR = 2.0
tt = np.arange(N) / SR
rng = np.random.default_rng(11)
hz = L.hz
HITS = [2.0, 4.0, 6.0, 8.0, 10.0, 14.0]
ROOTS = [45, 41, 36, 43]  # A, F, C, G (una por compás)


def ramp(a, b):
    return np.clip((tt - a) / (b - a), 0, 1)


def kick():
    n = int(0.45 * SR); x = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(45 + 140 * np.exp(-x / 0.025)) / SR) * np.exp(-x / 0.22)
    click = L.bp(rng.standard_normal(n), 2000, 8000) * np.exp(-x / 0.003) * 0.5
    return np.tanh((body + click) * 1.8)


def snare():
    n = int(0.3 * SR); x = np.arange(n) / SR
    s = L.bp(rng.standard_normal(n), 1200, 7000) * np.exp(-x / 0.09) + np.sin(2 * np.pi * 190 * x) * np.exp(-x / 0.05) * 0.7
    return np.tanh(s * 1.5)


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); x = np.arange(n) / SR
    return L.hp(rng.standard_normal(n), 8000) * np.exp(-x / (0.06 if open_ else 0.012))


def boom():
    n = int(2.2 * SR); x = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(32 + 70 * np.exp(-x / 0.08)) / SR) * np.exp(-x / 0.8)
    s += L.lp(rng.standard_normal(n), 3000) * np.exp(-x / 0.25) * 0.5
    return np.tanh(s * 1.4)


def riser(dur):
    n = int(dur * SR); x = np.arange(n) / SR; k = x / dur
    out = np.zeros(n); noise = rng.standard_normal(n)
    for a in range(0, n, 2048):
        f = 400 + 7000 * (a / n) ** 2; seg = noise[a:a + 2048]; out[a:a + len(seg)] = L.bp(seg, f * 0.7, min(f * 1.5, 20000), 1)
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * k ** 2) / SR) * 0.3
    return (out / (np.max(np.abs(out)) + 1e-9) + tone) * k ** 2


def power_chord(root, dur, seed):
    """Acorde de quinta con guitarra eléctrica distorsionada (Karplus-Strong + saturación)."""
    s = sum(L.ks_pluck(hz(root + iv), dur + 0.1, 0.8, seed=seed + j) for j, iv in enumerate((12, 19, 24)))
    s = np.tanh(s * 6) * 0.6
    s = L.lp(s, 4500)
    return s * L.env_ad(len(s), 0.003, dur * 0.9)


def main():
    drums = np.zeros(N); bass = np.zeros(N); gtr = np.zeros(N); lead = np.zeros(N); fx = np.zeros(N); pad = np.zeros(N)
    # --- batería ---
    for b in range(int(DUR / BEAT)):
        t0 = b * BEAT
        if t0 < 2.0:            # intro: bombo cada negra después del primer tiempo, redoble creciente
            if t0 >= 0.5: L.place(drums, kick(), t0, 0.5)
            continue
        if 12.0 <= t0 < 14.0:   # quiebre: sin batería
            continue
        L.place(drums, kick(), t0, 0.9)
        if b % 2 == 1: L.place(drums, snare(), t0, 0.55)
        L.place(drums, hat(), t0 + BEAT / 2, 0.22)
        L.place(drums, hat(), t0 + BEAT / 4, 0.12); L.place(drums, hat(), t0 + 3 * BEAT / 4, 0.12)
        if b % 8 == 7: L.place(drums, hat(True), t0 + BEAT / 2, 0.25)
    for i in range(16):         # redobles que empujan a los golpes
        for start in (1.0, 13.0):
            L.place(drums, snare(), start + i * BEAT / 4 * (1 - i / 40), 0.12 + 0.03 * i)
    # --- bajo con bombeo (sidechain al bombo) ---
    for e in range(int(DUR / (BEAT / 2))):
        t0 = e * BEAT / 2; root = ROOTS[int(t0 // BAR) % 4]
        n = int(BEAT / 2 * SR); x = np.arange(n) / SR; f = hz(root - 12)
        saw = 2 * ((f * x) % 1) - 1 + 0.5 * (2 * ((f * 1.005 * x) % 1) - 1)
        L.place(bass, L.lp(saw, 700, 2) * np.exp(-x / 0.2), t0, 0.5)
    pump = np.ones(N)
    for b in range(int(DUR / BEAT)):
        t0 = b * BEAT
        if t0 >= 2.0 and not (12.0 <= t0 < 14.0):
            i = int(t0 * SR); n = int(0.25 * SR); j = min(N, i + n); pump[i:j] = 0.25 + 0.75 * (np.arange(j - i) / n) ** 0.6
    bass = np.tanh(bass * 2) * pump * (0.5 + 0.5 * ramp(1.9, 2.0))
    # --- guitarras: acordes de quinta en patrón sincopado ---
    pattern = [0, 0.75, 1.5, 2.0, 2.75, 3.0, 3.5]  # en negras dentro del compás
    for bar in range(1, 8):
        t0 = bar * BAR
        if bar == 6: continue  # quiebre
        root = ROOTS[bar % 4]
        for j, p in enumerate(pattern):
            L.place(gtr, power_chord(root, 0.35 if j < len(pattern) - 1 else 0.6, seed=bar * 10 + j), t0 + p * BEAT, 0.45)
    # acorde largo en el quiebre y en el final
    L.place(gtr, power_chord(41, 1.9, 900), 12.0, 0.35)
    L.place(gtr, power_chord(45, 2.8, 901), 14.0, 0.6)
    # --- riff principal (motivo western eléctrico, con saturación) ---
    riff = [(57, 0, 0.5), (60, 0.5, 0.5), (62, 1.0, 0.5), (64, 1.5, 1.0), (67, 2.5, 0.5), (64, 3.0, 1.0)]
    for t0 in (0.0, 6.0, 14.0):
        for k, (m, b, d) in enumerate(riff):
            s = L.ks_pluck(hz(m), d * BEAT + 0.6, 0.7, seed=500 + k)
            L.place(lead, np.tanh(s * 3) * 0.5, t0 + b * BEAT, 0.5)
    d = int(BEAT * 0.75 * SR); e = np.zeros_like(lead); e[d:] = lead[:-d] * 0.35; lead = L.reverb(lead + e, 1.8, 0.25, 4)
    # pad del quiebre
    n = int(2.0 * SR); x = np.arange(n) / SR
    L.place(pad, sum(np.sin(2 * np.pi * hz(m) * x) for m in (53, 57, 60, 64)) * np.minimum(1, x / 0.4), 12.0, 0.08)
    pad = L.reverb(pad, 2.5, 0.4, 5)
    # --- efectos: subidas, impactos, barridos ---
    L.place(fx, riser(1.9), 0.1, 0.35)
    L.place(fx, riser(1.9), 12.1, 0.45)
    for h in HITS:
        L.place(fx, boom(), h, 0.7 if h in (2.0, 14.0) else 0.45)
        L.place(fx, L.whoosh(0.35, int(h * 10)), h - 0.3, 0.35)
    for i in range(5):  # avisos del teléfono
        L.place(fx, L.pop(900 + i * 60), 8.25 + i * 0.3, 0.2)
    for i in range(5):  # tareas que se marcan
        L.place(fx, L.pop(700 + i * 80), 10.1 + i * 0.3, 0.18)
    L.place(fx, L.chime(880) * 0.6 + L.chime(1318.5) * 0.4, 11.55, 0.22)

    mix = drums * 0.9 + bass * 0.55 + gtr * 0.55 + lead * 0.55 + pad + fx
    # quiebre filtrado y cierre
    mix = mix * (1 - ramp(16.2, 16.95))
    loud = pyln.Meter(SR).integrated_loudness(np.stack([mix, mix], 1))
    g = 10 ** ((-12.5 - loud) / 20); mix = np.tanh(mix * g / 0.9) * 0.9  # potente, con techo
    wide = np.roll((gtr * 0.55 + lead * 0.4) * g * 0.35, int(0.014 * SR))
    st = np.clip(np.stack([mix + wide, mix - wide], 1), -0.98, 0.98)
    with wave.open(str(ROOT / "build" / "mix_v2.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    out = pyln.Meter(SR).integrated_loudness(st)
    print("mezcla v2:", round(out, 1), "LUFS; pico", round(float(np.max(np.abs(st))), 3))


if __name__ == "__main__":
    main()
