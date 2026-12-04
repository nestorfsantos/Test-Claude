#!/usr/bin/env bash
# Automatizer v2 (sin narración): fotos → música → video (4 procesos) → mezcla
set -euo pipefail
cd "$(dirname "$0")/.."
python3 src/prep_photos.py
python3 src/audio_v2.py
NFR=510; J=4; STEP=$(( (NFR + J - 1) / J ))
for ((k=0; k<J; k++)); do a=$((k*STEP)); b=$(( (k+1)*STEP < NFR ? (k+1)*STEP : NFR ))
  ( node src/render_v2.js --from $a --to $b | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i - -c:v libx264 -crf 12 -pix_fmt yuv420p build/v2seg$k.mp4 ) & done
wait
: > build/v2segs.txt; for ((k=0; k<J; k++)); do echo "file 'v2seg$k.mp4'" >> build/v2segs.txt; done
ffmpeg -loglevel error -y -f concat -safe 0 -i build/v2segs.txt -i build/mix_v2.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 17 -metadata title="Automatizer (versión musical)" output/automatizer-musical.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact output/automatizer-musical.mp4
