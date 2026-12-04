"""Música original, diseño sonoro y mezcla. Todo sintetizado; tiempos desde build/cuts.json y vo_timing.json."""
import json
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import pyloudnorm as pyln

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "build"
SR = 48000
DUR = 90.0
N = int(SR * DUR)
try:
    T = json.load(open(B / "cuts.json"))
    VT = json.load(open(B / "vo_timing.json"))
    LN = {l["id"]: l for l in VT["lines"]}
except FileNotFoundError:  # importado como librería
    T, VT, LN = {}, {"lines": []}, {}
rng = np.random.default_rng(7)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def place(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    if i < 0:
        sig = sig[-i:]; j = min(len(buf), len(sig)); i = 0
    buf[i:j] += sig[: j - i] * gain


def env_ad(n, a, d):
    e = np.ones(n)
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    t = np.arange(n - na) / SR
    e[na:] = np.exp(-t / d)
    return e


def reverb(x, secs=1.6, mix=0.25, seed=1):
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = r.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / secs)
    ir = lp(ir, 6000)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(x, ir)[: len(x)]
    return x * (1 - mix) + wet * mix * 1.2


# ---------------- efectos ----------------
def paper(dur=0.5, dens=900, bright=1.0, seed=0):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    imp = np.zeros(n)
    k = int(dens * dur)
    idx = r.integers(0, n, k)
    imp[idx] = r.standard_normal(k) * r.random(k) ** 2
    crack = fftconvolve(imp, np.exp(-np.arange(int(0.004 * SR)) / (0.0008 * SR)))[:n]
    hiss = r.standard_normal(n) * 0.08
    s = bp(crack + hiss, 900, 7500 * bright)
    e = np.sin(np.linspace(0, np.pi, n)) ** 0.7
    return s * e / (np.max(np.abs(s)) + 1e-9)


def whoosh(dur=0.6, seed=3):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    x = r.standard_normal(n)
    out = np.zeros(n)
    for a in range(0, n, 1024):
        f = 300 + 2500 * np.sin(np.pi * a / n)
        seg = x[a:a + 1024]
        out[a:a + len(seg)] = bp(seg, f * 0.6, f * 1.6, 1)
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return out * e / (np.max(np.abs(out)) + 1e-9)


def key_clack(seed=4, heavy=1.0):
    r = np.random.default_rng(seed)
    n = int(0.12 * SR); t = np.arange(n) / SR
    click = bp(r.standard_normal(n), 1800, 6000) * np.exp(-t / 0.006)
    thump = np.sin(2 * np.pi * 140 * t) * np.exp(-t / 0.025) * 0.8 * heavy
    rel = np.zeros(n); m = int(0.07 * SR)
    rel[m:] = bp(r.standard_normal(n - m), 2000, 5000) * np.exp(-np.arange(n - m) / SR / 0.004) * 0.4
    s = click + thump + rel
    return s / np.max(np.abs(s))


def tick(seed=5, f=3200):
    r = np.random.default_rng(seed)
    n = int(0.05 * SR); t = np.arange(n) / SR
    s = bp(r.standard_normal(n), f * 0.7, f * 1.4) * np.exp(-t / 0.004) + np.sin(2 * np.pi * f * t) * np.exp(-t / 0.01) * 0.5
    return s / np.max(np.abs(s))


def chime(f=880):
    n = int(2.0 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d) for m, a, d in [(1, 1, 0.9), (2.76, 0.35, 0.35), (5.4, 0.15, 0.15), (2, 0.2, 0.5)])
    s *= env_ad(n, 0.003, 10)
    return s / np.max(np.abs(s))


def phone_pickup(seed=6):
    r = np.random.default_rng(seed)
    n = int(0.35 * SR); t = np.arange(n) / SR
    click = bp(r.standard_normal(n), 900, 4000) * np.exp(-t / 0.005)
    body = np.sin(2 * np.pi * 1150 * t) * np.exp(-t / 0.012) * 0.5
    rub = bp(r.standard_normal(n), 300, 2500) * np.exp(-((t - 0.15) / 0.07) ** 2) * 0.25
    s = click + body + rub
    return s / np.max(np.abs(s))


def soft_hit(f=95):
    n = int(0.6 * SR); t = np.arange(n) / SR
    pitch = f * (1 + 0.6 * np.exp(-t / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-t / 0.16)
    s += bp(rng.standard_normal(n), 500, 3000) * np.exp(-t / 0.008) * 0.25
    return s / np.max(np.abs(s))


def pop(f=700):
    n = int(0.15 * SR); t = np.arange(n) / SR
    fr = f * (1 + 1.2 * np.exp(-t / 0.01))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.035)
    return s / np.max(np.abs(s))


def bird(seed):
    r = np.random.default_rng(seed)
    out = []
    for _ in range(r.integers(2, 5)):
        n = int((0.05 + r.random() * 0.07) * SR); t = np.arange(n) / SR
        f0 = 2800 + r.random() * 1800
        fr = f0 + (r.random() - 0.3) * 1500 * t / t[-1]
        out.append(np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * t / t[-1]) ** 2)
        out.append(np.zeros(int(0.04 * SR)))
    return np.concatenate(out)


def ball(seed):
    n = int(0.2 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.03) + bp(rng.standard_normal(n), 200, 1200) * np.exp(-t / 0.01) * 0.3
    return lp(s, 1500) / 2


# ---------------- música ----------------
BPM = 96
BEAT = 60 / BPM
BAR = BEAT * 4
A4 = 440.0


def hz(m):  # midi -> Hz
    return A4 * 2 ** ((m - 69) / 12)


def ks_pluck(f, dur, bright=0.5, seed=0):
    """Karplus-Strong: guitarra eléctrica limpia."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); p = int(SR / f)
    buf = lp(r.standard_normal(p), 2000 + 5000 * bright, 1) if p > 30 else r.standard_normal(p)
    out = np.zeros(n)
    b = buf.copy()
    for i in range(n):
        out[i] = b[i % p]
        b[i % p] = 0.996 * 0.5 * (b[i % p] + b[(i + 1) % p])
    out = hp(out, 90)
    pick = bp(r.standard_normal(n), 2000, 6000) * np.exp(-np.arange(n) / SR / 0.003) * 0.15
    return (out + pick) * env_ad(n, 0.002, dur * 0.8)


def guitar_motif(t0, buf, gain=0.5, variant=0):
    # motivo breve de “western eléctrico”: subida, bend y caída
    notes = [(57, 0, 0.5), (60, 0.5, 0.5), (62, 1.0, 0.5), (64, 1.5, 1.5), (67, 3.0, 0.5), (64, 3.5, 2.0)]
    if variant == 1:
        notes = [(64, 0, 0.5), (62, 0.5, 0.5), (60, 1.0, 0.5), (57, 1.5, 2.5)]
    if variant == 2:  # resolución final
        notes = [(57, 0, 0.5), (60, 0.5, 0.5), (64, 1.0, 0.5), (69, 1.5, 4.0)]
    g = np.zeros(int(8 * BEAT * SR) + SR * 3)
    for k, (m, b, d) in enumerate(notes):
        s = ks_pluck(hz(m), d * BEAT + 1.2, 0.55, seed=variant * 10 + k)
        place(g, s, b * BEAT, 1.0)
    # trémolo suave + eco
    tt = np.arange(len(g)) / SR
    g *= 1 - 0.18 * (0.5 + 0.5 * np.sin(2 * np.pi * 5.5 * tt))
    d = int(BEAT * 0.75 * SR); e = np.zeros_like(g); e[d:] = g[:-d] * 0.32; g = g + e
    place(buf, g, t0, gain)


def music():
    m = np.zeros(N)
    pad = np.zeros(N); bass = np.zeros(N); drums = np.zeros(N); gtr = np.zeros(N)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
    nb = int(DUR / BAR) + 2
    t_sparse_end = T["S2"]
    for b in range(nb):
        t0 = b * BAR
        ch = chords[b % 4]
        # pad
        n = int(BAR * SR); tt = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * hz(c) * tt + np.sin(2 * np.pi * 0.3 * tt) * 0.4) + 0.3 * np.sin(2 * np.pi * hz(c + 12) * tt) for c in ch)
        s *= np.minimum(1, np.minimum(tt / 0.3, (BAR - tt) / 0.3))
        place(pad, s, t0, 0.06)
        # bajo: pulso de corcheas filtrado
        for e8 in range(8):
            te = t0 + e8 * BEAT / 2
            n2 = int(BEAT / 2 * SR); tt2 = np.arange(n2) / SR
            f = hz(ch[0] - 24)
            saw = 2 * ((f * tt2) % 1) - 1
            s2 = lp(saw, 300 + 500 * np.exp(-0), 2) * np.exp(-tt2 / 0.12)
            place(bass, s2, te, 0.35 if e8 % 2 == 0 else 0.22)
        # batería: bombo suave + hi-hat + clap leve
        for q in range(4):
            tq = t0 + q * BEAT
            if q in (0, 2) or (q == 3 and b % 2):
                n3 = int(0.35 * SR); tt3 = np.arange(n3) / SR
                k = np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-tt3 / 0.03)) / SR) * np.exp(-tt3 / 0.12)
                place(drums, k, tq, 0.55 if q != 3 else 0.3)
            n4 = int(0.06 * SR)
            hh = hp(rng.standard_normal(n4), 7000) * np.exp(-np.arange(n4) / SR / 0.012)
            place(drums, hh, tq + BEAT / 2, 0.10)
            if q in (1, 3):
                n5 = int(0.2 * SR)
                cl = bp(rng.standard_normal(n5), 900, 3500) * np.exp(-np.arange(n5) / SR / 0.05)
                place(drums, cl, tq, 0.10)
    # motivo de guitarra: entra tras la primera frase y vuelve en momentos clave
    for t0, v in [(LN["s1a"]["end"] + 0.15, 0), (T["S2"] + 0.25, 1), (T["S3"] + 0.2, 0), (T["S5"] + 0.1, 0), (T["S6"] + 0.2, 1), (T["FINAL"] - 0.3, 2)]:
        guitar_motif(t0, gtr, 0.55, v)
    gtr = reverb(gtr, 2.2, 0.3, 2)
    pad = reverb(pad, 2.5, 0.35, 3)
    # arreglo por secciones
    tt = np.arange(N) / SR
    def ramp(a, b): return np.clip((tt - a) / max(1e-3, b - a), 0, 1)
    drums_g = 0.25 + 0.75 * ramp(T["S2"], T["S2"] + 0.5)          # escena 1: pulso tenue
    drums_g *= 1 - 0.85 * ramp(T["S6"], T["S6"] + 1.0)            # escena 6: se retira
    drums_g *= 1 - ramp(T["FINAL"] - 0.2, T["FINAL"] + 0.3)
    bass_g = 0.3 + 0.7 * ramp(T["S3"], T["S3"] + 0.3)
    bass_g *= 1 - 0.6 * ramp(T["S6"], T["S6"] + 1.0)
    bass_g *= 1 - ramp(T["FINAL"] - 0.2, T["FINAL"] + 0.5)
    m = pad + bass * bass_g + drums * drums_g + gtr
    # silencio musical para «Ninguno me pidió una demo»
    m *= 1 - 0.8 * (ramp(T["DEMO"] + 0.6, T["DEMO"] + 1.0) * (1 - ramp(T["S2"] - 0.1, T["S2"] + 0.2)))
    # baja para el remate «cobré muy barato»
    m *= 1 - 0.7 * (ramp(T["BARATO"] - 0.9, T["BARATO"] - 0.4) * (1 - ramp(T["S3"] - 0.4, T["S3"])))
    # el movimiento se detiene en «está muy caro»
    m *= 1 - 0.85 * (ramp(T["CARO"] + 0.15, T["CARO"] + 0.35) * (1 - ramp(T["ENTRA"] + 0.2, T["ENTRA"] + 0.6)))
    # fin: decae antes del último roce de papel
    m *= 1 - ramp(DUR - 1.2, DUR - 0.35)
    return m


def main():
    vo = np.load(B / "vo.npy")
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    # voz: calidez y presencia
    vo = vo + 0.25 * lp(vo, 220) + 0.12 * bp(vo, 2500, 5000)
    venv = np.convolve(np.abs(vo), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
    venv = np.clip(venv / 0.05, 0, 1)
    duck = 1 - 0.55 * venv  # la voz siempre domina

    mus = music() * 0.42 * duck

    fx = np.zeros(N)
    amb = np.zeros(N)
    # patio de colegio
    pat = lp(np.cumsum(rng.standard_normal(N)) * 0.002, 900) + bp(rng.standard_normal(N), 300, 2000) * 0.03
    tt = np.arange(N) / SR
    patmask = ((tt < T["BASIC"]) | ((tt >= T["MATCH"]) & (tt < T["DEMO"]))).astype(float)
    patmask = np.convolve(patmask, np.ones(int(0.08 * SR)) / int(0.08 * SR), mode="same")
    amb += pat / (np.max(np.abs(pat)) + 1e-9) * 0.05 * patmask
    for i, t0 in enumerate([0.3, 2.1, 4.0, 9.2, 11.0]):
        place(amb, bird(i), t0, 0.035)
    for t0 in [1.2, 1.65, 2.0, 10.1, 10.5]:
        place(amb, ball(0), t0, 0.05)
    # habitación con CRT (zumbido leve)
    crt = (tt >= T["BASIC"]) & (tt < T["MATCH"]) | (tt >= T["DEMO"]) & (tt < T["S2"])
    amb += np.sin(2 * np.pi * 15734 / 4 * tt) * 0.004 * crt + hp(rng.standard_normal(N), 6000) * 0.004 * crt

    # 1) papel
    place(fx, paper(0.7, seed=1), 0.0, 0.35)
    place(fx, paper(0.5, seed=2), T["RESUELTA"] - 0.05, 0.3)
    place(fx, whoosh(0.7) * 0.6 + np.pad(paper(0.5, seed=3), (0, int(0.2 * SR))) * 0.5, T["S2"] - 0.35, 0.4)
    place(fx, paper(0.35, seed=4), T["BARATO"], 0.22)
    place(fx, paper(0.45, seed=5), T["MORPH"] - 0.05, 0.22)
    # 2) tecla RETURN
    place(fx, key_clack(4, 1.2), T["RET"] - 0.02, 0.55)
    for i in range(13):
        place(fx, key_clack(20 + i, 0.5), T["DEMO"] + 0.1 + i * 0.9 / 13, 0.18)
    place(fx, key_clack(40, 1.0), T["DEMO"] + 1.08, 0.35)
    # 3) reloj
    tk = T["S3"]
    i = 0
    while tk < T["CLOCK"]:
        place(fx, tick(5 + i, 3200 if i % 2 == 0 else 2600), tk, 0.18); tk += 0.5; i += 1
    place(fx, chime(880) * 0.7 + chime(1318.5) * 0.3, T["CLOCK"], 0.18)
    # interfaz
    place(fx, pop(650), T["POPUP"], 0.12)
    place(fx, pop(500), T["MORPH"] + 1.7, 0.08)
    place(fx, key_clack(50, 0.3), T["UNO"] + 0.75, 0.15)
    place(fx, pop(820), T["CARO"] - 0.05, 0.18)
    place(fx, pop(760), T["BUBBLE"], 0.16)
    # 4) teléfono
    place(fx, whoosh(0.45, 9) * 0.5, T["U1"], 0.25)
    place(fx, phone_pickup(6), T["U2"] + 0.27, 0.5)
    place(fx, phone_pickup(7), T["ENTRA"] + 0.27, 0.55)
    # golpes suaves del gráfico
    place(fx, soft_hit(80), T["SOFT"] + 0.1, 0.4)
    for k in range(6):
        place(fx, soft_hit(110), T["SIX"] + k * 0.27 + 0.2, 0.32)
    # último sonido: leve roce de la hoja del primer plano (bucle)
    place(fx, paper(0.65, dens=500, seed=11), DUR - 0.66, 0.3)

    mix = vo * 1.0 + mus + fx + amb
    meter = pyln.Meter(SR)
    loud = meter.integrated_loudness(np.stack([mix, mix], 1))
    mix *= 10 ** ((-14.5 - loud) / 20)
    peak = np.max(np.abs(mix))
    if peak > 0.89:  # limitador simple
        mix = np.tanh(mix / 0.89) * 0.89
    stereo = np.stack([mix, mix], 1)
    # un poco de amplitud estéreo para música/ambiente
    side = (mus * 0.3 + amb * 0.5) * 10 ** ((-14.5 - loud) / 20)
    side = np.roll(side, int(0.012 * SR))
    stereo[:, 0] += side * 0.5; stereo[:, 1] -= side * 0.5
    stereo = np.clip(stereo, -0.98, 0.98)
    import wave
    with wave.open(str(B / "mix.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((stereo * 32767).astype(np.int16).tobytes())
    print("loudness in", round(loud, 1), "-> -14.5 LUFS; peak", round(float(np.max(np.abs(stereo))), 3))


if __name__ == "__main__":
    main()
