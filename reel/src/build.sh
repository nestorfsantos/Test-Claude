#!/usr/bin/env bash
# Render completo: locución → cortes → audio → video (4 procesos) → mezcla final
set -euo pipefail
cd "$(dirname "$0")/.."
VOICE="${1:-/tmp/voices/es_MX-claude-high.onnx}"
[ "${SKIP_VO:-0}" = 1 ] || python3 src/vo.py "$VOICE"
node src/render.js --cuts > build/cuts.json
python3 src/audio.py
node src/srt.js > output/la-tarea-del-billon.srt
NFR=2700; J=${JOBS:-4}; STEP=$(( (NFR + J - 1) / J ))
pids=()
for ((k=0; k<J; k++)); do
  a=$((k*STEP)); b=$(( (k+1)*STEP < NFR ? (k+1)*STEP : NFR ))
  ( node src/render.js --from $a --to $b | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i - \
      -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p build/seg$k.mp4 ) &
  pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
: > build/segs.txt; for ((k=0; k<J; k++)); do echo "file 'seg$k.mp4'" >> build/segs.txt; done
ffmpeg -loglevel error -y -f concat -safe 0 -i build/segs.txt -i build/mix.wav \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -level 4.2 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 90 \
  -metadata title="La tarea del billón de dólares" output/la-tarea-del-billon.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate:format=duration,size -of compact output/la-tarea-del-billon.mp4
