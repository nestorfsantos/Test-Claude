# Original 70s surf / spaghetti-western groove + sound design hits for La Mona Klinsa.
import json, wave, numpy as np
from scipy.signal import lfilter, fftconvolve, butter, sosfilt
SR = 48000
d = json.load(open('mw/edl.json')); ev = json.load(open('mw/events.json'))
DUR = d['total'] / d['fps'] + 0.3
BPM = 116.0; B = 60 / BPM
rng = np.random.default_rng(5)
N = int(DUR * SR)
M = np.zeros((N, 2)); FX = np.zeros((N, 2))
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(buf, sig, t0, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= N: return
    sig = sig[:N - i] * g
    buf[i:i + len(sig), 0] += sig * np.sqrt(0.5 * (1 - pan)); buf[i:i + len(sig), 1] += sig * np.sqrt(0.5 * (1 + pan))
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def ks(f, dur=0.6, damp=0.992, bright=0.7):
    n = int(dur * SR); P = max(2, int(SR / f)); x = np.zeros(n)
    x[:P] = lfilter([bright, 1 - bright], [1], rng.uniform(-1, 1, P))
    a = np.zeros(P + 2); a[0] = 1; a[P] = a[P + 1] = -damp * 0.5
    return lfilter([1], a, x)
def guitar(f, dur, trem=False):
    y = ks(f, dur + 0.3, 0.995, 0.8)
    if trem:  # tremolo picking
        t = np.arange(len(y)) / SR; y = y * (0.55 + 0.45 * np.abs(np.sin(np.pi * t / (B / 4))))
    y = np.tanh(2.2 * y) * 0.6 + bp(y, 700, 3500) * 0.8   # twangy, slightly driven
    return y
def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR; f = 50 + 90 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13)
def snare():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (bp(rng.standard_normal(n), 1200, 6000) * 0.7 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t / 0.07)
def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); t = np.arange(n) / SR
    return sosfilt(butter(2, 7000, 'high', fs=SR, output='sos'), rng.standard_normal(n)) * np.exp(-t / (0.06 if open_ else 0.012)) * 0.4
def bassn(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.5 * s) * np.exp(-t / 0.35) * np.minimum(t / 0.005, 1)
def organ(ms, dur):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        f = hz(m)
        for k, a in ((1, 1), (2, .6), (3, .35), (4, .2)): s += a * np.sin(2 * np.pi * f * k * t + 0.3 * np.sin(2 * np.pi * 6 * t))
    return s * np.minimum(t / 0.02, 1) * np.clip((dur - t) / 0.08, 0, 1)

# Em riff (original): bar pattern of sixteenth steps (midi or None)
riff = [52, None, 55, 57, 59, None, 57, 55, 52, None, 50, 52, None, 47, 50, None]
riff2 = [57, None, 60, 62, 64, None, 62, 60, 59, None, 57, 59, None, 55, 52, None]
lead = [(76, 2), (74, 1), (71, 1), (74, 2), (71, 2), (69, 2), (67, 1), (69, 1), (71, 4)]   # quarter-beat units
bass_roots = [40, 40, 45, 47]          # E E A B
chords = [[64, 67, 71], [64, 67, 71], [69, 72, 76], [66, 71, 75]]
BAR = 4 * B
start = 1.9                      # groove kicks in with the poster impact
chapter = [(g['f0'] / d['fps'], g['f1'] / d['fps']) for g in d['gaps']]
endv = d['end_voice'] / d['fps']
def muted(t): return any(a - 0.05 <= t < b - 0.15 for a, b in chapter)
nb = int((DUR - start) / BAR) + 1
for b in range(nb):
    t0 = start + b * BAR
    sec = (b // 4) % 2
    for s in range(16):
        ts = t0 + s * B / 4
        if muted(ts): continue
        if s % 4 == 0: add(M, kick(), ts, g=0.55)
        if s in (4, 12): add(M, snare(), ts, g=0.45)
        add(M, hat(s % 8 == 6), ts, pan=0.3, g=0.6 if s % 2 == 0 else 0.35)
        m = (riff2 if sec else riff)[s]
        if m: add(M, guitar(hz(m), B / 4 * 1.5), ts, pan=-0.35, g=0.22)
    for q in range(4):
        ts = t0 + q * B
        if muted(ts): continue
        r = bass_roots[b % 4] + (sec * 5 if b % 4 < 2 else 0)
        add(M, bassn(hz(r - 12 if q % 2 else r), B * 0.9), ts, g=0.32)
    if b % 4 == 3 and not muted(t0):
        add(M, organ(chords[b % 4], BAR * 0.9), t0, pan=0.25, g=0.04)
    if b % 8 in (2, 3) or t0 > endv:    # twangy tremolo lead phrase
        tt = t0 if b % 8 in (2, 6) or t0 > endv else None
        if tt is not None and not muted(tt):
            pos = 0
            for m, ln in lead:
                add(M, guitar(hz(m), ln * B, trem=True), tt + pos * B, pan=0.3, g=0.13); pos += ln
# spring reverb on music
irt = np.arange(int(1.8 * SR)) / SR
ir = bp(rng.standard_normal(len(irt)), 300, 5000) * np.exp(-irt / 0.45) * (1 + 0.5 * np.sin(2 * np.pi * 35 * irt)) / 60
for c in range(2): M[:, c] = 0.8 * M[:, c] + 0.5 * fftconvolve(M[:, c], ir)[:N]

# ---- sound design
def impact():
    n = int(1.6 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t / 0.08)) / SR) * np.exp(-t / 0.5)
    crack = bp(rng.standard_normal(n), 800, 9000) * np.exp(-t / 0.05)
    return np.tanh(1.5 * (boom + 0.6 * crack))
def whoosh(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR; x = rng.standard_normal(n)
    env = np.sin(np.pi * t / dur) ** 2
    fc = 400 + 3000 * (t / dur)
    out = np.zeros(n); blk = 1024
    for i in range(0, n, blk):
        f = fc[i]; out[i:i + blk] = bp(x[i:i + blk], max(f * 0.6, 80), min(f * 1.6, 20000))
    return out * env * 0.8
def scratch():
    n = int(0.55 * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(300 + 900 * np.abs(np.sin(2 * np.pi * 3.2 * t))) / SR
    return (np.sign(np.sin(ph)) * 0.25 + bp(rng.standard_normal(n), 500, 4000) * 0.5) * np.exp(-t / 0.3) * 0.6
def click():
    n = int(0.05 * SR); t = np.arange(n) / SR
    return bp(rng.standard_normal(n), 1500, 8000) * np.exp(-t / 0.006) * 0.8
def bell():
    n = int(0.8 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2093 * t) + 0.5 * np.sin(2 * np.pi * 3140 * t)) * np.exp(-t / 0.25) * 0.25
for e in ev:
    k, t = e['type'], e['t']
    if k == 'impact': add(FX, impact(), t, g=0.55)
    elif k == 'whoosh': add(FX, whoosh(), t - 0.2, g=0.45)
    elif k == 'scratch': add(FX, scratch(), t - 0.1, g=0.5)
    elif k == 'click': add(FX, click(), t, g=0.6)
    elif k == 'type':
        tt = t
        while tt < e['end']: add(FX, click(), tt, pan=rng.uniform(-.3, .3), g=0.35); tt += rng.uniform(0.07, 0.13)
        add(FX, bell(), e['end'], g=0.5)
M = sosfilt(butter(2, 40, 'high', fs=SR, output='sos'), M, axis=0)
fade = np.clip((DUR - 0.2 - np.arange(N) / SR) / 1.5, 0, 1)[:, None]
M *= fade
M = M / np.abs(M).max() * 0.85; FX = FX / max(np.abs(FX).max(), 1e-6) * 0.85
for name, x in (('music', M), ('fx', FX)):
    with wave.open(f'mw/{name}.wav', 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
print('ok')
