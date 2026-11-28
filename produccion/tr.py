import json,sys
from faster_whisper import WhisperModel
m=WhisperModel('medium',device='cpu',compute_type='int8',cpu_threads=4)
out={}
for i in range(1,5):
    import subprocess,numpy as np; raw=subprocess.run(['ffmpeg','-v','error','-i',f'a{i}.wav','-ar','16000','-ac','1','-f','f32le','-'],capture_output=True).stdout; aud=np.frombuffer(raw,np.float32)
    segs,_=m.transcribe(aud,language='es',word_timestamps=True,vad_filter=False,beam_size=5)
    ws=[]
    for s in segs:
        print(i,round(s.start,2),round(s.end,2),s.text,flush=True)
        ws+= [dict(w=w.word,s=w.start,e=w.end) for w in s.words]
    out[i]=ws
json.dump(out,open('words.json','w'),ensure_ascii=False,indent=0)
