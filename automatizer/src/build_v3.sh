#!/usr/bin/env bash
# Automatizer v3 (Save the Cat, 45 s, sin narración): fotos → música → video (4 procesos) → mezcla
set -euo pipefail
cd "$(dirname "$0")/.."
python3 src/prep_photos.py
python3 - <<'PY'
v2 = open('src/render_v2.js').read(); head = v2[:v2.index('// ---------- tomas ----------')]
head = head.replace("DUR = 17.0", "DUR = 45.0").replace("for (const n of ['04', '14', '12', '28', '01'])", "for (const n of ['23', '09', '25', '18', '04', '14', '12', '28', '01'])").replace("module.exports = { S, BEAT, DUR };\n", "")
open('src/render_v3.js', 'w').write("// Archivo generado por build_v3.sh: cabecera de render_v2.js + src/v3_shots.js\n" + head + open('src/v3_shots.js').read())
PY
python3 src/audio_v3.py
NFR=1350; J=4; STEP=$(( (NFR + J - 1) / J ))
for ((k=0; k<J; k++)); do a=$((k*STEP)); b=$(( (k+1)*STEP < NFR ? (k+1)*STEP : NFR ))
  ( node src/render_v3.js --from $a --to $b | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i - -c:v libx264 -crf 12 -pix_fmt yuv420p build/v3seg$k.mp4 ) & done
wait
: > build/v3segs.txt; for ((k=0; k<J; k++)); do echo "file 'v3seg$k.mp4'" >> build/v3segs.txt; done
ffmpeg -loglevel error -y -f concat -safe 0 -i build/v3segs.txt -i build/mix_v3.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 45 -metadata title="Automatizer (Save the Cat)" output/automatizer-save-the-cat.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact output/automatizer-save-the-cat.mp4
