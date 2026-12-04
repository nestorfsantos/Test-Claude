"""Música y sonido para «Automatizer» (17 s). Reutiliza la librería de síntesis del reel."""
import json, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "reel" / "src"))
import audio as L  # noqa: E402
import pyloudnorm as pyln  # noqa: E402

SR = L.SR; DUR = 17.0; N = int(SR * DUR)
T = json.load(open(ROOT / "build" / "cuts.json"))
VT = json.load(open(ROOT / "build" / "vo_timing.json")); LN = {l["id"]: l for l in VT["lines"]}
rng = np.random.default_rng(3)
tt = np.arange(N) / SR

def music():
    BEAT = L.BEAT; BAR = L.BAR
    pad = np.zeros(N); bass = np.zeros(N); drums = np.zeros(N); gtr = np.zeros(N)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    for b in range(int(DUR / BAR) + 2):
        t0 = b * BAR; ch = chords[b % 4]; n = int(BAR * SR); x = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * L.hz(c) * x) + 0.3 * np.sin(2 * np.pi * L.hz(c + 12) * x) for c in ch)
        L.place(pad, s * np.minimum(1, np.minimum(x / 0.3, (BAR - x) / 0.3)), t0, 0.06)
        for e in range(8):
            n2 = int(BEAT / 2 * SR); x2 = np.arange(n2) / SR; f = L.hz(ch[0] - 24)
            L.place(bass, L.lp(2 * ((f * x2) % 1) - 1, 450) * np.exp(-x2 / 0.12), t0 + e * BEAT / 2, 0.35 if e % 2 == 0 else 0.22)
        for q in range(4):
            tq = t0 + q * BEAT
            if q in (0, 2):
                n3 = int(0.35 * SR); x3 = np.arange(n3) / SR
                L.place(drums, np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-x3 / 0.03)) / SR) * np.exp(-x3 / 0.12), tq, 0.55)
            n4 = int(0.06 * SR); L.place(drums, L.hp(rng.standard_normal(n4), 7000) * np.exp(-np.arange(n4) / SR / 0.012), tq + BEAT / 2, 0.1)
            if q in (1, 3):
                n5 = int(0.2 * SR); L.place(drums, L.bp(rng.standard_normal(n5), 900, 3500) * np.exp(-np.arange(n5) / SR / 0.05), tq, 0.1)
    L.guitar_motif(LN["a"]["end"] + 0.05, gtr, 0.6, 0)   # guitarra tras la primera frase
    L.guitar_motif(T["S6"] + 0.1, gtr, 0.6, 2)            # resolución en el cierre
    gtr = L.reverb(gtr, 2.0, 0.3, 2); pad = L.reverb(pad, 2.5, 0.35, 3)
    ramp = lambda a, b: np.clip((tt - a) / (b - a), 0, 1)
    dg = 0.35 + 0.65 * ramp(T["S2"], T["S2"] + 0.2)
    dg *= 1 - 0.7 * ramp(T["S6"], T["S6"] + 0.6)
    m = pad + bass * (0.4 + 0.6 * ramp(T["S3"], T["S3"] + 0.3)) * (1 - 0.6 * ramp(T["S6"], T["S6"] + 0.6)) + drums * dg + gtr
    return m * (1 - ramp(DUR - 0.9, DUR - 0.1))

def main():
    vo = np.load(ROOT / "build" / "vo.npy"); vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    vo = vo + 0.25 * L.lp(vo, 220) + 0.12 * L.bp(vo, 2500, 5000)
    venv = np.clip(np.convolve(np.abs(vo), np.ones(5760) / 5760, mode="same") / 0.05, 0, 1)
    mus = music() * 0.42 * (1 - 0.55 * venv)
    fx = np.zeros(N)
    L.place(fx, L.paper(0.5, seed=1), 0.0, 0.25)
    for c in ("S2", "S4", "S6"):
        L.place(fx, L.whoosh(0.4, 9), T[c] - 0.2, 0.3)
    L.place(fx, L.soft_hit(85), T["NAME"] + 0.05, 0.45)
    L.place(fx, L.pop(650), T["COM"], 0.12); L.place(fx, L.pop(720), T["ADM"], 0.12)
    a = T["S4"] + 0.25
    for i in range(7):
        L.place(fx, L.key_clack(30 + i, 0.4), a + 0.15 + i * 0.32, 0.18); L.place(fx, L.pop(900 + i * 40), a + 0.22 + i * 0.32, 0.06)
    L.place(fx, L.chime(880) * 0.7 + L.chime(1318.5) * 0.3, T["SOLOS"] + 0.35, 0.16)
    L.place(fx, L.pop(760), T["CRIT"], 0.1)
    L.place(fx, L.phone_pickup(7), T["SIGA"], 0.25)
    mix = vo + mus + fx
    loud = pyln.Meter(SR).integrated_loudness(np.stack([mix, mix], 1))
    g = 10 ** ((-14.5 - loud) / 20); mix *= g
    mix = np.tanh(mix / 0.89) * 0.89 if np.max(np.abs(mix)) > 0.89 else mix
    side = np.roll(mus * 0.3 * g, int(0.012 * SR)); st = np.stack([mix + side * 0.5, mix - side * 0.5], 1)
    st = np.clip(st, -0.98, 0.98)
    with wave.open(str(ROOT / "build" / "mix.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print("loudness", round(loud, 1), "-> -14.5 LUFS")

if __name__ == "__main__":
    main()
