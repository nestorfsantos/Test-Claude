import sys, json
sys.path.insert(0, sys.argv[1])
from PIL import Image
from make_video import Shot
from make_video2 import DialogShot, EndShot, Bubble, render
S, which, limit = sys.argv[1], sys.argv[2], (int(sys.argv[3]) if len(sys.argv) > 3 else None)
D = f'{S}/p2'
orig = Image.open(f'{D}/{which}.png').convert('RGB')
clean = Image.open(f'{D}/{which}_clean.png').convert('RGB')
meta = json.load(open(f'{D}/{which}_bubmeta.json'))
def B(*keys, **kw):
    return [Bubble(f'{D}/bub_{which}_{k}.png', meta[str(k)]['box'], **kw) for k in keys]
if which == 'C':
    shots = [
      Shot('intro', orig, None, 2.5), Shot('title', orig, (0, 0, 700, 455), 2.0, sfx=[('pop', .05)]),
      DialogShot(clean, orig, (8, 8, 2040, 455), B(0, 1, 2)),
      DialogShot(clean, orig, (8, 470, 955, 805), B(3, 6)),
      DialogShot(clean, orig, (975, 470, 2040, 805), B('ve', 5, 4)),
      DialogShot(clean, orig, (8, 828, 2040, 1098), B(8, 9, 11, 12, 7, 10)),
      DialogShot(clean, orig, (8, 1110, 1180, 1495), [], fit=True, min_dur=3.2, shake=(0.6, 1.6), extra_sfx=[('spray', .45)]),
      DialogShot(clean, orig, (1190, 1110, 2040, 1495), B('barato'), fit=True, lead=1.6),
      DialogShot(clean, orig, (8, 1515, 2040, 1795), B('aver', 16, 17, 'pag', 'donde', 'prot', 'como')),
      DialogShot(clean, orig, (8, 1812, 2040, 2150), B('bueno', 20, 19, 18)),
      DialogShot(clean, orig, (8, 2171, 2040, 2470), B(22, 21, 23)),
      EndShot(orig, (0, 2489, 2047, 2932), 6.5, (1105, 1611)),
    ]
    out = 'Eso_trae_piso_nuevo'
else:
    shots = [
      Shot('intro', orig, None, 2.5), Shot('title', orig, (0, 0, 611, 422), 2.0, sfx=[('pop', .05)]),
      DialogShot(clean, orig, (8, 9, 2040, 589), B('dos', 0)),
      DialogShot(clean, orig, (8, 604, 1040, 1004), B(1, 2, 6)),
      DialogShot(clean, orig, (1060, 604, 2040, 1004), B(3, 5, 4)),
      DialogShot(clean, orig, (8, 1022, 2040, 1329), B(7, 8, 'claro', 9, 10)),
      DialogShot(clean, orig, (8, 1344, 2040, 1804), B(11), fit=True, lead=1.2, shake=(0.5, 1.5), extra_sfx=[('spray', .4)]),
      DialogShot(clean, orig, (8, 1822, 980, 2200), B(13)),
      DialogShot(clean, orig, (1000, 1822, 1800, 2200), B(12, 'nadie')),
      DialogShot(clean, orig, (8, 2211, 2040, 2478), B(14, 15, 16, 17)),
      EndShot(orig, (0, 2489, 2054, 2932), 6.5, (1105, 1611)),
    ]
    out = 'La_confianza_empieza_por_la_fachada'
if limit: shots = shots[:limit]
render(shots, orig, f'{S}/out/{out}.mp4')
