import json, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('medium', device='cpu', compute_type='int8', cpu_threads=4)
out = {}
for i in range(1, 4):
    raw = subprocess.run(['ffmpeg','-v','error','-i',f'a{i}.wav','-ar','16000','-ac','1','-f','f32le','-'],capture_output=True).stdout
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language='es', word_timestamps=True, beam_size=5,
                           initial_prompt='La Mona Klinsa, lavado a presión en Bucaramanga.')
    ws = []
    for s in segs:
        print(i, round(s.start, 2), round(s.end, 2), s.text, flush=True)
        ws += [dict(w=w.word, s=w.start, e=w.end) for w in s.words]
    out[i] = ws
json.dump(out, open('words.json', 'w'), ensure_ascii=False)
