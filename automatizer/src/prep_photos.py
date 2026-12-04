"""Fotos de Néstor → recorte 9:16 con margen para movimiento de cámara y duotono carbón/marfil."""
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "photos"; OUT.mkdir(parents=True, exist_ok=True)
DARK, LIGHT = (27, 26, 24), (242, 234, 219)
# foto: desplazamiento horizontal del recorte (−1 izquierda … 1 derecha)
FOCUS = {"23": 0.0, "09": 0.0, "25": 0.1, "18": 0.0, "04": -0.45, "14": 0.05, "12": -0.1, "28": 0.0, "01": -0.05}
W, H = 1250, 2222
for n, fx in FOCUS.items():
    im = Image.open(ROOT / "photos" / f"nestor-{n}.jpg").convert("L")
    im = ImageEnhance.Contrast(im).enhance(1.08)
    s = H / im.height; im = im.resize((round(im.width * s), H), Image.LANCZOS)
    if im.width < W:
        s2 = W / im.width; im = im.resize((W, round(im.height * s2)), Image.LANCZOS)
    x0 = int((im.width - W) / 2 * (1 + fx)); im = im.crop((x0, 0, x0 + W, H))
    ImageOps.colorize(im, DARK, LIGHT).save(OUT / f"{n}.jpg", quality=94)
    print(n, im.size)
