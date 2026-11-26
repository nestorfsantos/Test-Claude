"""Original 80s synthwave cue, 20 s, 120 BPM, A minor. Writes music.wav (stereo 48k)."""
import numpy as np, wave, sys

SR = 48000
DUR = 20.0
N = int(SR * DUR)
BPM = 120
BEAT = 60 / BPM          # 0.5 s
START = 1.0              # groove starts after the VHS intro
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def t_(n): return np.arange(n) / SR
def note(m): return 440.0 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    L[i:i+len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i+len(sig)] += sig * np.sqrt(0.5 * (1 + pan))

def saw(f, dur, harm=None, detune=0.0):
    t = t_(int(dur * SR)); out = np.zeros_like(t)
    harm = harm or max(1, int(9000 / f))
    for k in range(1, harm + 1):
        out += np.sin(2 * np.pi * k * f * (1 + detune) * t) / k
    return out * 0.6

def env(n, a=0.005, d=0.1, s=0.6, r=0.05):
    e = np.ones(n) * s
    A = max(1, int(a*SR)); D = max(1, int(d*SR)); Rr = max(1, int(r*SR))
    e[:A] = np.linspace(0, 1, A)
    e[A:A+D] = np.linspace(1, s, len(e[A:A+D]))
    e[-Rr:] *= np.linspace(1, 0, Rr)
    return e

# --- drums -------------------------------------------------------------
def kick():
    t = t_(int(0.35*SR)); f = 45 + 110*np.exp(-t*30)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*9) * 1.0

def snare():
    n = int(0.12*SR); t = t_(n)
    body = (rng.standard_normal(n)*0.7 + np.sin(2*np.pi*190*t)*0.6) * np.exp(-t*25)
    # gated reverb: dense noise tail, abruptly gated at 260 ms (the 80s sound)
    tail_n = int(0.26*SR); tt = t_(tail_n)
    ir = rng.standard_normal(tail_n) * np.exp(-tt*4) * 0.08
    ir[-int(0.01*SR):] *= np.linspace(1, 0, int(0.01*SR))
    wet = np.fft.irfft(np.fft.rfft(body, n+tail_n) * np.fft.rfft(ir, n+tail_n))
    out = np.zeros(n+tail_n); out[:n] += body; out += wet * 0.9
    return out * 0.3

def hat(open_=False):
    n = int((0.18 if open_ else 0.04)*SR); t = t_(n)
    x = rng.standard_normal(n); x = np.diff(x, prepend=0)  # crude highpass
    return x * np.exp(-t*(15 if open_ else 90)) * 0.25

K, S = kick(), snare()
end_groove = 17.0
b = START
while b < end_groove - 1e-6:
    beat_in_bar = round((b - START) / BEAT) % 4
    add(K, b, gain=0.9)
    if beat_in_bar in (1, 3): add(S, b, pan=0.0, gain=0.55)
    add(hat(), b + BEAT/2, pan=0.3)
    add(hat(), b, pan=0.3, gain=0.6)
    b += BEAT
# half-time kick in the final section
for b2 in (17.0, 18.0):
    add(K, b2, gain=0.8)
# tom fill into the final section (16.0-17.0)
for i, f0 in enumerate([220, 196, 165, 147, 130, 110, 98, 82]):
    t = t_(int(0.2*SR)); f = f0*(1+0.5*np.exp(-t*20))
    add(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*12)*0.5, 16.0 + i*BEAT/4, pan=-0.6+i*0.17)

# --- harmony: Am F C G (one bar each) -------------------------------------
prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62])]
bar = 4 * BEAT
nbars = int(np.ceil((DUR - START) / bar))
for bi in range(nbars):
    t0 = START + bi * bar
    root, chord = prog[bi % 4]
    # pad: detuned saws, slow attack
    if t0 < 19.0:
        for m in chord:
            for dt, pan in ((-0.004, -0.7), (0.004, 0.7)):
                s = saw(note(m+12), bar, harm=12, detune=dt)
                add(s*env(len(s), a=0.25, d=0.3, s=0.8, r=0.3), t0, pan=pan, gain=0.11)
    # bass: driving 8th notes (octave pump)
    if t0 < end_groove:
        for k in range(8):
            m = root - 12 + (12 if k % 2 else 0)
            s = saw(note(m), BEAT/2*0.9, harm=14)
            add(s*env(len(s), a=0.003, d=0.08, s=0.5, r=0.02), t0 + k*BEAT/2, gain=0.42)
    # arpeggio lead: 16ths, kicks in at bar 2
    if 3.0 <= t0 < end_groove:
        arp = chord + [chord[0]+12]
        for k in range(16):
            m = arp[[0,1,2,3,2,1,0,1][k % 8]] + 12
            s = saw(note(m), BEAT/4*0.8, harm=10) + np.sin(2*np.pi*note(m)*t_(int(BEAT/4*0.8*SR)))
            e = env(len(s), a=0.002, d=0.05, s=0.3, r=0.02)
            pan = 0.5 if k % 2 else -0.5
            add(s*e, t0 + k*BEAT/4, pan=pan, gain=0.11)
            add(s*e, t0 + k*BEAT/4 + 3*BEAT/4, pan=-pan, gain=0.045)  # echo

# --- final section: hero melody over pad, ends on a hit -------------------
mel = [(76, 0.5), (74, 0.5), (72, 0.5), (74, 0.5), (76, 1.0)]
t0 = 17.0
for m, d in mel:
    s = saw(note(m), d*0.95, harm=8, detune=0.002) + saw(note(m), d*0.95, harm=8, detune=-0.002)
    add(s*env(len(s), a=0.01, d=0.2, s=0.7, r=0.1), t0, gain=0.16)
    add(s*env(len(s), a=0.01, d=0.2, s=0.7, r=0.1), t0+0.375, pan=0.6, gain=0.06)
    t0 += d

# --- FX ---------------------------------------------------------------
# tape start-up (0-1 s): rising pitch + hiss
t = t_(int(1.0*SR))
f = 40 + 400*(t**2)
add(np.sin(2*np.pi*np.cumsum(f)/SR)*0.15*t + rng.standard_normal(len(t))*0.05*(1-t*0.5), 0.0)
# impact on the downbeat at 1.0 and the big hit at 17.0 / 19.0
def boom(g=1.0):
    t = t_(int(1.5*SR)); f = 30 + 60*np.exp(-t*6)
    return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.5) + rng.standard_normal(len(t))*np.exp(-t*8)*0.3) * g
add(boom(0.7), 1.0); add(boom(0.8), 17.0); add(boom(0.9), 19.0)
# white-noise riser into the final section
t = t_(int(2.0*SR)); x = rng.standard_normal(len(t)); x = np.diff(x, prepend=0)
add(x * (t/2.0)**2 * 0.18, 15.0)
# final chord hit at 19.0 ringing out
for m in [57, 64, 69, 72, 76]:
    s = saw(note(m), 1.0, harm=12)
    add(s*np.exp(-t_(len(s))*2.5), 19.0, gain=0.12)

# --- master: soft clip + fade ------------------------------------------
mix = np.stack([L, R], 1)
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
fade = int(0.15*SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix *= 0.89
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok")
