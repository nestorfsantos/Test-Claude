"""Instagram feed posts (1080x1350) built from the comic art."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = sys.argv[1]
OUT = sys.argv[2]
W, H = 1080, 1350
NAVY = (11, 31, 75); NAVY2 = (22, 64, 140); YEL = (255, 212, 0); WHITE = (255, 255, 255)
F_BLACK_IT = '/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf'
F_BOLD = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
F_SEMI = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'

A = Image.open(f'{S}/pages/A.png').convert('RGB')     # No estaba viejo
B = Image.open(f'{S}/pages/B.png').convert('RGB')     # Yo puedo hacerlo
C = Image.open(f'{S}/p2/C.png').convert('RGB')        # Eso trae piso nuevo
Cc = Image.open(f'{S}/p2/C_clean.png').convert('RGB')
D = Image.open(f'{S}/p2/D.png').convert('RGB')        # La confianza...
Dc = Image.open(f'{S}/p2/D_clean.png').convert('RGB')
FOOT = C.crop((0, 2489, 2047, 2932))
LOGO = FOOT.crop((1600, 0, 2047, 443))
PHONE = FOOT.crop((1116, 300, 1600, 424))
QR = FOOT.crop((14, 12, 268, 240))
WEB = FOOT.crop((450, 330, 830, 396))

def font(path, size): return ImageFont.truetype(path, size)

def background(seed=0):
    y = np.linspace(0, 1, H)[:, None]
    base = np.array(NAVY2)*(1-y) + np.array(NAVY)*y
    img = np.broadcast_to(base[:, None, :] if base.ndim == 2 else base, (H, W, 3)).astype(np.float32).copy()
    im = Image.fromarray(img.astype(np.uint8))
    # halftone dots, comic style
    dots = Image.new('L', (W, H), 0); d = ImageDraw.Draw(dots)
    step = 26
    for j in range(0, H+step, step):
        for i in range(0, W+step, step):
            off = step/2 if (j//step) % 2 else 0
            r = 2 + 5*(1 - j/H)
            d.ellipse((i+off-r, j-r, i+off+r, j+r), fill=40)
    im.paste((255, 255, 255), (0, 0), dots)
    # sunburst rays from top-right
    rays = Image.new('L', (W, H), 0); d = ImageDraw.Draw(rays)
    cx, cy = W*0.85, -100
    for k in range(0, 360, 12):
        a1, a2 = math.radians(k), math.radians(k+5)
        d.polygon([(cx, cy), (cx+3000*math.cos(a1), cy+3000*math.sin(a1)), (cx+3000*math.cos(a2), cy+3000*math.sin(a2))], fill=18)
    im.paste((255, 255, 255), (0, 0), rays)
    return im

def fit_font(path, lines, maxw, start, minsize=30):
    s = start
    while s > minsize:
        f = font(path, s)
        if all(f.getlength(''.join(t for t, _ in ln)) <= maxw for ln in lines): return f
        s -= 2
    return font(path, minsize)

def draw_lines(img, lines, y, path=F_BLACK_IT, size=96, maxw=960, gap=1.08, stroke=0, align='center', x0=None, shadow=True):
    """lines: list of [(text, color), ...]"""
    d = ImageDraw.Draw(img)
    f = fit_font(path, lines, maxw, size)
    asc, desc = f.getmetrics()
    lh = int((asc+desc)*gap)
    for ln in lines:
        tw = sum(f.getlength(t) for t, _ in ln)
        x = (W-tw)/2 if align == 'center' else x0
        for t, col in ln:
            if shadow:
                d.text((x+5, y+6), t, font=f, fill=(0, 0, 0))
            d.text((x, y), t, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += f.getlength(t)
        y += lh
    return y

def framed_panel(img, panel, box_w, max_h, y, angle=-1.5, center_x=W//2):
    s = min(box_w/panel.width, max_h/panel.height)
    p = panel.resize((round(panel.width*s), round(panel.height*s)), Image.LANCZOS)
    b = 12
    fr = Image.new('RGB', (p.width+2*b+8, p.height+2*b+8), (0, 0, 0))
    fr.paste((255, 255, 255), (4, 4, fr.width-4, fr.height-4)); fr.paste(p, (b+4, b+4))
    fr = fr.convert('RGBA').rotate(angle, expand=True, resample=Image.BICUBIC)
    sh = Image.new('L', fr.size, 0); sh.paste(fr.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(14))
    x = center_x - fr.width//2
    img.paste((0, 0, 0), (x+10, y+16), sh.point(lambda v: v*0.6))
    img.paste(fr, (x, y), fr)
    return y + fr.height

def sticker(img, im, x, y, h=None, w=None, pad=10, radius=22, bg=WHITE):
    if h: im = im.resize((round(im.width*h/im.height), h), Image.LANCZOS)
    if w: im = im.resize((w, round(im.height*w/im.width)), Image.LANCZOS)
    card = Image.new('RGBA', (im.width+2*pad, im.height+2*pad), (0, 0, 0, 0))
    m = Image.new('L', card.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, card.width-1, card.height-1), radius, fill=255)
    card.paste(bg, (0, 0), m); card.paste(im, (pad, pad))
    sh = m.filter(ImageFilter.GaussianBlur(10))
    img.paste((0, 0, 0), (x+6, y+10), sh.point(lambda v: v*0.5))
    img.paste(card, (x, y), card)
    return card.size

def footer(img):
    # brand strip at the bottom
    d = ImageDraw.Draw(img)
    d.rectangle((0, H-170, W, H), fill=(255, 255, 255))
    d.rectangle((0, H-176, W, H-170), fill=YEL)
    lg = LOGO.resize((round(LOGO.width*160/LOGO.height), 160), Image.LANCZOS)
    img.paste(lg, (W-lg.width-30, H-165))
    ph = PHONE.resize((round(PHONE.width*86/PHONE.height), 86), Image.LANCZOS)
    img.paste(ph, (40, H-150))
    f = font(F_SEMI, 30)
    d.text((48, H-56), 'Cotiza enviando una foto por WhatsApp', font=f, fill=NAVY)

def tag(img, text, y, fill=YEL, color=NAVY, size=34):
    d = ImageDraw.Draw(img); f = font(F_BLACK_IT, size)
    tw = f.getlength(text); x = (W-tw)/2
    d.rounded_rectangle((x-26, y-8, x+tw+26, y+size+18), 30, fill=fill)
    d.text((x, y), text, font=f, fill=color)
    return y + size + 30

def body(img, text_lines, y, size=40, color=WHITE):
    d = ImageDraw.Draw(img); f = font(F_SEMI, size)
    for ln in text_lines:
        tw = f.getlength(ln); d.text(((W-tw)/2, y), ln, font=f, fill=color); y += int(size*1.3)
    return y

posts = []
def post(fn): posts.append(fn); return fn

@post
def p01():
    im = background(); y = 70
    y = tag(im, '¡HOLA! MUCHO GUSTO', y)
    y = draw_lines(im, [[('Somos ', WHITE), ('La Mona', YEL)], [('Klinsa', YEL)]], y+10, size=120)
    y = body(im, ['Lavado a presión · Soft washing', 'Limpieza de fachadas, pisos y exteriores'], y+5, 38)
    framed_panel(im, Dc.crop((8, 1344, 830, 1804)), 960, 470, y+25, angle=-2)
    footer(im); return im

@post
def p02():
    im = background(); y = 70
    y = draw_lines(im, [[('No estaba ', WHITE), ('viejo.', YEL)]], y, size=110)
    y = draw_lines(im, [[('Estaba debajo de la ', WHITE), ('mugre.', YEL)]], y, size=80)
    y = framed_panel(im, A.crop((1149, 1507, 2043, 1978)), 960, 640, y+30, angle=1.5)
    body(im, ['Antes de cambiar el piso, déjanos lavarlo.'], y+20, 38)
    footer(im); return im

@post
def p03():
    im = background(); y = 70
    y = tag(im, 'ANTES DE DEMOLER...', y)
    y = draw_lines(im, [[('¿De verdad hay que ', WHITE)], [('cambiarlo ', WHITE), ('todo?', YEL)]], y+10, size=100)
    y = framed_panel(im, A.crop((0, 527, 1027, 1011)), 960, 600, y+25, angle=-1.5)
    body(im, ['Muchas veces el piso solo necesita', 'una limpieza profesional.'], y+15, 38)
    footer(im); return im

@post
def p04():
    im = background(); y = 70
    y = draw_lines(im, [[('Lo barato... ', WHITE)], [('sale ', WHITE), ('caro.', YEL)]], y, size=130)
    y = framed_panel(im, C.crop((1190, 1110, 2040, 1495)), 960, 560, y+25, angle=1.5)
    body(im, ['Presión mal usada = pintura levantada,', 'juntas dañadas y plantas destruidas.'], y+20, 38)
    footer(im); return im

@post
def p05():
    im = background(); y = 70
    y = tag(im, 'NO ES SOLO ECHAR AGUA', y)
    y = draw_lines(im, [[('Presión. Caudal.', WHITE)], [('Boquilla. ', WHITE), ('Distancia.', YEL)]], y+10, size=100)
    y = framed_panel(im, B.crop((1100, 0, 2067, 827)), 900, 560, y+25, angle=-1.5)
    body(im, ['Cada superficie necesita su técnica.'], y+15, 38)
    footer(im); return im

@post
def p06():
    im = background(); y = 70
    y = draw_lines(im, [[('¿Qué pagas cuando', WHITE)], [('nos ', WHITE), ('contratas?', YEL)]], y, size=100)
    y = framed_panel(im, C.crop((1020, 1515, 2040, 1795)), 980, 420, y+30, angle=0)
    d = ImageDraw.Draw(im); f = font(F_BOLD, 44); y += 45
    for t in ['Saber dónde usar presión', 'Saber dónde NO usarla', 'Proteger lo que importa', 'Dejarlo limpio sin crear otro problema']:
        d.ellipse((150, y+8, 186, y+44), fill=YEL)
        d.text((157, y+5), '✓', font=font('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30), fill=NAVY)
        d.text((210, y), t, font=f, fill=WHITE); y += 74
    footer(im); return im

@post
def p07():
    im = background(); y = 70
    y = tag(im, 'PARA NEGOCIOS', y)
    y = draw_lines(im, [[('Tu fachada habla', WHITE)], [('antes que ', WHITE), ('tú.', YEL)]], y+10, size=104)
    y = framed_panel(im, Dc.crop((8, 1822, 980, 2200)), 700, 255, y+10, angle=-2, center_x=W//2-40)
    y = framed_panel(im, Dc.crop((1000, 1822, 1800, 2200)), 600, 255, y-35, angle=2, center_x=W//2+90)
    body(im, ['Nadie ha probado tu comida ni hablado con un asesor.', 'Pero la primera impresión ya ocurrió.'], y+5, 32)
    footer(im); return im

@post
def p08():
    im = background(); y = 70
    y = draw_lines(im, [[('Cuando el ', WHITE), ('"yo puedo', YEL)], [('hacerlo"', YEL), (' no salió...', WHITE)]], y, size=96)
    y = framed_panel(im, B.crop((0, 1436, 873, 1938)), 900, 640, y+30, angle=-1.5)
    draw_lines(im, [[('...tocó llamar a la ', WHITE), ('Mona.', YEL)]], y+15, size=64)
    footer(im); return im

@post
def p09():
    im = background(); y = 70
    y = tag(im, 'COTIZAR ES FÁCIL', y)
    y = draw_lines(im, [[('3 pasos para tu', WHITE)], [('cotización', YEL)]], y+10, size=110)
    d = ImageDraw.Draw(im); y += 30
    steps = [('1', 'Toma una foto de la zona', 'piso, fachada, muro, techo...'),
             ('2', 'Envíala por WhatsApp', 'o escanea el código QR'),
             ('3', 'Recibe tu cotización', 'y agenda tu cita')]
    for n, t, s in steps:
        d.ellipse((90, y, 190, y+100), fill=YEL)
        f = font(F_BLACK_IT, 64); d.text((140-f.getlength(n)/2-4, y+10), n, font=f, fill=NAVY)
        d.text((220, y+4), t, font=font(F_BOLD, 46), fill=WHITE)
        d.text((220, y+60), s, font=font(F_SEMI, 32), fill=(190, 205, 235))
        y += 125
    sticker(im, QR, W//2-120, y, h=225)
    footer(im); return im

@post
def p10():
    im = background(); y = 70
    y = draw_lines(im, [[('La idea es quitar', WHITE)], [('la ', WHITE), ('mugre...', YEL)]], y, size=110)
    y = framed_panel(im, B.crop((889, 1436, 2067, 1938)), 980, 520, y+25, angle=1.5)
    draw_lines(im, [[('...sin llevarse la casa', WHITE)], [('con ella.', YEL)]], y+20, size=80)
    footer(im); return im

if __name__ == '__main__':
    only = sys.argv[3:] or None
    for i, fn in enumerate(posts, 1):
        if only and str(i) not in only: continue
        fn().convert('RGB').save(f'{OUT}/post_{i:02d}.png')
    print('ok')
