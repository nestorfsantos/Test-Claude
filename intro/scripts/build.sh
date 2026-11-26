#!/usr/bin/env bash
# Builds the 20 s vertical 80s intro. Usage: build.sh <clips_dir> <work_dir> <out.mp4>
set -euo pipefail
C="$1"; W="$2"; OUT="$3"
cd "$W"; mkdir -p seg
ENC=(-c:v libx264 -preset veryfast -crf 14 -pix_fmt yuv420p -r 30 -an)
V="scale=1080:1920:flags=lanczos,setsar=1,fps=30"
ZOOM="scale=w='trunc(1080*(1+0.05*t)/2)*2':h=-2:eval=frame:flags=lanczos,crop=1080:1920,setsar=1,fps=30"

clip() { # name file start dur filter
  ffmpeg -v error -y -ss "$3" -t "$4" -i "$C/$2" -vf "$5" "${ENC[@]}" -t "$4" "seg/$1.mp4"; }

# 0) VHS static -> blue screen (0-1 s)
ffmpeg -v error -y -f lavfi -i "color=c=0x8080a0:s=1080x1920:r=30:d=0.7,noise=alls=100:allf=t+u,hue=s=0.3" \
  -f lavfi -i "color=c=0x1030c0:s=1080x1920:r=30:d=0.3" \
  -filter_complex "[0][1]concat=n=2:v=1,setsar=1" "${ENC[@]}" seg/s0.mp4

clip s1 "Video 26-11-26, 4 23 02 pm.mov" 1.5 2.0 "$V"     # behind the scenes
clip s2 "Video 26-11-26, 4 20 39 pm.mov" 1.0 2.0 "$V"     # wide set
clip s3 "Video 26-11-26, 4 24 50 pm.mov" 3.0 2.0 "$V"     # two-shot
clip s4 "Video 26-11-26, 4 26 44 pm.mov" 0.5 3.0 "$ZOOM"  # Dra close-up (name)
clip s5 "Video 26-11-26, 4 23 46 pm.mov" 1.0 2.0 "$V"     # conversation
clip s6 "Video 26-11-26, 4 27 19 pm.mov" 4.5 2.0 "$ZOOM"  # Dra gesturing
clip s7 "Video 26-11-26, 4 25 23 pm.mov" 0.3 1.0 "$V"     # Dra solo

# photos with slow push-in (Ken Burns)
photo() { # name img cropx frames
  ffmpeg -v error -y -loop 1 -framerate 30 -i "src/$2" -vf \
   "crop=1620:2880:$3:0,scale=2160:3840,zoompan=z='1+0.08*on/$4':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=$4:s=1080x1920:fps=30,setsar=1" \
   -frames:v "$4" "${ENC[@]}" "seg/$1.mp4"; }
photo s8 p1.jpg 486 30
photo s9 p4.jpg 270 30

# final card: full 3:4 photo over its own blurred copy (17-20 s)
ffmpeg -v error -y -loop 1 -framerate 30 -i src/p3.jpg -filter_complex \
 "[0]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.15[bg];\
  [b]scale=1080:1440,zoompan=z='1+0.04*on/90':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=90:s=1080x1440:fps=30[fg];\
  [bg][fg]overlay=0:240,setsar=1" -frames:v 90 "${ENC[@]}" seg/s10.mp4

printf "file 'seg/%s.mp4'\n" s0 s1 s2 s3 s4 s5 s6 s7 s8 s9 s10 > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy base.mp4

# cut points for glitch hits
CUTS=(1 3 5 7 10 12 14 15 16 17)
G=""; for c in "${CUTS[@]}"; do G+="between(t,$(echo "$c-0.03" | bc),$(echo "$c+0.13" | bc))+"; done; G="${G%+}"

T=t
ffmpeg -v error -y -i base.mp4 -i music.wav \
 -loop 1 -t 20 -i $T/play.png -loop 1 -t 20 -i $T/date.png -loop 1 -t 20 -i $T/lugar.png \
 -loop 1 -t 20 -i $T/show.png -loop 1 -t 20 -i $T/nombre.png -loop 1 -t 20 -i $T/grid.png \
 -loop 1 -t 20 -i $T/final_top.png -loop 1 -t 20 -i $T/final_bottom.png -loop 1 -t 20 -i $T/scanlines.png \
 -filter_complex "\
 [0:v]format=yuv420p,eq=saturation=1.35:contrast=1.08:gamma=0.97,curves=r='0/0.04 1/1':b='0/0.10 1/0.96',format=rgba[g0];\
 [2]format=rgba,fade=in:st=0.7:d=0.01:alpha=1,fade=out:st=2.8:d=0.2:alpha=1[play];\
 [3]format=rgba,fade=in:st=1.0:d=0.01:alpha=1,fade=out:st=16.9:d=0.1:alpha=1[date];\
 [4]format=rgba,fade=in:st=1.2:d=0.25:alpha=1,fade=out:st=2.75:d=0.2:alpha=1[lugar];\
 [5]format=rgba,fade=in:st=3.15:d=0.3:alpha=1,fade=out:st=6.5:d=0.3:alpha=1[show];\
 [6]format=rgba,fade=in:st=7.25:d=0.3:alpha=1,fade=out:st=11.6:d=0.3:alpha=1[nom];\
 [7]format=rgba,fade=in:st=17.0:d=0.4:alpha=1[grid];\
 [8]format=rgba,fade=in:st=17.05:d=0.15:alpha=1[ftop];\
 [9]format=rgba,fade=in:st=17.6:d=0.4:alpha=1[fbot];\
 [g0]null[g1];\
 [g1][play]overlay=enable='between(t,0.7,3)'[g2];[g2][date]overlay=enable='between(t,1,17)'[g3];\
 [g3][lugar]overlay=enable='between(t,1.2,3)'[g4];[g4][show]overlay=enable='between(t,3.1,6.8)'[g5];\
 [g5][nom]overlay=enable='between(t,7.2,11.9)'[g6];[g6][ftop]overlay=enable='gte(t,17)'[g7];\
 [g7][fbot]overlay=enable='gte(t,17.6)'[g7b];[g7b][grid]overlay=enable='gte(t,17)'[g8];\
 [g8]rgbashift=rh=-4:bh=4,noise=alls=9:allf=t,drawbox=y='mod(t*1400,2400)-200':w=iw:h=60:color=white@0.10:t=fill:enable='between(t,4.2,4.9)+between(t,11.1,11.7)+between(t,18.2,18.8)'[g9];\
 [g9]split[n][x];[x]rgbashift=rh=-28:bh=28:rv=8:gv=-4,hue=h=35:s=1.6,noise=alls=45:allf=t[gl];\
 [n][gl]overlay=enable='$G'[g10];\
 [10]format=rgba[sl];[g10][sl]overlay,vignette=angle=PI/5,format=yuv420p[v];\
 [1:a]loudnorm=I=-14:TP=-1.5:LRA=7[a]" \
 -map "[v]" -map "[a]" -t 20 -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 30 \
 -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
echo done
