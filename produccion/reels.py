"""Los 4 reels de Black Friday Sherpas Financieros (5 años de membresía).
Uso: python3 -I reels.py <A|B|C|D> [--stills t1,t2,...]
"""
import sys, math
sys.path.insert(0, '/home/user/prod/scripts')
from lib80s import *

OUT = '/home/user/Test-Claude/renders/finales/'

# ---------------- real-footage segments (src seconds) ----------------
SEG = {
    'HOOK': ('V1', 2.25, 5.65, [(2.38, 'PARA MÍ'), (3.16, 'ESTA ES LA OFERTA'), (3.86, 'MÁS JUGOSA', 'y'), (4.58, 'DEL BLACK FRIDAY')]),
    'MEMB': ('V5', 3.35, 7.55, [(3.45, '¡CINCO AÑOS'), (4.2, 'DE MEMBRESÍA'), (5.0, 'DE SHERPAS FINANCIEROS!', 'y'), (6.15, '¡Y PILLA TODO'), (6.7, 'LO QUE SE PUEDE LLEVAR!')]),
    'METOD': ('V6', 1.35, 6.4, [(1.4, '5 AÑOS', 'y'), (2.35, 'DONDE USTED VA A PODER'), (3.0, 'TENER ACCESO A TODAS'), (4.1, 'LAS ACTUALIZACIONES'), (5.0, 'QUE HAYA EN LA METODOLOGÍA')]),
    'CALC': ('V6', 9.0, 11.65, [(9.0, '5 AÑOS DE', 'y'), (9.55, 'CALCULADORAS'), (10.2, 'CON INTELIGENCIA ARTIFICIAL')]),
    'INV': ('V4', 2.6, 6.92, [(2.65, '5 AÑOS', 'y'), (3.4, 'DE OPORTUNIDADES'), (4.1, 'DE INVERSIÓN'), (5.85, 'PARA TODA LA COMUNIDAD')]),
    'PROF1': ('V4', 7.9, 10.3, [(7.95, '5 AÑOS', 'y'), (8.65, 'DE PROFES,'), (9.25, 'CLASES GRUPALES')]),
    'PROF2': ('V4', 11.6, 13.65, [(11.65, 'SESIONES DE'), (12.25, 'FINANZAS EMOCIONALES', 'y')]),
    'COMUN': ('V3', 2.2, 5.75, [(2.25, '5 AÑOS', 'y'), (3.05, 'DE COMUNIDAD,'), (4.15, 'EVENTOS,'), (4.95, 'DESCUENTOS')]),
    'PARCH': ('V3', 11.95, 16.15, [(12.0, 'Y PARCHES EN DIFERENTES'), (13.15, 'CIUDADES DE COLOMBIA'), (14.05, 'PARA COMPARTIR CON USTEDES'), (15.25, 'Y PASARLA BUENO', 'y')]),
    'CTA1': ('V2', 3.85, 9.6, [(3.9, 'Y TODO ESTO'), (4.75, 'LO PUEDES ASEGURAR'), (5.55, 'ENTRANDO AL K2,'), (6.55, 'PERO OJO,', 'y'), (7.15, 'MÁXIMO HASTA'), (8.35, 'EL 27 DE NOVIEMBRE', 'y')]),
    'CTA2': ('V2', 9.95, 12.65, [(10.0, 'DALE CLIC AL BOTÓN'), (10.95, 'Y ASEGURA'), (11.35, '5 AÑOS DE MEMBRESÍA', 'y')]),
}
ZC = {'V1': (0.55, 0.53), 'V2': (0.5, 0.5), 'V3': (0.5, 0.42), 'V4': (0.5, 0.42), 'V5': (0.5, 0.38), 'V6': (0.5, 0.42)}
ZOOM = {'HOOK': 4.16, 'MEMB': 5.0, 'CTA1': 6.55, 'CTA2': 11.35}

def clip(key, **kw):
    vid, a, b, subs = SEG[key]
    kw.setdefault('zc', ZC[vid])
    if key in ZOOM and 'zooms' not in kw: kw['zooms'] = [(ZOOM[key], 1.3 if key == 'HOOK' else 1.2)]
    return Clip(vid, a, b, subs, **kw)

def name_freeze(): return Freeze('V1', 5.6, 1.6, name=('TIAN', 'RODRÍGUEZ', 'SHERPA FINANCIERO.  PELIGROSO CON UNA CALCULADORA.'), zoomv=1.38, zc=(0.55, 0.53))

def with_tts(scene, events):
    scene.tts_events = events; return scene

def drone(scene): scene.mstyle = 'drone'; return scene

def seq_voice(phrases, kind, start=0.6, gap=0.22, voice='es_MX-ald-medium', length=0.82):
    """synthesize phrases separately -> list of (t0, audio, caption) + end time"""
    out = []; t = start
    for ph, cap in phrases:
        a = tts(ph, voice, kind, length); out.append((t, a, cap)); t += len(a) / SR + gap
    return out, t

def caps_from(seq, y=330, kind='top1', col=WHITE):
    cards = []
    for k, (t0, a, cap) in enumerate(seq):
        if not cap: continue
        t1 = seq[k + 1][0] if k + 1 < len(seq) else t0 + len(a) / SR + 0.5
        cards.append(dict(t0=t0, t1=t1, kind=kind, text=cap, y=y, col=col, sfx=None))
    return cards

# ======================= REEL A: «Directo» (versión base Save the Cat) =======================
def reel_A():
    pup = Puppet('foto4'); pup_x = Puppet('foto1b'); pup_g = Puppet('foto4', gray=True)
    s = [
        Chapter('CAPÍTULO UNO', ['LA OFERTA', 'MÁS JUGOSA'], 1.4),
        clip('HOOK'),
        name_freeze(),
        Static(0.25),
        PuppetShot(4.2, 'city', pup, cards=[
            dict(t0=0.15, t1=1.75, kind='top1', text='NORMALMENTE:'), dict(t0=0.6, t1=1.75, kind='top2', text='1 AÑO.'),
            dict(t0=1.9, kind='top1', text='ESTE BLACK FRIDAY:'), dict(t0=2.5, kind='top2', text='5 AÑOS.', col=YEL, glow=PINK, size=300)],
            talk=[(0.15, 1.6), (1.9, 3.9)], zooms=[(2.5, 1.14, 0.5, 0.4)]),
        TypeCard(['SI ALGUNA VEZ LLEGASTE A FIN DE MES', 'SIN SABER EN QUÉ SE TE FUE LA PLATA...', 'YO TAMBIÉN.'], 4.3, hl={2: YEL}),
        Chapter('CAPÍTULO DOS', ['LO QUE', 'TE LLEVAS'], 1.2),
        clip('MEMB'),
        clip('METOD', flash_in=True), clip('CALC', flash_in=True), clip('INV', flash_in=True), clip('PROF1', flash_in=True), clip('COMUN', flash_in=True),
        PuppetShot(3.7, 'night', pup_x, pos=(540, 820), cards=[
            dict(t0=0.15, kind='top1', text='¿5 AÑOS SUENA A MUCHO?', y=330),
            dict(t0=1.4, kind='top2', text='ES LO QUE TOMA', size=150, y=500),
            dict(t0=2.1, kind='top2', text='CAMBIAR DE VERDAD.', col=YEL, glow=PINK, size=150, y=660)]),
        Split(3.6, 'V5', 4.0, pup_g, cards=[dict(t0=0.7, text='TÚ, EN 2031:', y=1300, col=YEL),
                                            dict(t0=1.4, text='PLATA ORGANIZADA. INVIRTIENDO. TRANQUILO.', y=1430, size=70)]),
        Chapter('CAPÍTULO FINAL', ['EL BOTÓN'], 1.1),
        clip('CTA1'), clip('CTA2'),
        EndCard(2.8, extra=(1.0, '¡CHAO, PESCAOS!')),
    ]
    return s, dict(bpm=112)

# ======================= REEL B: «El tráiler» =======================
def statement_extra(fr, t, k, r, stage):
    if stage != 'front': return
    sp = Image.new('RGBA', (300, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(sp)
    d.rectangle([0, 0, 299, 379], fill=CREAM + (255,), outline=BLACK + (255,), width=4)
    d.text((150, 50), 'EXTRACTO', font=font(BEBAS, 56), fill=BLACK, anchor='mm')
    for y in range(100, 280, 30): d.line([30, y, 270, y], fill=(120, 120, 120, 255), width=4)
    d.text((150, 330), 'SALDO: $0', font=font(ANTON, 54), fill=(200, 20, 20), anchor='mm')
    sp = sp.rotate(-8 + 3 * math.sin(k), expand=True, resample=Image.BICUBIC)
    fr.alpha_composite(sp, (int(380 + r.integers(-4, 4)), int(1180 + r.integers(-4, 4))))

def lightning_extra(times):
    def f(fr, t, k, r, stage):
        if stage != 'back': return
        for t0 in times:
            if t0 <= t < t0 + 0.25:
                lay = Image.new('RGBA', fr.size, (255, 255, 255, 90)); lightning(ImageDraw.Draw(lay), np.random.default_rng(int(t0 * 10)), int(200 + 600 * ((t0 * 7) % 1)), 0, 1100)
                fr.alpha_composite(lay)
    return f

def explosion_extra(t0, x=540, y=1000):
    r0 = np.random.default_rng(3); bursts = [burst_sprite(np.random.default_rng(s)) for s in range(4)]
    def f(fr, t, k, r, stage):
        if stage != 'back' or t < t0 or t > t0 + 1.4: return
        u = (t - t0) / 1.4; b = bursts[k % 4]; s = 0.6 + 1.4 * min(1, u * 3)
        bb = b.resize((int(b.width * s), int(b.height * s)), Image.BICUBIC)
        if u > 0.7: bb.putalpha(bb.split()[3].point(lambda v: int(v * (1 - (u - 0.7) / 0.3))))
        safe_paste(fr, bb, x - bb.width // 2, y - bb.height // 2)
    return f

def reel_B():
    N = lambda s: tts(s, 'es_MX-ald-medium', 'narrator')
    n1 = N('En un mundo... donde la quincena... se acaba el día dieciséis.'); n2 = N('Un hombre.'); n3 = N('Una calculadora.')
    n4 = N('Y una oferta... que nadie vio venir.'); n5 = N('Este Black Friday... la plata... deja de ser el enemigo.')
    n6 = N('Solo en cines.'); n7 = N('Digo... hasta el viernes veintisiete de noviembre.')
    L = lambda a: len(a) / SR
    pup5 = Puppet('foto5'); pupc = Puppet('foto4', sunglasses=True)
    d1 = L(n1) + 1.2
    b1 = PuppetShot(d1, 'apartment', pup5, pos=(540, 700), extras=[lightning_extra([0.25, d1 - 1.2]), statement_extra], beep=False,
                    cards=[dict(t0=0.5, t1=0.5 + L(n1) * 0.55, kind='low', text='EN UN MUNDO DONDE LA QUINCENA', size=92, sfx=None),
                           dict(t0=0.5 + L(n1) * 0.55, kind='low', text='SE ACABA EL DÍA 16...', size=110, col=YEL, sfx=None)], music=0.5, grid=False)
    b1.sfx_events = [(0.25, 'thunder', 0.8), (d1 - 1.2, 'thunder', 0.6)]
    drone(with_tts(b1, [(0.5, n1, 1.0)]))
    b2 = drone(with_tts(Clip('V1', 0.2, 2.3, [(0.55, 'UN HOMBRE.', 'y')], look='film', osd=False, mute=True, snap=False, music=0.5), [(0.3, n2, 1.0)]))
    b3 = drone(with_tts(TypeCard(['UNA CALCULADORA.'], L(n3) + 0.5, size=110, music=0.4), [(0.1, n3, 1.0)]))
    b4 = clip('CALC', look='film', osd=False, music=0.35); b4.mstyle = 'drone'
    b5 = drone(with_tts(TypeCard(['Y UNA OFERTA...', 'QUE NADIE VIO VENIR.'], L(n4) + 0.5, size=100, music=0.4, hl={1: YEL}, cps=22), [(0.1, n4, 1.0)]))
    b6 = clip('HOOK', look='film', osd=False, music=0.3); b6.mstyle = 'drone'
    b7 = PuppetShot(5.0, 'rooftop', pupc, pos=(540, 760), grid=False, extras=[explosion_extra(3.0, 540, 1050)], shake_at=[(3.0, 3.6, 14)],
                    cards=[dict(t0=0.2, t1=2.1, kind='top1', text='NORMALMENTE LES DAMOS'), dict(t0=0.8, t1=2.1, kind='top2', text='UN AÑO.'),
                           dict(t0=2.2, kind='top1', text='ESTA VEZ...'), dict(t0=3.0, kind='top2', text='SON CINCO.', col=YEL, glow=PINK, size=280, sfx='impact', sg=1.0)],
                    talk=[(0.2, 1.8), (2.2, 3.6)], music=0.6)
    montage = [clip(k, look='film', osd=False, flash_in=True, music=0.45) for k in ('INV', 'PROF1', 'COMUN')]
    montage.append(Clip('V3', 15.2, 16.15, [(15.25, 'Y PASARLA BUENO', 'y')], look='film', osd=False, flash_in=True, music=0.45))
    b9 = with_tts(EndCard(L(n5) + 1.0, big='5 AÑOS', date='', crt=False, music=0.6), [(0.4, n5, 1.0)])
    def cines(t, i):
        img = Image.new('RGB', (W, H), (8, 6, 5)); lay = new_layer()
        text(lay, (W // 2, 820), 'SOLO EN CINES', font(ANTON, 170), WHITE)
        if t > L(n6) + 0.25: ImageDraw.Draw(lay).line([90, 840, 990, 790], fill=(230, 20, 30), width=26)
        if t > L(n6) + 0.5:
            text(lay, (W // 2, 1060), 'HASTA EL VIERNES', font(ANTON, 140 * pop(t, L(n6) + 0.5, 0.1, 0.2)), YEL)
            text(lay, (W // 2, 1230), '27 DE NOVIEMBRE', font(ANTON, 140 * pop(t, L(n6) + 0.5, 0.1, 0.2)), YEL)
        img.paste(lay, (0, 0), lay); return film(np.asarray(img), i, 1.1)
    def cines_a(A, t0): A.fxs('stamp', t0 + L(n6) + 0.25, 0.8); A.fxs('impact', t0 + L(n6) + 0.5, 0.7, 1.0)
    b10 = with_tts(Custom(L(n6) + L(n7) + 0.9, cines, cines_a, music=0.3), [(0.1, n6, 1.0), (L(n6) + 0.45, n7, 1.0)])
    s = [b1, b2, b3, b4, b5, b6, b7] + montage + [b9, b10, clip('CTA2', look='film', osd=False), EndCard(2.6, extra=(0.9, '¡CHAO, PESCAOS!'))]
    return s, dict(bpm=96, notes=(41.2, 41.2, 82.4, 41.2, 49, 41.2, 36.7, 61.7), chord=(164.8, 196, 246.9))

# ======================= REEL C: «Regreso al 2031» =======================
def reel_C():
    p31 = Puppet('foto4', gray=True, fanny=True)
    car = car_sprite(); car = car.resize((int(car.width * 0.72), int(car.height * 0.72)), Image.LANCZOS)
    carP, carS, _ = paperize(car, 10)
    def car_extra(mode):
        def f(fr, t, k, r, stage):
            if stage != 'front': return
            if mode == 'arrive':
                u = min(1, max(0, (t - 0.6) / 1.0)); x = -700 + 720 * (1 - (1 - u) ** 2); y = 1440
                if t < 0.6: return
            elif mode == 'park': x, y = 20, 1440
            else:   # leave: sputter then off to the right
                if t < 1.2: x, y = 20 + int(r.integers(-8, 9)), 1440 + int(r.integers(-6, 7))
                else: x, y = 20 + (t - 1.2) ** 2 * 2600, 1440
            if mode != 'arrive' or t >= 0.6:
                paste_paper(fr, carP, x, y, carS)
                if mode == 'arrive' and t < 1.7 or mode == 'leave' and t > 1.2:   # sparks
                    d = ImageDraw.Draw(fr)
                    for _ in range(14):
                        sx = x + int(r.integers(80, 600)); sy = y + int(r.integers(220, 320))
                        d.line([sx, sy, sx + int(r.integers(-60, 60)), sy - int(r.integers(20, 120))], fill=(255, 230, 80, 255), width=4)
                if mode == 'leave' and t < 1.2 and k % 3 == 0:   # smoke puffs
                    d = ImageDraw.Draw(fr)
                    for j in range(3): d.ellipse([x + 560 + j * 40, y + 200 - j * 50, x + 660 + j * 50, y + 290 - j * 40], fill=(200, 200, 205, 200), outline=CREAM)
        return f
    def lightning_bg(t0s):
        def f(fr, t, k, r, stage):
            if stage != 'back': return
            for t0 in t0s:
                if t0 <= t < t0 + 0.35:
                    lay = Image.new('RGBA', fr.size, (150, 200, 255, 70)); d = ImageDraw.Draw(lay)
                    for j in range(3): lightning(d, np.random.default_rng(k * 7 + j), int(r.integers(100, 980)), 0, 1500, (150, 220, 255), 12)
                    fr.alpha_composite(lay)
        return f
    hidden = lambda t: t < 1.9
    c2 = PuppetShot(7.6, 'garage', p31, pos=(640, 760), extras=[lightning_bg([0.15, 0.7, 1.3]), car_extra('arrive')], hide_puppet=hidden,
                    cards=[dict(t0=2.1, t1=4.4, kind='bubble', text=['¡NO HAY TIEMPO!', '¡VENGO DEL 2031!'], pos=(470, 470), tail=(600, 780)),
                           dict(t0=4.6, kind='bubble', text=['TENGO FONDO DE EMERGENCIA,', 'INVERSIONES Y PAZ MENTAL.'], pos=(540, 470), tail=(620, 790), size=66)],
                    talk=[(2.1, 4.2), (4.6, 7.2)], shake_at=[(1.5, 1.8, 10)], music=0.45)
    c2.sfx_events = [(0.15, 'thunder', 0.9), (0.6, 'whoosh', 0.8), (1.55, 'impact', 0.9), (1.9, 'stamp', 0.6)]
    c4 = PuppetShot(3.6, 'garage', p31, pos=(640, 760), extras=[car_extra('park')],
                    cards=[dict(t0=0.15, t1=1.85, kind='bubble', text=['Y LOS CARROS', 'TODAVÍA NO VUELAN.'], pos=(500, 470), tail=(610, 790)),
                           dict(t0=1.9, kind='bubble', text=['PERO ESO ES APARTE.'], pos=(540, 470), tail=(630, 790))],
                    talk=[(0.15, 1.7), (1.9, 3.3)], music=0.45)
    def fade6(t):
        if t < 3.4: return 1.0
        return 0.25 + 0.3 * (0.5 + 0.5 * math.sin(t * 9)) + 0.2 * (int(t * 12) % 3 == 0)
    c6 = PuppetShot(6.2, 'garage', p31, pos=(640, 760), extras=[car_extra('park')], fade=fade6,
                    cards=[dict(t0=0.15, t1=2.9, kind='bubble', text=['ESTE BLACK FRIDAY SHERPAS DA', '5 AÑOS DE MEMBRESÍA EN VEZ DE 1.'], pos=(540, 470), tail=(620, 790), size=64),
                           dict(t0=3.0, kind='bubble', text=['¡ENTRA ANTES DEL VIERNES 27', 'O EL FUTURO SE BORRA!'], pos=(540, 470), tail=(620, 790), size=64)],
                    talk=[(0.15, 2.8), (3.0, 5.8)], music=0.45)
    c6.sfx_events = [(3.4, 'zap', 0.6), (4.4, 'zap', 0.5), (5.3, 'zap', 0.5)]
    labels = [('CALC', 'AÑO 1', None), ('INV', 'AÑO 2', None), ('PROF1', 'AÑO 3', None), ('PROF2', 'AÑO 4', 'UNA LÁGRIMA. NORMAL.'), ('PARCH', 'AÑO 5', 'ALGUIEN TRAJO EMPANADAS')]
    montage = [clip(k, label=lb, sublabel=sb, flash_in=True, music=0.55) for k, lb, sb in labels]
    c9 = PuppetShot(4.8, 'garage', p31, pos=(640, 760), extras=[car_extra('park')],
                    cards=[dict(t0=0.15, t1=2.3, kind='bubble', text=['UF. AHORA SÍ.', 'CLIC EN EL BOTÓN.'], pos=(500, 470), tail=(610, 790)),
                           dict(t0=2.4, kind='bubble', text=['Y DEJA DE COMPRAR', 'CAFÉ DE 18 MIL.'], pos=(520, 470), tail=(620, 790))],
                    talk=[(0.15, 2.1), (2.4, 4.5)], music=0.45)
    c10 = PuppetShot(2.3, 'garage', None, extras=[car_extra('leave')], music=0.3)
    c10.sfx_events = [(0.0, 'sputter', 0.9), (1.2, 'whoosh', 0.9), (1.25, 'thunder', 0.5)]
    s = [Chapter('CAPÍTULO UNO', ['REGRESO', 'AL 2031'], 1.4), c2,
         Freeze('V4', 5.3, 2.0, bubble_lines=['¿DEL FUTURO?', '¿Y QUÉ TAL ES?'], bubble_pos=(540, 420), bubble_tail=(560, 650), zoomv=1.0),
         c4,
         Freeze('V2', 4.6, 1.8, bubble_lines=['¿Y CÓMO LO LOGRÉ?'], bubble_pos=(540, 470), bubble_tail=(540, 720), zoomv=1.0),
         c6, Chapter('', ['¡DECIDE!'], 1.0, size=280)] + montage + [c9, c10, clip('CTA2'), EndCard(2.8, extra=(1.0, '¡CHAO, PESCAOS!'))]
    return s, dict(bpm=120, seed=8)

# ======================= REEL D: «El ataque de los gastos hormiga» =======================
ANT_LABELS = ['SUSCRIPCIONES QUE NO USAS', 'DOMICILIOS A LAS 11 PM', 'LA CUOTA DEL CELULAR PERDIDO']
_ants = {}
def ant(label, phase, scale, flip=False):
    key = (label, phase % 2, scale, flip)
    if key not in _ants: _ants[key] = paperize(ant_sprite(label, phase, scale, flip), 10)
    return _ants[key]

def ants_extra(paths, eat=False, dance=False, hide_after=None, stage_on='front'):
    """paths: list of (label, x0, x1, y, scale, flip)"""
    cs = paperize(card_sprite(), 8)
    def f(fr, t, k, r, stage):
        if stage != stage_on: return
        for j, (lb, x0, x1, y, sc, fl) in enumerate(paths):
            if hide_after and j in hide_after and t >= hide_after[j]: continue
            u = min(1, t / 4.0); x = x0 + (x1 - x0) * u
            yy = y + (int(30 * abs(math.sin(k * 0.9 + j))) if dance else int(6 * math.sin(k + j)))
            spr, sh, M = ant(lb, k + j, sc, fl)
            if dance: spr = spr.rotate(12 * math.sin(k * 0.8 + j), resample=Image.BICUBIC, expand=False)
            paste_paper(fr, spr, x, yy, sh)
            if eat and j == 0:
                cw = max(0.05, 1 - t / 4.0); cc = cs[0].resize((max(4, int(cs[0].width * cw)), cs[0].height))
                mx = x + (spr.width * (0.15 if fl else 0.78)); fr.alpha_composite(cc, (int(mx - cc.width / 2), int(yy + 60)))
    return f

def laser_extra(t0, src, dst, burst_at=None):
    bursts = [burst_sprite(np.random.default_rng(s), 520) for s in range(3)]
    def f(fr, t, k, r, stage):
        if stage != 'front': return
        if t0 <= t < t0 + 0.35:
            g = Image.new('RGBA', fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
            d.line([src, dst], fill=(255, 0, 0, 255), width=26); g = g.filter(ImageFilter.GaussianBlur(10)); fr.alpha_composite(g)
            ImageDraw.Draw(fr).line([src, dst], fill=(255, 230, 230, 255), width=8)
        bt = burst_at if burst_at is not None else t0 + 0.25
        if bt <= t < bt + 0.8:
            u = (t - bt) / 0.8; b = bursts[k % 3]; s = 0.5 + 1.2 * min(1, u * 3)
            bb = b.resize((int(b.width * s), int(b.height * s))); safe_paste(fr, bb, dst[0] - bb.width // 2, dst[1] - bb.height // 2)
            d = ImageDraw.Draw(fr); rr = np.random.default_rng(k)
            for _ in range(40):   # confetti
                cx = dst[0] + rr.normal(0, 260); cy = dst[1] + rr.normal(0, 200) + u * 300
                d.rectangle([cx, cy, cx + 18, cy + 10], fill=tuple(int(v) for v in rr.integers(80, 255, 3)) + (255,))
    return f

def reel_D():
    R = lambda s: tts(s, 'es_MX-ald-medium', 'robot', 0.82)
    rob = Puppet('foto4', robot=True); rob_tie = Puppet('foto4', robot=True, tie=True)
    EYE = lambda pos, p: (pos[0] - (p.size[0] + 52) // 2 + 26 + p.eye[0], pos[1] + p.eye[1])
    # D1: B-movie title over real footage of Tian under the giant ants
    base = Clip('V4', 0.05, 2.6, [], look='film', osd=False, mute=True, snap=False, tint=(0.85, 1.05, 0.8))
    def d1(t, i):
        img = base.frame(t, i); lay = new_layer()
        if t > 0.3: text(lay, (W // 2, 1180), 'EL ATAQUE DE', font(BEBAS, 110), WHITE, 6)
        if t > 0.7: drip_text(lay, (W // 2, 1340), 'LOS GASTOS', font(ANTON, 190 * pop(t, 0.7, 0.1, 0.15)), seed=2)
        if t > 1.1: drip_text(lay, (W // 2, 1560), 'HORMIGA', font(ANTON, 230 * pop(t, 1.1, 0.1, 0.15)), seed=3)
        return comp(img, lay)
    def d1a(A, t0):
        A.add('fx', t0, A.sfx.theremin(2.6, 420), 0.9); A.fxs('impact', t0 + 0.7, 0.8, 1.2); A.fxs('impact', t0 + 1.1, 0.8, 1.2)
    D1 = Custom(2.6, d1, d1a, music=0.0); D1.release = base.release
    paths = [(ANT_LABELS[0], 820, 300, 1020, 0.85, True), (ANT_LABELS[1], -380, 140, 1330, 0.85, False), (ANT_LABELS[2], 900, 560, 760, 0.6, True)]
    D2 = PuppetShot(3.8, 'night', None, extras=[ants_extra(paths, eat=True)], shake_at=[(1.2, 1.5, 12), (2.2, 2.5, 12)], beep=False,
                    cards=[dict(t0=1.2, kind='top1', text='¡SON LOS GASTOS HORMIGA!', y=330), dict(t0=2.2, kind='top2', text='¡MUTARON!', col=(255, 60, 60), size=250, y=520, sfx='impact', sg=0.9)], music=0.0)
    D2.sfx_events = [(0.0, 'theremin', 0.6), (0.4, 'sputter', 0.4)]
    D2.sfx_events = [(0.4, 'sputter', 0.4)]
    ants_bg = [(ANT_LABELS[0], 690, 660, 1180, 0.6, True), (ANT_LABELS[1], 0, -40, 1230, 0.6, False)]
    seq3, e3 = seq_voice([('Vengo del dos mil treinta y uno.', 'VENGO DEL 2031.'), ('Misión: proteger tus finanzas.', 'MISIÓN: PROTEGER TUS FINANZAS.'),
                          ('Durante cinco años.', 'DURANTE. CINCO. AÑOS.')], 'robot', start=0.75)
    pos3 = (560, 700)
    def appear(fr, t, k, r, stage):
        if stage == 'back' and t < 0.9:
            lay = Image.new('RGBA', fr.size, (120, 200, 255, 60)); d = ImageDraw.Draw(lay)
            for j in range(4): lightning(d, np.random.default_rng(k * 5 + j), int(r.integers(300, 800)), 0, 1300, (150, 220, 255), 12)
            d.ellipse([pos3[0] - 300, 700, pos3[0] + 300, 1500], fill=(150, 220, 255, 120)); fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    D3 = PuppetShot(e3 + 0.5, 'night', rob, pos=pos3, voices=[(t0, a, 'robot', 1.0) for t0, a, _ in seq3], extras=[appear, ants_extra(ants_bg, stage_on='back')],
                    hide_puppet=lambda t: t < 0.6, cards=caps_from(seq3), beep=False, music=0.35)
    D3.sfx_events = [(0.0, 'thunder', 0.9), (0.55, 'zap', 0.7), (0.6, 'impact', 0.8)]
    seq4, e4 = seq_voice([('Normalmente: un año.', 'NORMALMENTE: 1 AÑO.'), ('Black Friday: cinco.', 'BLACK FRIDAY: 5.'),
                          ('Lo calculé dos veces.', 'SÍ. LO CALCULÉ DOS VECES.')], 'robot', start=1.4)
    D4 = PuppetShot(e4 + 0.4, 'night', rob, pos=pos3, voices=[(t0, a, 'robot', 1.0) for t0, a, _ in seq4], extras=[ants_extra(ants_bg, stage_on='back')], beep=False,
                    cards=[dict(t0=0.15, t1=1.4, kind='bubble', text=['¿POR QUÉ CINCO?', '¿NO ERA UNO?'], pos=(560, 330), tail=(300, 160))] + caps_from(seq4), music=0.35)
    # weapons
    def weapon(n_txt, n_lbl, ant_label, dur=1.4):
        a = R(n_txt); posw = (420, 720); eye = EYE(posw, rob); dst = (860, 1330)
        sc = PuppetShot(max(dur, len(a) / SR + 0.65), 'night', rob, pos=posw, voices=[(0.1, a, 'robot', 1.0)], beep=False, music=0.45,
                        extras=[ants_extra([(ant_label, 640, 620, 1180, 0.6, True)], hide_after={0: len(a) / SR + 0.35}), laser_extra(len(a) / SR + 0.1, eye, dst)],
                        cards=[dict(t0=0.1, kind='top2', text=n_lbl, col=YEL, glow=PINK, size=210, y=420)])
        sc.sfx_events = [(len(a) / SR + 0.1, 'laser', 0.9), (len(a) / SR + 0.35, 'impact', 0.7)]
        return sc
    therapy_ant = paperize(ant_sprite('EN TERAPIA', 0, 0.7), 10)
    def therapy(fr, t, k, r, stage):
        if stage != 'front': return
        d = ImageDraw.Draw(fr)
        d.rounded_rectangle([150, 1250, 930, 1420], radius=40, fill=(130, 60, 110, 255), outline=CREAM, width=8)    # paper couch
        d.rounded_rectangle([110, 1150, 260, 1420], radius=40, fill=(130, 60, 110, 255), outline=CREAM, width=8)
        spr = therapy_ant[0].rotate(-12 + 2 * math.sin(k), resample=Image.BICUBIC, expand=True)
        fr.alpha_composite(spr, (200, 950))
        for j in range(3):   # tears
            if (k + j) % 3 == 0: d.ellipse([640 + j * 12, 1090 + ((k * 13 + j * 40) % 90), 660 + j * 12, 1120 + ((k * 13 + j * 40) % 90)], fill=(120, 200, 255, 255))
    D_ther = PuppetShot(2.0, 'night', None, extras=[therapy], cards=[dict(t0=0.2, kind='top1', text='UNA HORMIGA EMPEZÓ TERAPIA.', y=380)], music=0.4)
    dance_paths = [(ANT_LABELS[0], 60, 60, 1150, 0.55, False), (ANT_LABELS[1], 560, 560, 1150, 0.55, True), (ANT_LABELS[2], 300, 300, 1400, 0.55, False)]
    D_dance = PuppetShot(2.4, 'city', None, extras=[ants_extra(dance_paths, dance=True), laser_extra(-1, (0, 0), (540, 900), burst_at=0.0)],
                         cards=[dict(t0=0.3, kind='top1', text='YA NO SON EL ENEMIGO.', y=330), dict(t0=1.1, kind='top2', text='SON LA COMUNIDAD.', col=YEL, glow=PINK, size=150, y=520)], music=0.7)
    # teleshop
    seq6, e6 = seq_voice([('¡Pero espere! ¡Hay más!', '¡PERO ESPERE, HAY MÁS!'), ('No.', '...NO.'), ('Ya son cinco años. Es bastante.', 'YA SON 5 AÑOS. ES BASTANTE.')],
                         'robot', start=0.3, gap=0.35)
    def llame(fr, t, k, r, stage):
        if stage != 'front': return
        lay = Image.new('RGBA', fr.size, (0, 0, 0, 0)); on = (k % 4) < 3
        if on: text(lay, (W // 2, 1560), 'LLAME YA', font(ANTON, 150), YEL, 10)
        if t > e6 - 0.4:
            ImageDraw.Draw(lay).line([250, 1585, 830, 1530], fill=(230, 20, 30, 255), width=24)
            text(lay, (W // 2, 1720), 'DALE CLIC YA', font(ANTON, 140), WHITE, 10)
        fr.alpha_composite(lay)
    D6 = PuppetShot(e6 + 0.8, 'teleshop', rob_tie, pos=(540, 560), voices=[(t0, a, 'robot', 1.0) for t0, a, _ in seq6], extras=[llame], grid=False, beep=False,
                    cards=caps_from(seq6, y=300), music=0.5)
    D6.sfx_events = [(0.0, 'cash', 0.8), (e6 - 0.4, 'stamp', 0.8)]
    seq8, e8 = seq_voice([('Volveré. Con la plata organizada.', 'VOLVERÉ. CON LA PLATA ORGANIZADA.'), ('Chao... pescao.', 'CHAO... PESCAO.')],
                         'robot', start=0.3, gap=0.4)
    fish_t = seq8[1][0] - 0.5
    fishes = (paperize(fish_sprite(False), 10), paperize(fish_sprite(True), 10))
    def fish(fr, t, k, r, stage):
        if stage != 'front' or t < fish_t: return
        wink = t > e8 - 0.35
        spr, sh, M = fishes[1 if wink else 0]
        paste_paper(fr, spr, 520 + int(r.integers(-4, 4)), 1180 + int(r.integers(-4, 4)), sh)
    D8 = PuppetShot(e8 + 0.6, 'night', rob, pos=pos3, voices=[(t0, a, 'robot', 1.0) for t0, a, _ in seq8], extras=[fish], beep=False,
                    cards=caps_from(seq8), music=0.4, zooms=[(e8 - 0.35, 1.15, 0.62, 0.66)])
    s = [D1, D2, Static(0.2), D3, D4,
         weapon('Arma uno.', 'ARMA 1', ANT_LABELS[0]), clip('CALC', label='ARMA 1', sublabel='CALCULADORAS CON I.A.'),
         weapon('Arma dos.', 'ARMA 2', ANT_LABELS[2]), clip('PROF2', label='ARMA 2', sublabel='FINANZAS EMOCIONALES'), D_ther,
         weapon('Arma tres.', 'ARMA 3', ANT_LABELS[1]), clip('COMUN', label='ARMA 3', sublabel='LA COMUNIDAD'), D_dance,
         D6, clip('CTA2'), D8, EndCard(2.4)]
    return s, dict(bpm=104, notes=(46.25, 46.25, 92.5, 46.25, 55, 46.25, 41.2, 69.3), chord=(185, 220, 277.2), seed=13)

REELS = {'A': ('reel_A_directo', reel_A), 'B': ('reel_B_trailer', reel_B), 'C': ('reel_C_regreso_2031', reel_C), 'D': ('reel_D_gastos_hormiga', reel_D)}

if __name__ == '__main__':
    key = sys.argv[1]; name, fn = REELS[key]
    scenes, mk = fn()
    stills = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[2] == '--stills' else None
    if len(sys.argv) > 2 and sys.argv[2] == '--plan':
        t = 0
        for s in scenes: print(f'{t:6.2f} {s.dur:5.2f} {type(s).__name__}'); t += s.dur
        print('TOTAL', round(t, 2)); sys.exit()
    render_reel(name, scenes, OUT, stills=stills, bpm=mk.get('bpm', 112), notes=mk.get('notes'), chord=mk.get('chord'), music_seed=mk.get('seed', 5))
