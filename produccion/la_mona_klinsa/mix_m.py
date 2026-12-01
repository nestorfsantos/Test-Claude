import json, wave, numpy as np, subprocess
SR = 48000; d = json.load(open('mw/edl.json')); fps = d['fps']
def rd(p, ch):
    x = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac',str(ch),'-ar',str(SR),'-'],capture_output=True).stdout, np.float32)
    return x.reshape(-1, ch)
N = int(d['total'] / fps * SR)
def fit(x): return np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
v = fit(rd('mw/voice.wav', 1))[:, 0]; m = fit(rd('mw/music.wav', 2)); fx = fit(rd('mw/fx.wav', 2))
t = np.arange(N) / SR
# music: loud on cold open / chapter cards / end card, ducked under the voice
segs = [(e['dst0'] / fps, e['dst1'] / fps) for e in d['edl']]
voiced = np.zeros(N, bool)
for a, b in segs: voiced[int(a * SR):int(b * SR)] = True
k = np.ones(int(0.25 * SR)) / int(0.25 * SR)
duck = np.convolve(voiced.astype(float), k, 'same')
g = 10 ** ((-3 + (-15) * duck) / 20)
mix = m * g[:, None] + fx * 10 ** (-7 / 20) + v[:, None]
with wave.open('mw/mix_pre.wav', 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
