#!/usr/bin/env bash
# Automatizer: locución → fotos → audio → video (4 procesos) → mezcla final
set -euo pipefail
cd "$(dirname "$0")/.."
[ "${SKIP_VO:-0}" = 1 ] || python3 src/vo.py "${1:-/tmp/voices/es_MX-claude-high.onnx}"
python3 src/prep_photos.py
node src/render.js --cuts > build/cuts.json
python3 src/audio.py
node src/render.js --subs | node -e "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{const c=JSON.parse(d);const ts=t=>{const ms=Math.max(0,Math.round(t*1000));return new Date(ms).toISOString().substr(11,12).replace('.',',')};process.stdout.write(c.map((x,i)=>(i+1)+'\n'+ts(x.start)+' --> '+ts(i+1<c.length?Math.min(x.end,c[i+1].start):x.end)+'\n'+x.lines.join('\n')+'\n').join('\n'))})" > output/automatizer.srt
NFR=510; J=4; STEP=$(( (NFR + J - 1) / J ))
for ((k=0; k<J; k++)); do a=$((k*STEP)); b=$(( (k+1)*STEP < NFR ? (k+1)*STEP : NFR ))
  ( node src/render.js --from $a --to $b | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i - -c:v libx264 -crf 12 -pix_fmt yuv420p build/seg$k.mp4 ) & done
wait
: > build/segs.txt; for ((k=0; k<J; k++)); do echo "file 'seg$k.mp4'" >> build/segs.txt; done
ffmpeg -loglevel error -y -f concat -safe 0 -i build/segs.txt -i build/mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 17 -metadata title="Automatizer" output/automatizer.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact output/automatizer.mp4
