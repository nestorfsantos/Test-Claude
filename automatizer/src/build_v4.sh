#!/usr/bin/env bash
# Automatizer v4: póster de cine (4 s) + versión Save the Cat (45 s). Requiere haber corrido build_v3.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'PY'
v2 = open('src/render_v2.js').read(); head = v2[:v2.index('// ---------- tomas ----------')]
head = head.replace("module.exports = { S, BEAT, DUR };\n", "").replace("for (const n of ['04', '14', '12', '28', '01'])", "for (const n of ['23', '04', '14', '12', '28', '01'])")
open('src/render_poster.js', 'w').write("// Archivo generado por build_v4.sh: cabecera de render_v2.js + src/poster_shots.js\n" + head + open('src/poster_shots.js').read())
PY
python3 src/audio_poster.py
node src/render_poster.js | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i - -c:v libx264 -crf 12 -pix_fmt yuv420p build/poster.mp4
node src/render_poster.js --still 3.1 output/automatizer-poster.png
{ echo "file 'poster.mp4'"; cat build/v3segs.txt; } > build/v4segs.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i build/v4segs.txt -i build/mix_v4.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 49 -metadata title="Automatizer (póster + Save the Cat)" output/automatizer-poster-save-the-cat.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact output/automatizer-poster-save-the-cat.mp4
