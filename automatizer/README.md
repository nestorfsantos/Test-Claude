# Automatizer: reel de 17 s

`output/automatizer.mp4`: 1080×1920, 30 fps, 17 s, −14,5 LUFS, subtítulos quemados. Los subtítulos también van aparte en `output/automatizer.srt`.

Usa los retratos reales de Néstor (`photos/`, sacados del álbum «Fotos Nestor estudio y referencia») como fotografías con movimiento de cámara, en duotono carbón/marfil con acentos ocre.

Para regenerarlo: `SKIP_VO=1 src/build.sh`. Usa las fuentes y la librería de síntesis de `../reel`, así que hay que correr antes `npm i` dentro de `reel/`. Para cambiar a la voz real de Néstor, reemplaza `build/vo.npy` (mono, 48 kHz) y ajusta los tiempos de cada frase en `build/vo_timing.json`.

## Versión musical (sin narración)
`output/automatizer-musical.mp4`: 17 s, pista instrumental original a 120 BPM (bombo, bajo con bombeo, guitarra distorsionada, subidas e impactos en cada corte). Los textos están animados al ritmo, e incluye una secuencia de demanda: vacantes «Se busca Automatizer» y avisos en el teléfono.
Para regenerarla: `src/build_v2.sh` (`src/render_v2.js` + `src/audio_v2.py`).

## Versión Save the Cat (45 s, sin narración)
`output/automatizer-save-the-cat.mp4`: la historia sigue los 15 beats de Blake Snyder comprimidos en 45 s, con género Golden Fleece y el tema «Nadie compra demos: compran trabajo terminado». La música sigue el arco emocional de la historia.
Para regenerarla: `src/build_v3.sh`. Las escenas se editan en `src/v3_shots.js`; `src/render_v3.js` se genera solo. La música está en `src/audio_v3.py`.

## Versión con póster de cine (49 s)
`output/automatizer-poster-save-the-cat.mp4`: abre con un póster original de 4 s (título AUTOMATIZER, frase gancho, bloque de créditos y «ESTRENO HOY») y sigue con la versión Save the Cat. El póster fijo está en `output/automatizer-poster.png`.
Para regenerarla: `src/build_v4.sh`, después de `src/build_v3.sh`. El póster se edita en `src/poster_shots.js` y su entrada sonora en `src/audio_poster.py`.
