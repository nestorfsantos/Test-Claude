# La tarea del billón de dólares — reel vertical

Entregables en `output/`:
- `la-tarea-del-billon.mp4`: 1080×1920, 30 fps, 90 s, H.264 + AAC 48 kHz, −14,5 LUFS, subtítulos quemados.
- `la-tarea-del-billon.srt`: los mismos subtítulos, para subirlos aparte a cada plataforma.

## Cómo se hizo
- `src/vo.py`: locución sintética de referencia (Piper `es_MX-claude-high`), generada frase por frase. Escribe `build/vo_timing.json`, y de ese archivo salen todos los cortes y subtítulos.
- `src/render.js`: motion graphics 2.5D en canvas (`@napi-rs/canvas`). Todos los títulos, cifras, celdas y mensajes son capas de texto que se editan aquí.
- `src/audio.py`: música original sintetizada (pulso electrónico + motivo de guitarra limpia), efectos de papel, RETURN, reloj y teléfono, y mezcla con ducking.
- `src/build.sh`: pipeline completo. Ejemplo: `SKIP_VO=1 src/build.sh` para conservar la locución actual.

## Para cambiar la voz por la de Néstor
1. Reemplazar `build/vo.npy` por su grabación (mono, 48 kHz) y ajustar `start`/`end` de cada frase en `build/vo_timing.json`.
2. Ejecutar `SKIP_VO=1 src/build.sh`. Los cortes, la música y los subtítulos se recalculan solos.
