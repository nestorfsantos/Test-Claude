"""Fase 2: 10 pósters 1080x1350 en la línea gráfica Tarantino x VHS 80s x stop-motion de papel.
Uso: python3 -I posters.py [n ...]
"""
import sys, math
sys.path.insert(0, '/home/user/prod/scripts')
from lib80s import *
from reels import ant, ANT_LABELS
from parte2 import grain_any, scanlines_any, puppet_still, strike, bg_set_crop, SW_, SH_

OUT = '/home/user/Test-Claude/renders/posters/'
DATE = 'HASTA EL VIERNES 27 DE NOVIEMBRE'
BEN = ['METODOLOGÍA ACTUALIZADA', 'CALCULADORAS CON I.A.', 'INVERSIONES FILTRADAS', 'PROFES Y FINANZAS EMOCIONALES', 'COMUNIDAD Y PARCHES']

def canvas(col=(10, 8, 6)): return Image.new('RGBA', (SW_, SH_), col + (255,))

def grab(vid, t, g=True):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', VID[vid], '-frames:v', '1', '-vf', 'scale=1080:1920:flags=lanczos',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3)
    return Image.fromarray(grade(a) if g else a)

def footer(im, bg=YEL, fg=BLACK, h=100, txt=DATE):
    d = ImageDraw.Draw(im); d.rectangle([0, SH_ - h, SW_, SH_], fill=bg)
    d.text((SW_ // 2, SH_ - h // 2), txt, font=fit_font(ANTON, txt, 58, 1000), fill=fg, anchor='mm')

def brand(im, y=60, col=(240, 236, 225)):
    ImageDraw.Draw(im).text((SW_ // 2, y), 'SHERPAS FINANCIEROS', font=font(BEBAS, 52), fill=col, anchor='mm')

def glow(im, xy, s, fnt, col=YEL, g=PINK, r=18, stroke=0, anchor='mm'):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); glow_text(lay, xy, s, fnt, col, g, r, stroke=stroke, anchor=anchor); im.alpha_composite(lay)

def desat(img, k=0.4):
    a = np.asarray(img.convert('RGB')).astype(np.float32); L = a.mean(2, keepdims=True)
    return Image.fromarray(np.clip(L + (a - L) * k, 0, 255).astype(np.uint8))

# 1 — Capítulo cinco (foto real a sangre + franja de capítulo)
def p1():
    im = canvas(); ph = grab('V1', 4.9).crop((0, 280, 1080, 1180)).convert('RGBA'); im.alpha_composite(ph, (0, 0))
    d = ImageDraw.Draw(im); d.rectangle([0, 860, SW_, SH_], fill=(10, 8, 6, 255)); d.rectangle([0, 860, SW_, 872], fill=YEL)
    d.text((70, 960), 'CAPÍTULO CINCO', font=font(BEBAS, 72), fill=(240, 236, 225), anchor='ls'); d.line([70, 978, 420, 978], fill=(240, 236, 225), width=4)
    d.text((64, 1130), 'LA OFERTA', font=font(ANTON, 160), fill=YEL, anchor='ls')
    bb = d.textbbox((70, 1220), '1 AÑO', font=font(ANTON, 80), anchor='ls'); d.text((70, 1220), '1 AÑO', font=font(ANTON, 80), fill=WHITE, anchor='ls'); strike(d, bb, w=14)
    d.text((300, 1220), '→  5 AÑOS', font=font(ANTON, 80), fill=YEL, anchor='ls')
    brand(im, 50, WHITE); footer(im, h=90)
    return grain_any(im, 101)

# 2 — Presentación de personaje (freeze frame + nombre + flecha)
def p2():
    im = canvas(); ph = desat(grab('V1', 5.6), 0.55); ph = ph.resize((1300, 2311)).crop((180, 380, 180 + 1080, 380 + 1350)).convert('RGBA')
    im.alpha_composite(ph); im = scanlines_any(im, 0.9).convert('RGBA'); d = ImageDraw.Draw(im)
    d.text((70, 120), 'PLAY', font=font(VT, 90), fill=WHITE, anchor='ls'); d.polygon([(235, 55), (235, 105), (275, 80)], fill=WHITE)
    d.text((SW_ - 70, 120), 'NOV.27 1987', font=font(VT, 70), fill=WHITE, anchor='rs')
    d.rectangle([0, 820, SW_, 1250], fill=(0, 0, 0, 170))
    d.text((60, 1010), 'TIAN', font=font(ANTON, 230), fill=YEL, anchor='ls')
    d.line([(470, 830), (520, 700), (560, 640)], fill=YEL, width=14, joint='curve'); d.polygon([(525, 660), (595, 665), (570, 590)], fill=YEL)
    d.text((66, 1120), 'RODRÍGUEZ', font=font(ANTON, 110), fill=WHITE, anchor='ls')
    d.text((70, 1180), 'SHERPA FINANCIERO. PELIGROSO CON UNA CALCULADORA.', font=fit_font(BEBAS, 'SHERPA FINANCIERO. PELIGROSO CON UNA CALCULADORA.', 46, 940), fill=WHITE, anchor='ls')
    # stamp
    st = Image.new('RGBA', (420, 420), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.ellipse([10, 10, 410, 410], outline=PINK, width=14); sd.ellipse([40, 40, 380, 380], outline=PINK, width=5)
    sd.text((210, 160), 'BLACK FRIDAY', font=font(BEBAS, 54), fill=PINK, anchor='mm'); sd.text((210, 245), '5 AÑOS', font=font(ANTON, 100), fill=PINK, anchor='mm')
    sd.text((210, 320), 'NORMALMENTE 1', font=font(BEBAS, 40), fill=PINK, anchor='mm')
    im.alpha_composite(st.rotate(14, expand=True, resample=Image.BICUBIC), (660, 230))
    footer(im, h=95)
    return grain_any(im, 102, 10)

# 3 — Cassette VHS
def p3():
    im = bg_set_crop('end', SH_, 330); draw_grid(im, 0.4, hor=1200 - 330); d = ImageDraw.Draw(im)
    cx, cy, cw, chh = SW_ // 2, 640, 900, 560
    cas = Image.new('RGBA', (cw, chh), (0, 0, 0, 0)); c = ImageDraw.Draw(cas)
    c.rounded_rectangle([0, 0, cw - 1, chh - 1], radius=30, fill=(22, 22, 26, 255), outline=(70, 70, 80, 255), width=6)
    c.rounded_rectangle([60, 40, cw - 60, 300], radius=14, fill=CREAM + (255,))
    for k, col in enumerate([(255, 60, 60), (255, 150, 40), (255, 220, 40), (60, 200, 120), (60, 140, 255)]): c.rectangle([60, 250 + k * 10, cw - 60, 258 + k * 10], fill=col + (255,))
    c.text((cw // 2, 110), 'SHERPAS FINANCIEROS', font=font(BEBAS, 60), fill=(30, 30, 40), anchor='mm')
    c.text((cw // 2, 195), '5 AÑOS · BLACK FRIDAY', font=font(ANTON, 76), fill=(200, 0, 60), anchor='mm')
    c.rounded_rectangle([170, 340, cw - 170, 480], radius=60, fill=(10, 10, 12, 255))
    for x in (290, cw - 290):
        c.ellipse([x - 62, 348, x + 62, 472], fill=(235, 235, 240, 255)); c.ellipse([x - 26, 384, x + 26, 436], fill=(20, 20, 24, 255))
        for a in range(0, 360, 60): c.line([x, 410, x + 40 * math.cos(math.radians(a)), 410 + 40 * math.sin(math.radians(a))], fill=(20, 20, 24, 255), width=6)
    c.rectangle([cw // 2 - 90, 380, cw // 2 + 90, 440], fill=(60, 30, 20, 255))
    cas = cas.rotate(-6, expand=True, resample=Image.BICUBIC); spr, sh, M = paperize(cas, 10)
    paste_paper(im, spr, cx - spr.width // 2, cy - spr.height // 2, sh)
    glow(im, (SW_ // 2, 160), 'REBOBINA', font(MONO, 96), (255, 225, 245))
    d = ImageDraw.Draw(im)
    d.text((SW_ // 2, 1000), 'ANTES GRABABAS 1 AÑO.', font=font(BEBAS, 70), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=(30, 0, 50))
    glow(im, (SW_ // 2, 1110), 'HOY SON 5.', font(ANTON, 130), YEL, PINK, 16, stroke=6)
    footer(im, (10, 8, 20), YEL, 100, 'REC  ' + DATE); d = ImageDraw.Draw(im); d.ellipse([38, SH_ - 70, 78, SH_ - 30], fill=(255, 40, 40))
    return grain_any(scanlines_any(im, 0.93), 103, 8)

# 4 — Teletienda
def p4():
    im = bg_set_crop('teleshop', SH_, 250); d = ImageDraw.Draw(im)
    rob = Puppet('foto4', robot=True, tie=True, scale=0.62); spr, sh = puppet_still(rob, 2, 20)
    paste_paper(im, spr, SW_ // 2 - spr.width // 2 - 80, 330, sh)
    # starburst
    b = burst_sprite(np.random.default_rng(7), 520, ((255, 230, 0), (255, 140, 0), (255, 230, 0))); im.alpha_composite(b, (SW_ - 520, 330))
    d = ImageDraw.Draw(im)
    d.text((SW_ - 260, 545), 'ANTES 1', font=font(ANTON, 60), fill=BLACK, anchor='mm'); strike(d, d.textbbox((SW_ - 260, 545), 'ANTES 1', font=font(ANTON, 60), anchor='mm'), w=10)
    d.text((SW_ - 260, 630), 'AHORA 5', font=font(ANTON, 76), fill=(200, 0, 40), anchor='mm')
    text(im, (SW_ // 2, 120), '¡PERO ESPERE, HAY MÁS!', fit_font(ANTON, '¡PERO ESPERE, HAY MÁS!', 120, 1000), YEL, 8)
    text(im, (SW_ // 2, 225), '...NO, NO HAY MÁS. YA SON 5 AÑOS.', fit_font(BEBAS, '...NO, NO HAY MÁS. YA SON 5 AÑOS.', 66, 1000), WHITE, 5)
    d = ImageDraw.Draw(im); d.rectangle([0, 1040, SW_, 1250], fill=(20, 0, 40, 230))
    bb = d.textbbox((SW_ // 2, 1100), 'LLAME YA', font=font(ANTON, 90), anchor='mm'); d.text((SW_ // 2, 1100), 'LLAME YA', font=font(ANTON, 90), fill=WHITE, anchor='mm'); strike(d, bb, w=16)
    glow(im, (SW_ // 2, 1200), 'DALE CLIC YA', font(ANTON, 110), YEL, PINK, 16, stroke=6)
    footer(im, YEL, BLACK, 100)
    return grain_any(im, 104, 10)

# 5 — Regreso al 2031
def p5():
    im = bg_set_crop('garage', SH_, 300); d = ImageDraw.Draw(im)
    lay = Image.new('RGBA', im.size, (150, 200, 255, 40)); ld = ImageDraw.Draw(lay)
    for j in range(3): lightning(ld, np.random.default_rng(j + 3), 150 + j * 380, 0, 900, (150, 220, 255), 12)
    im.alpha_composite(lay)
    p = Puppet('foto4', gray=True, fanny=True, scale=0.6); spr, sh = puppet_still(p, -3, 14); paste_paper(im, spr, 380, 330, sh)
    car = car_sprite(); car = car.resize((int(car.width * 0.75), int(car.height * 0.75))); cs, csh, M = paperize(car, 10); paste_paper(im, cs, -60, 900, csh)
    text(im, (SW_ // 2, 95), 'CAPÍTULO UNO', font(BEBAS, 62), (240, 236, 225))
    glow(im, (SW_ // 2, 200), 'REGRESO AL 2031', font(ANTON, 130), YEL, PINK, 16, stroke=8)
    bubble(im, ['TENGO PAZ MENTAL.', '¿Y TÚ?'], (260, 420), (470, 560), 64, 420)
    d = ImageDraw.Draw(im); d.rectangle([0, 1150, SW_, 1250], fill=(10, 8, 6, 220))
    d.text((SW_ // 2, 1200), 'ESTE BLACK FRIDAY: 5 AÑOS EN VEZ DE 1', font=fit_font(ANTON, 'ESTE BLACK FRIDAY: 5 AÑOS EN VEZ DE 1', 70, 1000), fill=WHITE, anchor='mm')
    footer(im, YEL, BLACK, 100, 'ENTRA ANTES DEL VIERNES 27 O EL FUTURO SE BORRA')
    return grain_any(im, 105, 11)

# 6 — Gastos hormiga (hormiga gigante comiéndose la tarjeta)
def p6():
    im = bg_set_crop('night', SH_, 420); d = ImageDraw.Draw(im)
    a, ash, M = ant('SUSCRIPCIONES QUE NO USAS', 0, 1.35, True); paste_paper(im, a, SW_ // 2 - a.width // 2, 330, ash)
    cs = paperize(card_sprite().rotate(18, expand=True), 8); im.alpha_composite(cs[0], (60, 600))
    text(im, (SW_ // 2, 90), 'NO DESCANSAN.', font(BEBAS, 80), WHITE, 5)
    drip_text(im, (SW_ // 2, 215), 'LOS GASTOS HORMIGA', fit_font(ANTON, 'LOS GASTOS HORMIGA', 130, 1020), seed=6)
    d = ImageDraw.Draw(im); d.rectangle([0, 1070, SW_, 1250], fill=(6, 2, 14, 230))
    d.text((SW_ // 2, 1120), 'TU DEFENSA TAMPOCO:', font=font(BEBAS, 70), fill=WHITE, anchor='mm')
    glow(im, (SW_ // 2, 1200), '5 AÑOS DE SHERPAS', font(ANTON, 100), YEL, PINK, 14, stroke=6)
    footer(im, (200, 10, 25), WHITE, 100)
    return grain_any(im, 106, 12)

# 7 — Pantalla dividida 2026 | 2031
def p7():
    im = canvas(); left = desat(grab('V5', 4.0), 0.3).crop((270, 280, 270 + 540, 280 + 1350)).convert('RGBA'); im.alpha_composite(left, (0, 0))
    right = bg_set_crop('city', SH_, 300).crop((270, 0, 810, SH_)); im.alpha_composite(right, (540, 0))
    p = Puppet('foto4', gray=True, scale=0.56); spr, sh = puppet_still(p, 2, 10)
    tmp = Image.new('RGBA', (540, SH_), (0, 0, 0, 0)); paste_paper(tmp, spr, 270 - spr.width // 2, 330, sh); im.alpha_composite(tmp, (540, 0))
    im = scanlines_any(im, 0.92).convert('RGBA'); d = ImageDraw.Draw(im)
    d.rectangle([534, 0, 546, SH_], fill=YEL)
    text(im, (270, 140), '2026', font(ANTON, 150), WHITE, 8); glow(im, (810, 140), '2031', font(ANTON, 150), YEL, PINK, 16, stroke=8)
    d = ImageDraw.Draw(im); d.rectangle([0, 1000, SW_, 1250], fill=(0, 0, 0, 190))
    d.text((SW_ // 2, 1060), 'LA DIFERENCIA ENTRE LOS DOS:', font=font(BEBAS, 66), fill=WHITE, anchor='mm')
    glow(im, (SW_ // 2, 1170), '5 AÑOS DE SHERPAS', font(ANTON, 120), YEL, PINK, 16, stroke=6)
    footer(im, YEL, BLACK, 100)
    return grain_any(im, 107, 10)

# 8 — La lista (libreta de papel)
def p8():
    im = canvas((14, 10, 8)); d = ImageDraw.Draw(im)
    pg = Image.new('RGBA', (760, 980), CREAM + (255,)); pd = ImageDraw.Draw(pg)
    for y in range(170, 980, 70): pd.line([40, y, 720, y], fill=(150, 180, 220, 255), width=3)
    pd.line([110, 0, 110, 980], fill=(230, 120, 120, 255), width=4)
    for y in range(60, 980, 120): pd.ellipse([20, y, 56, y + 36], fill=(14, 10, 8, 255))
    pd.text((400, 100), 'LISTA', font=font(ANTON, 110), fill=(20, 20, 30), anchor='mm')
    items = ['5 AÑOS DE ' + b for b in BEN]
    for k, it in enumerate(items):
        y = 230 + k * 140
        pd.rectangle([135, y - 30, 185, y + 20], outline=(20, 20, 30, 255), width=5)
        pd.line([(140, y - 5), (158, y + 15), (195, y - 45)], fill=(200, 0, 40, 255), width=9)
        lines = [it[:len('5 AÑOS DE')], it[len('5 AÑOS DE '):]]
        pd.text((210, y - 20), lines[0], font=font(BEBAS, 46), fill=(200, 0, 40), anchor='lm')
        pd.text((210, y + 28), lines[1], font=fit_font(BEBAS, lines[1], 52, 520), fill=(20, 20, 30), anchor='lm')
    pg = pg.rotate(-4, expand=True, resample=Image.BICUBIC); spr, sh, M = paperize(pg, 6); paste_paper(im, spr, 40, 150, sh)
    p = Puppet('foto1b', scale=0.42); ps, psh = puppet_still(p, 3); paste_paper(im, ps, SW_ - ps.width + 60, SH_ - ps.height - 60, psh)
    d = ImageDraw.Draw(im); d.text((SW_ // 2, 80), 'CAPÍTULO CINCO: LA LISTA', font=font(BEBAS, 70), fill=YEL, anchor='mm')
    footer(im, YEL, BLACK, 100, 'TODO INCLUIDO · HASTA EL 27 DE NOVIEMBRE')
    return grain_any(im, 108, 11)

# 9 — Sherpatrón 5000
def p9():
    im = bg_set_crop('night', SH_, 380); d = ImageDraw.Draw(im)
    g = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([140, 250, 940, 1150], fill=(255, 30, 60, 110)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(70)))
    rob = Puppet('foto4', robot=True, scale=0.7); spr, sh = puppet_still(rob, 0, 0); paste_paper(im, spr, SW_ // 2 - spr.width // 2, 260, sh)
    glow(im, (SW_ // 2, 110), 'SHERPATRÓN 5000', font(MONO, 80), (255, 225, 245), (255, 30, 60), 14)
    d = ImageDraw.Draw(im); d.rectangle([0, 980, SW_, 1250], fill=(6, 2, 14, 225))
    d.text((70, 1035), '> MISIÓN:', font=font(VT, 70), fill=(120, 255, 160), anchor='lm')
    d.text((70, 1100), '> PROTEGER TUS FINANZAS', font=font(VT, 70), fill=(120, 255, 160), anchor='lm')
    d.text((70, 1165), '> DURACIÓN: 5 AÑOS', font=font(VT, 70), fill=YEL, anchor='lm')
    d.text((70, 1225), '> (NORMALMENTE: 1) ', font=font(VT, 54), fill=(200, 200, 200), anchor='lm')
    d.rectangle([600, 1150, 624, 1190], fill=(120, 255, 160))
    footer(im, (255, 30, 60), WHITE, 100)
    return grain_any(scanlines_any(im, 0.93), 109, 9)

# 10 — Tipográfico synthwave 1 → 5
def p10():
    im = bg_set_crop('end', SH_, 250); draw_grid(im, 0.7, hor=1200 - 250)
    one = chrome_text('1', font(ANTON, 420)); one = desat(one, 0.0).convert('RGBA'); one.putalpha(chrome_text('1', font(ANTON, 420)).split()[3].point(lambda v: int(v * 0.55)))
    im.alpha_composite(one, (110, 190)); d = ImageDraw.Draw(im)
    d.line([90, 640, 420, 260], fill=(230, 20, 30), width=26)
    d.text((540, 420), '→', font=font(ANTON, 200), fill=WHITE, anchor='mm')
    five = chrome_text('5', font(ANTON, 520)); im.alpha_composite(five, (620, 130))
    glow(im, (SW_ // 2, 790), 'AÑOS', font(MONO, 150), (255, 225, 245), PINK, 18)
    d = ImageDraw.Draw(im); d.rectangle([0, 990, SW_, 1250], fill=(10, 4, 30, 210))
    d.text((SW_ // 2, 1050), 'DE MEMBRESÍA EN SHERPAS FINANCIEROS', font=fit_font(BEBAS, 'DE MEMBRESÍA EN SHERPAS FINANCIEROS', 70, 1000), fill=WHITE, anchor='mm')
    for k, b in enumerate(BEN[:3]): pass
    d.text((SW_ // 2, 1130), ' · '.join(['METODOLOGÍA', 'CALCULADORAS I.A.', 'INVERSIONES']), font=font(BEBAS, 50), fill=(120, 230, 255), anchor='mm')
    d.text((SW_ // 2, 1195), ' · '.join(['PROFES', 'FINANZAS EMOCIONALES', 'COMUNIDAD']), font=font(BEBAS, 50), fill=(120, 230, 255), anchor='mm')
    text(im, (SW_ // 2, 90), 'BLACK FRIDAY', font(BEBAS, 90), YEL, 5)
    footer(im, YEL, BLACK, 100)
    return grain_any(scanlines_any(im, 0.94), 110, 8)

ALL = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10]
NAMES = ['capitulo_cinco', 'presentacion_personaje', 'cassette_rebobina', 'teletienda', 'regreso_2031', 'gastos_hormiga', 'pantalla_dividida', 'la_lista', 'sherpatron_5000', 'tipografico_1a5']

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sel = [int(x) for x in sys.argv[1:]] or range(1, 11)
    for n in sel:
        ALL[n - 1]().convert('RGB').save(f'{OUT}poster_{n:02d}_{NAMES[n - 1]}.jpg', quality=93); print('OK', n, flush=True)
