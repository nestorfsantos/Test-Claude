import json, wave, numpy as np, subprocess
SR = 48000
d = json.load(open('work/edl2.json')); fps = d['fps']
def rd(p, ch):
    x = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac',str(ch),'-ar',str(SR),'-'],capture_output=True).stdout, np.float32)
    return x.reshape(-1, ch)
v = rd('work/voice2.wav', 1)[:, 0]
m = rd('work/music2.wav', 2)
N = int(d['total'] / fps * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]; m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
t = np.arange(N) / SR
# music gain: -3 dB on intro/outro, -19 dB under the voice, smooth ramps
a0 = d['intro'] / fps - 0.35; a1 = d['end_voice'] / fps + 0.1
lo, hi = 10 ** (-17 / 20), 10 ** (-3 / 20)
duck = np.clip((t - a0) / 0.6, 0, 1) * np.clip((a1 + 0.6 - t) / 0.6, 0, 1)
g = hi + (lo - hi) * duck
mix = m * g[:, None] + v[:, None] * 1.0
with wave.open('work/mix2_pre.wav', 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
