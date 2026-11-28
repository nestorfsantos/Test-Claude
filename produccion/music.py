# Original synthesis of a Baroque-style ground (canon progression in D major, public-domain harmony):
# bowed bass + string pad + lute/harpsichord arpeggios + a simple treble line, with hall reverb.
import json, wave, numpy as np
from scipy.signal import lfilter, fftconvolve, butter, sosfilt

SR = 48000
d = json.load(open('work/edl.json'))
DUR = d['total'] / d['fps'] + 1.0
BPM = 64.0
BEAT = 60 / BPM
CH = 2 * BEAT                       # one chord every two beats
rng = np.random.default_rng(7)

def hz(m): return 440 * 2 ** ((m - 69) / 12)
# D  A  Bm  F#m  G  D  G  A
prog = [(50, [62, 66, 69]), (45, [61, 64, 69]), (47, [62, 66, 71]), (42, [61, 66, 69]),
        (43, [62, 67, 71]), (38, [62, 66, 69]), (43, [62, 67, 71]), (45, [61, 64, 69])]
treble = [78, 76, 74, 73, 71, 69, 71, 73]          # descending ground melody (one note per chord)

N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t0, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= N: return
    sig = sig[:N - i] * g
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))

def bowed(f, dur, bright=6, att=0.35, vib=4.8):
    t = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * f * t + 0.004 * f / vib * np.sin(2 * np.pi * vib * t) * np.minimum(t / 0.6, 1)
    s = sum(np.sin(k * ph + rng.uniform(0, 6)) / k ** 1.25 for k in range(1, bright + 1))
    env = np.minimum(t / att, 1) * np.minimum((dur - t) / 0.45, 1).clip(0, 1)
    return s * env

def pluck(f, dur=2.2, damp=0.996, bright=0.5):
    n = int(dur * SR); P = int(SR / f)
    exc = rng.uniform(-1, 1, P)
    exc = lfilter([bright, 1 - bright], [1], exc)     # soften the attack
    x = np.zeros(n); x[:P] = exc
    a = np.zeros(P + 2); a[0] = 1; a[P] = -damp * 0.5; a[P + 1] = -damp * 0.5
    y = lfilter([1], a, x)
    t = np.arange(n) / SR
    return y * np.minimum((dur - t) / 0.2, 1).clip(0, 1)

nch = int(DUR / CH) + 1
for c in range(nch):
    t0 = c * CH
    bass, tri = prog[c % 8]
    cyc = c // 8
    # bowed bass (always)
    add(bowed(hz(bass), CH + 0.25, bright=7), t0, pan=-0.15, g=0.30)
    add(bowed(hz(bass - 12), CH + 0.25, bright=4), t0, pan=-0.15, g=0.16)
    # string pad (from the first chord, very soft)
    for k, m in enumerate(tri):
        add(bowed(hz(m), CH + 0.6, bright=5, att=0.8), t0, pan=(-0.4, 0.1, 0.45)[k], g=0.055)
    # lute arpeggios in eighth notes from the second cycle (and gently in the first half too)
    if c >= 4:
        notes = [tri[0], tri[1], tri[2], tri[1] + 12 if tri[1] + 12 < 80 else tri[1]]
        for j in range(4):
            add(pluck(hz(notes[j % 4]), 1.8), t0 + j * BEAT / 2, pan=0.35, g=0.16 * (0.9 if j % 2 else 1))
    # treble melody from the third cycle (violin-like)
    if cyc >= 1 and c >= 12:
        add(bowed(hz(treble[c % 8]), CH + 0.2, bright=8, att=0.25, vib=5.5), t0, pan=0.2, g=0.07)

# gentle low-pass for warmth
sos = butter(2, 6500, 'low', fs=SR, output='sos')
L = sosfilt(sos, L); R = sosfilt(sos, R)
# hall reverb (two decorrelated exponential-noise IRs)
ir_t = np.arange(int(2.6 * SR)) / SR
def ir():
    x = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.75)
    return sosfilt(butter(1, 4000, 'low', fs=SR, output='sos'), x) / 60
wetL = fftconvolve(L, ir())[:N]; wetR = fftconvolve(R, ir())[:N]
L = 0.75 * L + 0.55 * wetL; R = 0.75 * R + 0.55 * wetR
t = np.arange(N) / SR
fade = np.minimum(t / 1.5, 1) * np.clip((DUR - 0.3 - t) / 3.0, 0, 1)
L *= fade; R *= fade
m = max(np.abs(L).max(), np.abs(R).max())
st = np.stack([L, R], 1) / m * 0.8
with wave.open('work/music.wav', 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((st * 32767).astype(np.int16).tobytes())
print('music', DUR)
