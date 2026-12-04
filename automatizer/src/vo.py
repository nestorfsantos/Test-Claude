"""Locución de referencia para «Automatizer» (17 s). Reutiliza el sintetizador del reel."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "reel" / "src"))
from vo import synth, resample  # noqa: E402
from piper import PiperVoice  # noqa: E402

VOICE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/voices/es_MX-claude-high.onnx"
SR = 48000
START = 0.3
BASE_LS = 0.89
# (id, hablado, subtítulo, pausa, destacado)
LINES = [
    ("a", "Hay una profesión nueva.", "Hay una profesión nueva.", 0.18, "nueva"),
    ("b", "Se llama: Automatáizer.", "Se llama Automatizer.", 0.35, "Automatizer"),
    ("c", "Un técnico en IA que automatiza procesos comerciales y administrativos.", "Un técnico en IA que automatiza\nprocesos comerciales y administrativos.", 0.22, "automatiza"),
    ("d", "Cotizaciones, seguimiento, facturas... se hacen solos.", "Cotizaciones, seguimiento, facturas…\nse hacen solos.", 0.2, "se hacen solos"),
    ("e", "Y usted pone el criterio.", "Y usted pone el criterio.", 0.35, "el criterio"),
    ("f", "¿Quiere saber cómo empezar? Sígame.", "¿Quiere saber cómo empezar?\nSígame.", 0.0, "Sígame"),
]

def main():
    v = PiperVoice.load(VOICE)
    out = [np.zeros(int(START * SR), np.float32)]; t = START; tim = []
    for lid, sp, sub, pause, hl in LINES:
        a, sr = synth(v, sp, BASE_LS * (1.08 if lid in ("b", "e") else 1.0)); a = resample(a, sr, SR)
        f = int(0.01 * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
        d = len(a) / SR; tim.append({"id": lid, "start": round(t, 3), "end": round(t + d, 3), "text": sub, "hl": hl})
        out += [a, np.zeros(int(pause * SR), np.float32)]; t += d + pause
    vo = np.concatenate(out); vo = vo / (np.max(np.abs(vo)) + 1e-9) * 0.89
    (ROOT / "build").mkdir(exist_ok=True)
    np.save(ROOT / "build" / "vo.npy", vo)
    json.dump({"sr": SR, "total": t, "lines": tim}, open(ROOT / "build" / "vo_timing.json", "w"), ensure_ascii=False, indent=1)
    print(f"VO {t:.2f}s"); [print(x["id"], x["start"], x["end"], x["text"].replace("\n", " / ")) for x in tim]

if __name__ == "__main__":
    main()
