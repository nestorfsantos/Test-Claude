"""Reel «El dinero sobre la mesa»: estilo Tarantino x VHS 80s sobre el video de lanzamientos digitales.
Uso: python3 -I reel_n1.py [--stills t,..]
"""
import sys, json
sys.path.insert(0, '/home/user/prod/scripts')
from lib80s import *

VID['N1'] = '/home/user/drive2/clip.mov'
OUT = '/home/user/Test-Claude/renders/reel_dinero_sobre_la_mesa/'
WORDS = json.load(open(WORK + 'n1_words.json'))
FIX = {0.30: 'HACES', 20.80: '¿POR QUÉ?', 24.60: 'YA', 31.46: 'ESCRÍBELES,', 32.62: 'CONTÁCTALAS,', 33.40: None, 33.60: 'LLÁMALAS', 39.94: 'ESTÁS'}
KEY = ('DINERO', 'MESA', 'CERRAR', 'SÍ', 'ESCRÍBELES', 'CONTÁCTALAS', 'LLÁMALAS', 'NO INTERESADOS')

def subs_for(a, b, maxc=17, extra_key=()):
    ws = []
    for s0, e0, w in WORDS:
        if s0 < a - 0.05 or s0 >= b: continue
        w = FIX.get(round(s0, 2), w.upper())
        if w is None: continue
        ws.append((s0, e0, w.strip(',.').upper() if not w.endswith(',') else w.upper()))
    groups = []; cur = []; last_e = None
    for s0, e0, w in ws:
        if cur and (len(' '.join(x[2] for x in cur) + ' ' + w) > maxc or (last_e is not None and s0 - last_e > 0.35) or cur[-1][2].endswith((',', '?'))):
            groups.append(cur); cur = []
        cur.append((s0, e0, w)); last_e = e0
    if cur: groups.append(cur)
    out = []
    for g in groups:
        txt = ' '.join(x[2] for x in g)
        col = 'y' if any(k in txt for k in KEY + tuple(extra_key)) else 'w'
        out.append((g[0][0], txt, col))
    return out

def clip(a, b, zooms=(), extra_key=(), **kw):
    c = Clip('N1', a, b, subs_for(a, b, extra_key=extra_key), zooms=zooms, zc=(0.5, 0.36), music=0.12, **kw)
    c.osd_date = 'DIC.01 1987'
    return c

def build():
    s = [
        Chapter('CAPÍTULO UNO', ['EL DINERO', 'SOBRE LA MESA'], 1.4),
        clip(0.0, 13.72, zooms=[(4.98, 1.22), (8.06, 1.32)]),
        clip(17.45, 20.72, zooms=[(19.42, 1.3)], snap=False),
        Freeze('N1', 20.6, 1.7, caption='UN MONTÓN DE DINERO', zoomv=1.3, zc=(0.5, 0.36)),
        Static(0.2),
        Chapter('CAPÍTULO DOS', ['¿SÍ', 'O NO?'], 1.2, size=230),
        clip(20.75, 26.3, zooms=[(25.16, 1.3)], extra_key=('UN NO',)),
        Chapter('CAPÍTULO TRES', ['LA LLAMADA'], 1.2, size=210),
        clip(26.3, 37.78, zooms=[(31.46, 1.2), (33.6, 1.35)]),
        clip(37.8, 43.5, zooms=[(41.38, 1.32)], flash_in=True),
        EndCard(2.9, big='CIERRA', l1='CON   UN   SÍ', l2='O   CON   UN   NO', date='TODO PROCESO COMERCIAL DEBE CERRAR', extra=(1.0, '¿YA LLAMASTE?')),
    ]
    for sc in s:
        if isinstance(sc, Freeze): sc.osd_date = 'DIC.01 1987'
    return s

if __name__ == '__main__':
    scenes = build()
    stills = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 and sys.argv[1] == '--stills' else None
    if len(sys.argv) > 1 and sys.argv[1] == '--plan':
        t = 0
        for sc in scenes:
            print(f'{t:6.2f} {sc.dur:5.2f} {type(sc).__name__}', getattr(sc, 'subs', '') and [x[1] for x in sc.subs][:12]); t += sc.dur
        print('TOTAL', round(t, 2)); sys.exit()
    render_reel('reel_dinero_sobre_la_mesa', scenes, OUT, stills=stills, bpm=100, music_seed=31)
