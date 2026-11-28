# Build the edit decision list: remove silences, remap word timings, write raw voice track.
import json, subprocess, numpy as np
W = 'work/'
FPS = 30
SR = 48000
INTRO = 4.6          # seconds of title card before the voice starts
words = json.load(open(W + 'words.json'))

def load(i):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}a{i}.wav', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32)

segs = []   # (clip, src_start_frame, src_end_frame)
HOP = 0.01
for c in '1234':
    ws = [w for w in words[c] if not (c == '1' and w['e'] <= 2.2)]   # drop "3, 2, 1" countdown
    x = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{W}a{c}.wav','-af','highpass=f=120',
                      '-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout, np.float32)
    h = int(HOP*SR); n = len(x)//h
    r = 20*np.log10(np.sqrt((x[:n*h].reshape(n,h)**2).mean(1))+1e-9)
    r = np.convolve(r, np.ones(3)/3, 'same')
    th = np.percentile(r, 90) - 21
    sp = r > th
    m = np.zeros(n, bool)
    idx = np.where(sp)[0]
    for k in idx: m[max(0,k-12):k+18] = True        # 0.12 s pre-roll, 0.18 s tail
    lo = int((ws[0]['s']-0.05)/HOP); hi = int((ws[-1]['e']+0.25)/HOP)
    m[:max(lo,0)] = False; m[hi:] = False
    # fill short gaps (< 0.28 s) so natural pauses stay
    k = 0
    while k < n:
        if not m[k]:
            j = k
            while j < n and not m[j]: j += 1
            if 0 < k and j < n and (j-k)*HOP < 0.28: m[k:j] = True
            k = j
        else: k += 1
    k = 0
    while k < n:
        if m[k]:
            j = k
            while j < n and m[j]: j += 1
            if (j-k)*HOP > 0.25: segs.append((int(c), round(k*HOP*FPS), round(j*HOP*FPS)))
            k = j
        else: k += 1

# timeline
t = round(INTRO * FPS)
edl, voice, outwords = [], [], []
for k, (c, a, b) in enumerate(segs):
    edl.append(dict(clip=c, src0=a, src1=b, dst0=t, dst1=t + (b - a), seg=k))
    for w in words[str(c)]:
        if c == 1 and w['e'] <= 2.2: continue
        mid = max(w['s'], w['e'] - 0.25)
        if a / FPS <= mid < b / FPS:
            off = t / FPS - a / FPS
            outwords.append(dict(w=w['w'].strip(), s=max(w['s'], a / FPS) + off, e=min(w['e'], b / FPS) + off, clip=c))
    t += b - a
END_VOICE = t
OUTRO = round(6.5 * FPS)
TOTAL = t + OUTRO

# raw voice
vo = np.zeros(int(TOTAL / FPS * SR) + SR, np.float32)
cache = {}
for e in edl:
    x = cache.setdefault(e['clip'], load(e['clip']))
    s0, s1 = int(e['src0'] / FPS * SR), int(e['src1'] / FPS * SR)
    seg = x[s0:s1].copy()
    f = int(0.012 * SR)
    ramp = np.linspace(0, 1, f, dtype=np.float32)
    seg[:f] *= ramp; seg[-f:] *= ramp[::-1]
    d0 = int(e['dst0'] / FPS * SR)
    vo[d0:d0 + len(seg)] += seg
import wave
def wwav(p, x):
    x = np.clip(x, -1, 1)
    with wave.open(p, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype(np.int16).tobytes())
wwav(W + 'voice_raw.wav', vo[:int(TOTAL / FPS * SR)])
json.dump(dict(fps=FPS, intro=round(INTRO * FPS), end_voice=END_VOICE, total=TOTAL, edl=edl, words=outwords),
          open(W + 'edl.json', 'w'), ensure_ascii=False, indent=1)
for e in edl: print(e)
print('voice ends', END_VOICE / FPS, 'total', TOTAL / FPS)
for w in outwords: print(f"{w['s']:.2f} {w['w']}", end=' | ')
