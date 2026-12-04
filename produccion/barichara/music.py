"""Música original (sin derechos) para el spot: deep-house cálido a 120 BPM, 45 s.

Todo se sintetiza aquí: pad, guitarra pulsada (Karplus-Strong), bajo,
bombo, palmas, shaker y un riser. Salida WAV 48 kHz estéreo.
"""
import sys
import wave
import numpy as np

SR = 48000
BPM = 120
BEAT = 60 / BPM
DUR = 45.0
N = int(SR * DUR)
rng = np.random.default_rng(3)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def env_adsr(n, a, d, s, r, total):
    e = np.zeros(total)
    ai, di, ri = int(a * SR), int(d * SR), int(r * SR)
    ni = min(n, total)
    seg = np.concatenate([np.linspace(0, 1, max(ai, 1)), np.linspace(1, s, max(di, 1)),
                          np.full(max(ni - ai - di, 0), s)])[:ni]
    e[:ni] = seg
    last = seg[-1] if len(seg) else 0
    rel = last * np.linspace(1, 0, max(ri, 1))
    e[ni:ni + ri] = rel[:max(0, min(ri, total - ni))]
    return e


def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * np.asarray(fc) / SR)
    y = np.zeros_like(x)
    acc = 0.0
    if np.ndim(a) == 0:
        for i in range(len(x)):
            acc = (1 - a) * x[i] + a * acc
            y[i] = acc
    else:
        for i in range(len(x)):
            acc = (1 - a[i]) * x[i] + a[i] * acc
            y[i] = acc
    return y


def lp_fast(x, fc):
    """Paso bajo de 2 polos vía FFT (estático)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X * H, len(x))


# progresión (1 acorde por compás de 2 s): Amaj9 · C#m7 · F#m9 · Dmaj9 / E6sus
CHORDS = [
    [57, 61, 64, 68, 71],   # Amaj9
    [61, 64, 68, 71, 75],   # C#m7(add9-ish)
    [54, 61, 64, 68, 69],   # F#m9
    [50, 57, 61, 64, 66],   # Dmaj9
]
BASS = [45, 49, 42, 38]

out = np.zeros((N, 2))
t_all = np.arange(N) / SR
bar = 4 * BEAT
nbars = int(np.ceil(DUR / bar))


def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    out[i:i + len(sig), 0] += sig * gain * l
    out[i:i + len(sig), 1] += sig * gain * r


# ---------------------------------------------------------------- pad
pad = np.zeros((N, 2))
for b in range(nbars):
    ch = CHORDS[b % 4]
    n = int(bar * SR) + int(0.6 * SR)
    t = np.arange(n) / SR
    e = env_adsr(int(bar * SR), 0.5, 0.4, 0.8, 0.6, n)
    for k, note in enumerate(ch):
        f = midi(note)
        for det, side in ((-0.12, 0), (0.12, 1)):
            ph = rng.random() * 2 * np.pi
            w = 2 * ((f * (1 + det / 100) * t + ph / (2 * np.pi)) % 1) - 1   # sierra
            i = int(b * bar * SR)
            m = min(n, N - i)
            if m > 0:
                pad[i:i + m, side] += (w * e)[:m] * 0.05
pad[:, 0] = lp_fast(pad[:, 0], 1400)
pad[:, 1] = lp_fast(pad[:, 1], 1400)

# ---------------------------------------------------------------- guitarra pulsada
def pluck(f, dur, bright=0.5):
    n = int(dur * SR)
    p = int(SR / f)
    buf = rng.uniform(-1, 1, p)
    buf = lp_fast(np.concatenate([buf, np.zeros(SR // 10)]), 2500 + 4000 * bright)[:p]
    y = np.zeros(n)
    for i in range(n):
        y[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return y * np.linspace(1, 0.6, n)


pluck_cache = {}
pattern = [0, 1.5, 2.5, 3.0, 3.5]   # tiempos dentro del compás
for b in range(nbars):
    ch = CHORDS[b % 4]
    for j, beat in enumerate(pattern):
        note = ch[(j * 2 + b) % len(ch)] + 12
        key = note
        if key not in pluck_cache:
            pluck_cache[key] = pluck(midi(note), 1.6)
        start = b * bar + beat * BEAT
        add(pluck_cache[key], start, 0.16, pan=-0.35 if j % 2 else 0.35)
        # eco de 3/8 (dotted eighth)
        add(pluck_cache[key], start + 0.75 * BEAT, 0.06, pan=0.5 if j % 2 else -0.5)

# ---------------------------------------------------------------- batería y bajo
def kick():
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7.5) * 0.9 + rng.uniform(-1, 1, n) * np.exp(-t * 300) * 0.08


def clap():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    nz = rng.uniform(-1, 1, n)
    e = np.exp(-t * 22)
    for d in (0.008, 0.016):
        e += np.where(t > d, np.exp(-(t - d) * 60), 0) * 0.6
    sig = nz * e
    sig = sig - lp_fast(sig, 900)
    return lp_fast(sig, 7000) * 0.35


def shaker():
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    nz = rng.uniform(-1, 1, n)
    nz = nz - lp_fast(nz, 5000)
    return nz * np.exp(-t * 60) * np.minimum(1, t * 800) * 0.18


K, C, S = kick(), clap(), shaker()
GROOVE_START, GROOVE_END = 6.0, 40.0
duck = np.ones(N)
for b in range(nbars):
    for q in range(4):
        tb = b * bar + q * BEAT
        if GROOVE_START - 0.01 <= tb < GROOVE_END:
            add(K, tb, 0.85)
            i = int(tb * SR)
            m = min(int(0.35 * SR), N - i)
            duck[i:i + m] = np.minimum(duck[i:i + m], 1 - 0.55 * np.exp(-np.arange(m) / SR * 9))
            if q in (1, 3):
                add(C, tb, 0.7, pan=0.05)
        for s16 in range(4):
            ts = tb + s16 * BEAT / 4
            if 2.0 <= ts < GROOVE_END + 2:
                acc = 1.0 if s16 == 2 else 0.55
                add(S, ts, acc * (0.5 if ts < GROOVE_START else 1.0), pan=0.3)

# bajo (síncopa sobre las corcheas a contratiempo)
for b in range(nbars):
    f = midi(BASS[b % 4])
    for q in range(4):
        tb = b * bar + q * BEAT + BEAT / 2
        if GROOVE_START <= tb < GROOVE_END:
            n = int(0.42 * SR)
            t = np.arange(n) / SR
            w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
            add(w * env_adsr(int(0.3 * SR), 0.005, 0.1, 0.7, 0.1, n), tb, 0.32)

# riser blanco hacia el drop (4 → 6 s) y hacia el cierre (38 → 40 s)
for t0, t1 in ((3.8, 6.0), (38.2, 40.0)):
    n = int((t1 - t0) * SR)
    nz = rng.uniform(-1, 1, n)
    fc = np.linspace(400, 9000, n)
    sig = onepole_lp(nz, fc) * np.linspace(0, 1, n) ** 2 * 0.25
    add(sig, t0, 1.0)
    add(sig[::-1] * 0.4, t1, 1.0)   # pequeño "swoosh" de vuelta

# impacto en el drop
n = int(1.5 * SR)
t = np.arange(n) / SR
boom = np.sin(2 * np.pi * (38 + 40 * np.exp(-t * 6)) * t) * np.exp(-t * 2.5)
add(boom, 6.0, 0.6)

out[:, 0] += pad[:, 0] * duck
out[:, 1] += pad[:, 1] * duck

# reverb sencilla (peine de retardos) sobre todo
rev = np.zeros_like(out)
for d, g in ((0.031, 0.35), (0.047, 0.3), (0.071, 0.25), (0.113, 0.2), (0.163, 0.15)):
    i = int(d * SR)
    rev[i:, 0] += out[:-i, 1] * g
    rev[i:, 1] += out[:-i, 0] * g
out += lp_fast(rev[:, 0], 5000)[:, None] * np.array([1, 0]) * 0.5
out += lp_fast(rev[:, 1], 5000)[:, None] * np.array([0, 1]) * 0.5

# fades
fi = int(0.4 * SR)
out[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(2.5 * SR)
out[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5

# master: saturación suave y normalización
out = np.tanh(out * 1.4) / np.tanh(1.4)
out /= np.max(np.abs(out)) / 0.89

path = sys.argv[1] if len(sys.argv) > 1 else "music.wav"
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((out * 32767).astype("<i2").tobytes())
print("music ok", path)
