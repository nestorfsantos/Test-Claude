# Silence removal + timeline with chapter gaps for La Mona Klinsa.
import json, subprocess, wave, numpy as np
W = 'mw/'; FPS = 30; SR = 48000
INTRO = 4.0                      # cold open before first word
GAP_AFTER = {1: 1.8, 2: 1.8}     # chapter cards between clips (seconds)
OUTRO = 7.0
words = json.load(open(W + 'words.json'))
FIX = {'estrada': 'entrada', 'Chimosa': 'Chismosa'}

def load(c):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}a{c}.wav', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                        capture_output=True).stdout, np.float32)
HOP = 0.01
segs = []
for c in '123':
    ws = words[c]
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}a{c}.wav', '-af', 'highpass=f=120', '-f', 'f32le', '-ac', '1',
                                      '-ar', str(SR), '-'], capture_output=True).stdout, np.float32)
    h = int(HOP * SR); n = len(x) // h
    r = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
    r = np.convolve(r, np.ones(3) / 3, 'same')
    th = np.percentile(r, 90) - 21
    m = np.zeros(n, bool)
    for k in np.where(r > th)[0]: m[max(0, k - 12):k + 18] = True
    lo = int((ws[0]['s'] - 0.05) / HOP); hi = int((ws[-1]['e'] + 0.25) / HOP)
    m[:max(lo, 0)] = False; m[hi:] = False
    k = 0
    while k < n:
        if not m[k]:
            j = k
            while j < n and not m[j]: j += 1
            if 0 < k and j < n and (j - k) * HOP < 0.26: m[k:j] = True
            k = j
        else: k += 1
    k = 0
    while k < n:
        if m[k]:
            j = k
            while j < n and m[j]: j += 1
            if (j - k) * HOP > 0.25: segs.append((int(c), round(k * HOP * FPS), round(j * HOP * FPS)))
            k = j
        else: k += 1

t = round(INTRO * FPS); edl, outw, gaps = [], [], []
for k, (c, a, b) in enumerate(segs):
    edl.append(dict(clip=c, src0=a, src1=b, dst0=t, dst1=t + b - a))
    for w in words[str(c)]:
        mid = max(w['s'], w['e'] - 0.25)
        if a / FPS <= mid < b / FPS:
            off = t / FPS - a / FPS
            tx = w['w'].strip()
            for kk, vv in FIX.items(): tx = tx.replace(kk, vv)
            outw.append(dict(w=tx, s=max(w['s'], a / FPS) + off, e=min(w['e'], b / FPS) + off, clip=c))
    t += b - a
    last_of_clip = k + 1 == len(segs) or segs[k + 1][0] != c
    if last_of_clip and c in GAP_AFTER:
        g = round(GAP_AFTER[c] * FPS); gaps.append(dict(after_clip=c, f0=t, f1=t + g)); t += g
ENDV = t; TOTAL = t + round(OUTRO * FPS)
vo = np.zeros(int(TOTAL / FPS * SR) + SR, np.float32); cache = {}
for e in edl:
    x = cache.setdefault(e['clip'], load(e['clip']))
    s0, s1 = int(e['src0'] / FPS * SR), int(e['src1'] / FPS * SR)
    seg = x[s0:s1].copy(); f = int(0.012 * SR); rp = np.linspace(0, 1, f, dtype=np.float32)
    seg[:f] *= rp; seg[-f:] *= rp[::-1]
    d0 = int(e['dst0'] / FPS * SR); vo[d0:d0 + len(seg)] += seg
with wave.open(W + 'voice_raw.wav', 'wb') as fh:
    fh.setnchannels(1); fh.setsampwidth(2); fh.setframerate(SR)
    fh.writeframes((np.clip(vo[:int(TOTAL / FPS * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
json.dump(dict(fps=FPS, intro=round(INTRO * FPS), end_voice=ENDV, total=TOTAL, edl=edl, gaps=gaps, words=outw),
          open(W + 'edl.json', 'w'), ensure_ascii=False, indent=1)
for e in edl: print(e)
print(gaps); print('voice ends', ENDV / FPS, 'total', TOTAL / FPS)
print(' | '.join(f"{w['s']:.2f} {w['w']}" for w in outw))
