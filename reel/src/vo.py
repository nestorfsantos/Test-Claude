"""Locución de referencia: sintetiza cada bloque de VOZ por frases y arma la pista.

Cada entrada: (id, texto_hablado, texto_subtítulo, pausa_después_s, palabra_destacada)
La pista resultante y los tiempos (build/vo_timing.json) gobiernan cortes y subtítulos.
"""
import json, wave, io, sys
from pathlib import Path
import numpy as np
from piper import PiperVoice, SynthesisConfig

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
VOICE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/voices/es_MX-claude-high.onnx"
SR_OUT = 48000
START_OFFSET = 0.55  # papel y patio antes de la primera palabra
BASE_LS = 0.93
PAUSE_K = 0.8

# (id, hablado, subtítulo, pausa, destacado)
LINES = [
    # ESCENA 1
    ("s1a", "Mi primer negocio fue en el recreo.", "Mi primer negocio\nfue en el recreo.", 0.35, "negocio"),
    ("s1b", "A los nueve años, aprendí a programar en BASIC,", "A los nueve años aprendí\na programar en BASIC", 0.12, "BASIC"),
    ("s1c", "en un Commodore 64.", "en un Commodore 64.", 0.45, "Commodore 64"),
    ("s1d", "¿Qué me compraban mis compañeros?", "¿Qué me compraban\nmis compañeros?", 0.35, None),
    ("s1e", "La tarea de matemáticas resuelta.", "La tarea de matemáticas\nresuelta.", 0.55, "resuelta"),
    ("s1f", "Ninguno me pidió una demo.", "Ninguno me pidió una demo.", 1.25, "demo"),
    # ESCENA 2
    ("s2a", "Cuarenta años después, leo a Julien Bek, de Sequoia.", "Cuarenta años después,\nleo a Julien Bek, de Sequoia.", 0.35, "Sequoia"),
    ("s2b", "Dice que la próxima empresa de un billón de dólares", "Dice que la próxima empresa\nde un billón de dólares", 0.05, "un billón de dólares"),
    ("s2c", "podría usar software para vender el trabajo terminado.", "podría usar software para\nvender el trabajo terminado.", 0.55, "podría"),
    ("s2d", "Y yo pensando...", "Y yo pensando…", 0.45, None),
    ("s2e", "cobré muy barato esa tarea.", "cobré muy barato esa tarea.", 1.0, "muy barato"),
    # ESCENA 3
    ("s3a", "Viernes, cinco de la tarde.", "Viernes, cinco de la tarde.", 0.3, "cinco de la tarde"),
    ("s3b", "Su equipo mandó cuarenta cotizaciones.", "Su equipo mandó\ncuarenta cotizaciones.", 0.35, "cuarenta"),
    ("s3c", "La IA le sugiere un mensaje precioso.", "La IA le sugiere\nun mensaje precioso.", 0.45, "precioso"),
    ("s3d", "¿Quién revisa las cuarenta?", "¿Quién revisa las cuarenta?", 0.25, None),
    ("s3e", "Usted.", "Usted.", 0.6, "Usted"),
    ("s3f", "¿Quién llama al cliente?", "¿Quién llama al cliente?", 0.75, None),
    ("s3g", "También usted.", "También usted.", 1.05, "usted"),
    # ESCENA 4
    ("s4a", "Según Sequoia, por cada dólar que se gasta en software,", "Según Sequoia, por cada dólar\nque se gasta en software,", 0.1, "cada dólar"),
    ("s4b", "se gastan seis en servicios.", "se gastan seis en servicios.", 0.45, "seis"),
    ("s4c", "Mire dónde están esos seis.", "Mire dónde están esos seis.", 1.6, "esos seis"),
    # ESCENA 5
    ("s5a", "¿Cómo lo vendería yo?", "¿Cómo lo vendería yo?", 0.4, None),
    ("s5b", "Uno: escoja una tarea por la que ya pagan.", "Uno: escoja una tarea\npor la que ya pagan.", 0.45, "ya pagan"),
    ("s5c", "Dos: prometa algo que el cliente pueda comprobar.", "Dos: prometa algo que\nel cliente pueda comprobar.", 0.3, "comprobar"),
    ("s5d", "El viernes le entrego sus cuarenta cotizaciones, con el seguimiento hecho.", "«El viernes le entrego\nsus cuarenta cotizaciones||con el seguimiento hecho».", 0.45, "seguimiento hecho"),
    ("s5e", "Tres: use la IA para revisar fechas y preparar mensajes.", "Tres: use la IA para revisar\nfechas y preparar mensajes.", 0.35, "la IA"),
    ("s5f", "Cuando el comprador diga: está muy caro,", "Cuando el comprador diga\n«está muy caro»,", 0.7, "está muy caro"),
    ("s5g", "ahí entra usted.", "ahí entra usted.", 1.0, "usted"),
    # ESCENA 6
    ("s6a", "Si usted tiene más de cuarenta, abra su WhatsApp.", "Si usted tiene más de cuarenta,\nabra su WhatsApp.", 0.3, "más de cuarenta"),
    ("s6b", "Busque ese mensaje que empieza:", "Busque ese mensaje\nque empieza:", 0.12, None),
    ("s6c", "Oiga, usted que sabe de esto...", "«Oiga, usted que\nsabe de esto…»", 0.45, "usted que sabe"),
    ("s6d", "¿Qué le piden después de esos punticos?", "¿Qué le piden después\nde esos punticos?", 0.3, "punticos"),
    ("s6e", "Cuéntemelo en los comentarios.", "Cuéntemelo en los comentarios.", 0.0, "comentarios"),
]

# Ritmo: conversado, sin prisa. Remates con humor seco un poco más lentos.
SLOW = {"s1f": 1.12, "s2e": 1.12, "s3g": 1.1, "s5g": 1.08, "s6c": 1.08}


def synth(voice, text, ls):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=ls, noise_scale=0.6, noise_w_scale=0.75))
    buf.seek(0)
    with wave.open(buf, "rb") as r:
        sr = r.getframerate()
        a = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    # recorta silencios de bordes
    thr = 0.012
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx):
        a = a[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.06 * sr)]
    return a, sr


def resample(a, sr, sr2):
    n = int(len(a) * sr2 / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def main():
    voice = PiperVoice.load(VOICE)
    BUILD.mkdir(exist_ok=True)
    out = [np.zeros(int(START_OFFSET * SR_OUT), np.float32)]
    t = START_OFFSET
    timing = []
    for lid, spoken, sub, pause, hl in LINES:
        a, sr = synth(voice, spoken, BASE_LS * SLOW.get(lid, 1.0))
        a = resample(a, sr, SR_OUT)
        fade = int(0.01 * SR_OUT)
        a[:fade] *= np.linspace(0, 1, fade)
        a[-fade:] *= np.linspace(1, 0, fade)
        d = len(a) / SR_OUT
        timing.append({"id": lid, "start": round(t, 3), "end": round(t + d, 3), "text": sub, "hl": hl})
        out.append(a)
        pause *= PAUSE_K
        out.append(np.zeros(int(pause * SR_OUT), np.float32))
        t += d + pause
    vo = np.concatenate(out)
    vo = vo / (np.max(np.abs(vo)) + 1e-9) * 0.89
    np.save(BUILD / "vo.npy", vo)
    json.dump({"sr": SR_OUT, "total": t, "lines": timing}, open(BUILD / "vo_timing.json", "w"), ensure_ascii=False, indent=1)
    print(f"VO total {t:.2f}s")
    for x in timing:
        print(f'{x["id"]} {x["start"]:6.2f}-{x["end"]:6.2f} {x["text"].replace(chr(10), " / ")}')


if __name__ == "__main__":
    main()
