# Original modern acoustic-pop groove for the TV spot (100 BPM): kick, clap, shaker, bass, plucks, pad, riser.
import json, wave, numpy as np
from scipy.signal import lfilter, fftconvolve, butter, sosfilt
SR = 48000
d = json.load(open('work/edl2.json'))
DUR = d['total'] / d['fps'] + 0.5
DROP = d['intro'] / d['fps']
BPM = 100.0; B = 60 / BPM
rng = np.random.default_rng(11)
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, t0, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[:N - i] * g
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan)); R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))
def env(n, a, r):
    t = np.arange(n) / SR; return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / r)
def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t / 0.035); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(1.6 * np.sin(ph) * np.exp(-t / 0.16))
def clap():
    n = int(0.3 * SR); x = rng.standard_normal(n)
    x = sosfilt(butter(2, [900, 3500], 'band', fs=SR, output='sos'), x)
    e = np.zeros(n)
    for k, o in enumerate((0, 0.011, 0.022)): e[int(o * SR):] += np.exp(-np.arange(n - int(o * SR)) / SR / (0.012 if k < 2 else 0.12))
    return x * e * 0.6
def shaker():
    n = int(0.09 * SR); x = sosfilt(butter(2, 6000, 'high', fs=SR, output='sos'), rng.standard_normal(n))
    return x * env(n, 0.012, 0.025) * 0.35
def pluck(f, dur=1.2, damp=0.994):
    n = int(dur * SR); P = int(SR / f)
    x = np.zeros(n); x[:P] = lfilter([0.55, 0.45], [1], rng.uniform(-1, 1, P))
    a = np.zeros(P + 2); a[0] = 1; a[P] = a[P + 1] = -damp * 0.5
    return lfilter([1], a, x)
def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.3 * s) * np.minimum(t / 0.01, 1) * np.clip((dur - t) / 0.05, 0, 1)
def pad(ms, dur):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        for det in (-0.08, 0.08):
            f = hz(m + det); s += sum(np.sin(2 * np.pi * k * f * t + rng.uniform(0, 6)) / k for k in range(1, 6))
    s = sosfilt(butter(2, 1800, 'low', fs=SR, output='sos'), s)
    return s * np.minimum(t / 0.4, 1) * np.clip((dur - t) / 0.4, 0, 1)
# Bm  G  D  A   (bars of 4 beats)
prog = [(47, [62, 66, 71]), (43, [62, 67, 71]), (50, [62, 66, 69]), (45, [61, 64, 69])]
BAR = 4 * B
# intro (0..DROP): pad + riser; groove from DROP
nb = int((DUR - DROP) / BAR) + 2
for b in range(-1, nb):
    t0 = DROP + b * BAR
    root, tri = prog[b % 4]
    add(pad(tri, BAR + 0.4), t0, g=0.035)
    if b < 0: continue
    for q in range(4):
        add(kick(), t0 + q * B, g=0.42 if q in (0, 2) else 0.22)
        if q in (1, 3): add(clap(), t0 + q * B, pan=0.05, g=0.5)
        for s in range(4): add(shaker(), t0 + q * B + s * B / 4, pan=0.4, g=1.0 if s == 2 else 0.55)
    for k, (bt, ln) in enumerate([(0, 0.75), (1.5, 0.4), (2, 0.75), (3.5, 0.4)]):
        add(bass(hz(root - 12), ln * B * 1.6), t0 + bt * B, g=0.18)
    arp = [tri[0], tri[2], tri[1] + 12, tri[2], tri[0] + 12, tri[2], tri[1] + 12, tri[2]]
    for j, m in enumerate(arp):
        add(pluck(hz(m)), t0 + j * B / 2, pan=-0.35 if j % 2 else 0.35, g=0.14)
# riser into the drop
n = int(DROP * SR); t = np.arange(n) / SR
x = rng.standard_normal(n); hp = sosfilt(butter(2, 2000, 'high', fs=SR, output='sos'), x)
add(hp * (t / DROP) ** 2.5 * 0.25, 0)
sw = np.sin(2 * np.pi * np.cumsum(200 + 600 * (t / DROP) ** 2) / SR) * (t / DROP) ** 2 * 0.06
add(sw, 0)
# impact at drop + at outro start
imp = kick() * 1.2; add(imp, DROP, g=0.6)
add(sosfilt(butter(2, 3000, 'low', fs=SR, output='sos'), rng.standard_normal(int(1.5 * SR))) * env(int(1.5 * SR), 0.002, 0.4) * 0.3, DROP)
EV = d['end_voice'] / d['fps']; add(imp, EV, g=0.5)
# room
ir_t = np.arange(int(1.2 * SR)) / SR
def ir(): return sosfilt(butter(1, 5000, 'low', fs=SR, output='sos'), rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.25)) / 50
L = 0.85 * L + 0.4 * fftconvolve(L, ir())[:N]; R = 0.85 * R + 0.4 * fftconvolve(R, ir())[:N]
tt = np.arange(N) / SR
fade = np.clip((DUR - 0.2 - tt) / 2.0, 0, 1)
L *= fade; R *= fade
L = sosfilt(butter(2, 38, 'high', fs=SR, output='sos'), L); R = sosfilt(butter(2, 38, 'high', fs=SR, output='sos'), R)
st = np.stack([L, R], 1); st = np.tanh(st / np.abs(st).max() * 1.2) * 0.8
with wave.open('work/music2.wav', 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', DUR)
