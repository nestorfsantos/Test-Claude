# Automatizer: reel de 17 s

`output/automatizer.mp4`: 1080×1920, 30 fps, 17 s, −14,5 LUFS, subtítulos quemados. Los subtítulos también van aparte en `output/automatizer.srt`.

Usa los retratos reales de Néstor (`photos/`, sacados del álbum «Fotos Nestor estudio y referencia») como fotografías con movimiento de cámara, en duotono carbón/marfil con acentos ocre.

Para regenerarlo: `SKIP_VO=1 src/build.sh`. Usa las fuentes y la librería de síntesis de `../reel`, así que hay que correr antes `npm i` dentro de `reel/`. Para cambiar a la voz real de Néstor, reemplaza `build/vo.npy` (mono, 48 kHz) y ajusta los tiempos de cada frase en `build/vo_timing.json`.

## Versión musical (sin narración)
`output/automatizer-musical.mp4`: 17 s, pista instrumental original a 120 BPM (bombo, bajo con bombeo, guitarra distorsionada, subidas e impactos en cada corte). Los textos están animados al ritmo, e incluye una secuencia de demanda: vacantes «Se busca Automatizer» y avisos en el teléfono.
Para regenerarla: `src/build_v2.sh` (`src/render_v2.js` + `src/audio_v2.py`).
