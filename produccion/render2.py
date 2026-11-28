# Modern TV-spot version (vertical 1080x1920 @30fps) with brochure data, logos and QR from the PDF.
import json, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

S = '/tmp/claude-0/-home-user-Test-Claude/e33c2fef-d0ac-5f96-a87f-244a03a09f07/scratchpad/'
W_, H_ = 1080, 1920
D = json.load(open(S + 'work/edl2.json'))
FPS, TOTAL, INTRO, ENDV = D['fps'], D['total'], D['intro'], D['end_voice']
PREVIEW = [int(a) for a in sys.argv[1:]]
F = lambda n, s: ImageFont.truetype(S + 'fonts/' + n, s)
MB, MXB, MSB, MR = 'Montserrat-Black.ttf', 'Montserrat-ExtraBold.ttf', 'Montserrat-SemiBold.ttf', 'Montserrat-Regular.ttf'
CREAM = (248, 242, 233); DARK = (28, 24, 22); CLAY = (190, 112, 70); GREEN = (106, 180, 62); TAUPE = (112, 98, 88)

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3          # ease-out cubic
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- text helpers
def tw(txt, font, trk=0): return sum(font.getlength(c) for c in txt) + trk * max(len(txt) - 1, 0)
def draw_text(img, xy, txt, font, fill, trk=0, anchor='l'):
    d = ImageDraw.Draw(img); x, y = xy
    w = tw(txt, font, trk)
    if anchor == 'c': x -= w / 2
    elif anchor == 'r': x -= w
    if trk == 0: d.text((x, y), txt, font=font, fill=fill); return w
    for c in txt: d.text((x, y), c, font=font, fill=fill); x += font.getlength(c) + trk
    return w
def layer(h=200): return Image.new('RGBA', (W_, h), (0, 0, 0, 0))
def shadowed(l, r=12, a=0.6, dy=4):
    sh = l.getchannel('A').filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a))
    o = Image.new('RGBA', l.size, (0, 0, 0, 0)); s = Image.new('RGBA', l.size, (0, 0, 0, 255)); s.putalpha(sh)
    o.alpha_composite(s, (0, dy)); o.alpha_composite(l); return o
def with_alpha(l, a):
    if a >= 1: return l
    l = l.copy(); l.putalpha(l.getchannel('A').point(lambda v: int(v * a))); return l
def put(cv, l, x, y, a=1.0):
    if a <= 0.003: return
    cv.alpha_composite(with_alpha(l, a), (int(x), int(y)))

# ---------------------------------------------------------------- assets from the PDF
P = S + 'pdf/'
def rgba(img, mask):
    im = Image.open(P + img).convert('RGB'); m = Image.open(P + mask).convert('L'); im.putalpha(m); return im
UIS = rgba('p1-005.png', 'p1-006.png')
EDI = rgba('p1-007.png', 'p1-008.png'); EDI = EDI.crop(EDI.getchannel('A').getbbox())
QR = Image.open(P + 'p1-009.png').convert('RGB')
COVER = Image.open(P + 'p1-000.png').convert('RGB')
SESS = [  # bg, cutout(img,mask), word, ordinal, date, methodology (exact text from the brochure)
    ('px-000.png', ('px-001.png', 'px-002.png'), 'MATERIA', 'PRIMERA SESIÓN', 'DICIEMBRE 04',
     ['Aprende a preparar la pasta cerámica,', 'explora su textura y experimenta amasando.'], 'Respira, siente y disfruta el comienzo'),
    ('px-009.png', ('px-013.png', 'px-014.png'), 'FORMA', 'SEGUNDA SESIÓN', 'DICIEMBRE 07',
     ['Es momento de transformar las', 'planchas en algo propio.'], 'Menos prisa, más creatividad'),
    ('px-019.png', ('px-020.png', 'px-021.png'), 'IDENTIDAD', 'TERCERA SESIÓN', 'DICIEMBRE 09',
     ['Dale personalidad a tus creaciones', 'con engobes y esgrafiado.'], 'Cada pieza es una expresión única'),
    ('px-026.png', ('px-027.png', 'px-028.png'), 'FUEGO', 'CUARTA SESIÓN', 'DICIEMBRE 11',
     ['Recibe tus piezas terminadas, celebra', 'el proceso y comparte el resultado.'], 'El fuego es transformador'),
]
def fill_cover(im, w=W_, h=H_, cy=0.5): return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, cy))
SESS_IMG = []
for bg, (ci, cm), *_ in SESS:
    b = Image.open(P + bg).convert('RGB')
    c = Image.open(P + ci).convert('RGB'); c.putalpha(Image.open(P + cm).convert('L').resize(c.size))
    if c.size != b.size: c = c.resize(b.size)
    s = max(W_ * 1.08 / b.width, H_ * 1.08 / b.height)
    size = (int(b.width * s), int(b.height * s))
    SESS_IMG.append((b.resize(size, Image.LANCZOS), c.resize(size, Image.LANCZOS)))

def load_art(n):
    im = Image.open(S + f'in/IMG_{n}.PNG').convert('RGB'); w, h = im.size
    return im.crop((int(w * .015), int(h * .01), int(w * .905), int(h * (.86 if w > h else .905))))
ART = {n: load_art(n) for n in (8068, 8069, 8073, 8074, 8070, 8076, 8072)}

# ---------------------------------------------------------------- persistent logo header
def logo_header():
    l = layer(170)
    u = UIS.resize((int(UIS.width * 88 / UIS.height), 88), Image.LANCZOS)
    l.alpha_composite(u, (48, 50))
    x = 48 + u.width + 18
    d = ImageDraw.Draw(l)
    f = F(MSB, 21)
    for i, t in enumerate(['Facultad de', 'Ingenierías', 'Fisicomecánicas']): d.text((x, 50 + i * 28), t, font=f, fill=CREAM)
    x2 = x + max(f.getlength(t) for t in ['Fisicomecánicas']) + 16
    d.line([(x2, 54), (x2, 134)], fill=CREAM, width=2)
    for i, t in enumerate(['Escuela de Diseño', 'Industrial']): d.text((x2 + 16, 64 + i * 28), t, font=f, fill=CREAM)
    e = EDI.resize((int(EDI.width * 104 / EDI.height), 104), Image.LANCZOS)
    l.alpha_composite(e, (W_ - 48 - e.width, 42))
    return shadowed(l, 8, 0.55, 2)
HEADER = logo_header()
TOPGRAD = np.zeros((380, W_, 4), np.uint8); TOPGRAD[..., :3] = DARK
TOPGRAD[..., 3] = (np.clip(1 - np.arange(380) / 380, 0, 1) ** 1.5 * 170).astype(np.uint8)[:, None]
TOPGRAD = Image.fromarray(TOPGRAD, 'RGBA')

# ---------------------------------------------------------------- footage
class Reader:
    def __init__(self, c):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', S + f'work/h{c}.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE, bufsize=10 ** 8)
        self.idx = -1; self.last = None
    def get(self, i):
        while self.idx < i:
            b = self.p.stdout.read(W_ * H_ * 3)
            if len(b) < W_ * H_ * 3: return self.last
            self.last = np.frombuffer(b, np.uint8).reshape(H_, W_, 3); self.idx += 1
        return self.last
readers = {}
def footage(f):
    edl = D['edl']
    if f < edl[0]['dst0']: e = edl[0]; src = max(0, e['src0'] - (e['dst0'] - f))
    elif f >= edl[-1]['dst1']: e = edl[-1]; src = e['src1'] + (f - e['dst1'])
    else: e = next(e for e in edl if e['dst0'] <= f < e['dst1']); src = e['src0'] + f - e['dst0']
    c = e['clip']
    if c not in readers:
        for k in list(readers): readers[k].p.kill(); del readers[k]
        readers[c] = Reader(c)
    fr = readers[c].get(src)
    same = [x for x in edl if x['clip'] == c]
    if len(same) > 1 and same.index(e) % 2 == 1:
        z = 1.1; cw, ch = int(W_ / z), int(H_ / z); x0, y0 = (W_ - cw) // 2, int((H_ - ch) * .35)
        fr = np.asarray(Image.fromarray(fr[y0:y0 + ch, x0:x0 + cw]).resize((W_, H_), Image.BILINEAR))
    return Image.fromarray(fr)

def blur_bg(img, dark=0.55):
    s = img.resize((108, 192), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W_, H_), Image.BILINEAR)
    a = np.asarray(s).astype(np.float32) * dark + np.array(DARK) * (1 - dark) * 0.6
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- subtitles (serif, high contrast box)
words = [dict(w) for w in D['words']]
for w in words:
    if w['w'] == 'especiales': w['w'] = 'especialmente'
phrases, cur = [], []
for i, w in enumerate(words):
    cur.append(w); nxt = words[i + 1] if i + 1 < len(words) else None
    if w['w'][-1] in '.,' or nxt is None or nxt['s'] - w['e'] > 0.45 or nxt['clip'] != w['clip']:
        phrases.append(cur); cur = []
def Lc(ws): return len(' '.join(x['w'] for x in ws))
cues = []
for ph in phrases:
    n = max(1, -(-Lc(ph) // 30)); target = Lc(ph) / n; cur = []
    for w in ph:
        if cur and Lc(cur + [w]) > target + 6 and Lc(ph[ph.index(w):]) > 4: cues.append(cur); cur = []
        cur.append(w)
    if cur:
        if cues and Lc(cur) <= 4 and cues[-1][-1]['clip'] == cur[0]['clip'] and cues[-1][-1]['w'][-1] not in '.,' and Lc(cues[-1]) + Lc(cur) <= 34:
            cues[-1] += cur
        else: cues.append(cur)
prev = '.'
for c in cues:
    for w in c:
        if prev == '.': w['w'] = w['w'][0].upper() + w['w'][1:]
        prev = w['w'][-1] if w['w'][-1] in '.,' else 'x'
for k, c in enumerate(cues):
    e = (cues[k + 1][0]['s'] - 0.08) if k + 1 < len(cues) else c[-1]['e'] + 0.4
    cues[k] = dict(words=c, s=c[0]['s'] - 0.08, e=min(e, c[-1]['e'] + 0.9))
SUBF = F('SourceSerif4-Bold.ttf', 60)
def wrap(ws):
    full = ' '.join(w['w'] for w in ws)
    if SUBF.getlength(full) < 820: return [ws]
    best = min(range(1, len(ws)), key=lambda k: max(SUBF.getlength(' '.join(w['w'] for w in ws[:k])), SUBF.getlength(' '.join(w['w'] for w in ws[k:]))))
    return [ws[:best], ws[best:]]
sub_cache = {}
def subtitle(ci, act):
    if (ci, act) in sub_cache: return sub_cache[(ci, act)]
    lines = wrap(cues[ci]['words']); lh = 78
    l = layer(lh * len(lines) + 50); d = ImageDraw.Draw(l)
    widths = [SUBF.getlength(' '.join(w['w'] for w in ln)) for ln in lines]
    bw = max(widths) + 64; x0 = (W_ - bw) / 2
    d.rounded_rectangle([x0, 6, x0 + bw, 6 + lh * len(lines) + 30], 22, fill=(10, 9, 8, 215))
    idx = 0
    for li, ln in enumerate(lines):
        x = (W_ - widths[li]) / 2; y = 14 + li * lh
        for w in ln:
            col = (255, 214, 92) if idx == act else (255, 255, 255)
            d.text((x, y), w['w'], font=SUBF, fill=col); x += SUBF.getlength(w['w'] + ' '); idx += 1
    sub_cache[(ci, act)] = l; return l

# ---------------------------------------------------------------- graphic builders
def pill(txt, font, fg, bg, padx=26, pady=14, trk=0):
    w = tw(txt, font, trk) + 2 * padx; asc, desc = font.getmetrics(); h = asc + desc + 2 * pady
    l = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=bg)
    draw_text(l, (padx, pady - 2), txt, font, fg, trk); return l

def lower_third():
    l = Image.new('RGBA', (900, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    d.rounded_rectangle([0, 0, 14, 190], 7, fill=GREEN)
    d.rounded_rectangle([30, 0, 880, 120], 18, fill=CREAM + (245,))
    draw_text(l, (60, 26), 'Dra. Marta Liliana Torres', F(MXB, 50), DARK)
    d.rounded_rectangle([30, 132, 640, 190], 14, fill=DARK + (235,))
    draw_text(l, (56, 142), 'MAESTRA CERAMISTA · DIRECTORA', F(MSB, 27), CREAM, 2)
    return shadowed(l, 14, 0.45)
LT = lower_third()

def info_rows():
    rows = [('cal', 'Diciembre 04 – Diciembre 11', 'Cuatro sesiones'),
            ('clock', '4:00 pm a 6:00 pm', 'Horario de cada sesión'),
            ('pin', 'Taller de Cerámica UIS', 'Universidad Industrial de Santander'),
            ('tag', 'Valor del curso: $ 600 mil', 'Materiales, herramientas y quema incluidos')]
    out = []
    for icon, a, b in rows:
        l = Image.new('RGBA', (920, 132), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
        d.rounded_rectangle([0, 0, 919, 131], 24, fill=CREAM + (246,))
        d.ellipse([24, 22, 112, 110], fill=CLAY)
        cx, cy = 68, 66; wc = CREAM
        if icon == 'cal':
            d.rounded_rectangle([cx - 24, cy - 20, cx + 24, cy + 24], 6, outline=wc, width=4)
            d.line([(cx - 24, cy - 8), (cx + 24, cy - 8)], fill=wc, width=4)
            for dx in (-12, 12): d.line([(cx + dx, cy - 28), (cx + dx, cy - 16)], fill=wc, width=4)
        elif icon == 'clock':
            d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=wc, width=4)
            d.line([(cx, cy), (cx, cy - 16)], fill=wc, width=4); d.line([(cx, cy), (cx + 12, cy + 6)], fill=wc, width=4)
        elif icon == 'pin':
            d.ellipse([cx - 20, cy - 30, cx + 20, cy + 10], outline=wc, width=4)
            d.polygon([(cx - 17, cy), (cx + 17, cy), (cx, cy + 30)], fill=wc); d.ellipse([cx - 7, cy - 17, cx + 7, cy - 3], fill=wc)
        else:
            d.polygon([(cx - 26, cy - 4), (cx - 4, cy - 26), (cx + 24, cy - 26), (cx + 24, cy + 2), (cx + 2, cy + 24)], outline=wc, width=4)
            d.ellipse([cx + 8, cy - 18, cx + 16, cy - 10], fill=wc)
        draw_text(l, (138, 22), a, F(MXB, 40), DARK)
        draw_text(l, (138, 76), b, F(MSB, 28), TAUPE)
        out.append(shadowed(l, 14, 0.4))
    return out
ROWS = info_rows()

def qr_card(w=560):
    q = QR.resize((w - 80, w - 80), Image.NEAREST)
    l = Image.new('RGBA', (w, w + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    d.rounded_rectangle([0, 0, w - 1, w + 119], 36, fill=(255, 255, 255, 255))
    l.paste(q, (40, 40))
    d.rounded_rectangle([40, w - 10, w - 40, w + 84], 22, fill=GREEN)
    draw_text(l, (w / 2, w + 37 - int(w / 19) * 0.62), 'ESCANEA E INSCRÍBETE', F(MXB, int(w / 19)), (255, 255, 255), 1, 'c')
    return shadowed(l, 18, 0.5, 6)
QRC = qr_card(); QRC_S = qr_card(440)

def big_lines(lines, font, fill, trk=0, lh=None):
    lh = lh or int(font.size * 1.05); l = layer(lh * len(lines) + 20)
    for i, t in enumerate(lines): draw_text(l, (W_ / 2, i * lh), t, font, fill, trk, 'c')
    return l

def art_card(n, w=860, h=1000):
    im = ART[n]; s = min(w / im.width, h / im.height); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 34, fill=255)
    c = im.convert('RGBA'); c.putalpha(m)
    o = Image.new('RGBA', (c.width + 60, c.height + 60), (0, 0, 0, 0)); o.alpha_composite(c, (30, 30))
    tag = pill('OBRA · MARTA LILIANA TORRES', F(MSB, 22), CREAM, DARK + (230,), 18, 10, 2)
    o.alpha_composite(tag, (52, o.height - 30 - tag.height - 22))
    return shadowed(o, 22, 0.6, 10)
ARTS = {n: art_card(n) for n in ART}

# ---------------------------------------------------------------- timeline (seconds)
tI = INTRO / FPS; tE = ENDV / FPS; T = TOTAL / FPS
ART_INS = [(9.8, 12.15, 8073), (13.15, 15.65, 8068), (15.65, 18.15, 8069), (20.15, 22.75, 8074)]
TITLE = (24.3, 27.9)
SESS_T = [(27.9, 31.2), (31.2, 34.5), (34.5, 37.8), (37.8, 41.1)]
QR_T = (44.5, 46.7); CUPOS_T = (46.6, 48.4); INFO_T = (48.4, 53.5)

def slide_alpha(t, t0, t1, d=0.28):
    return ease((t - t0) / d), ease((t - (t1 - d)) / d)

def full_scene(t, t0, t1, render):
    """Full-screen scene that wipes in from the right and out to the left."""
    a_in, a_out = slide_alpha(t, t0, t1)
    img = render(t - t0)
    dx = int(W_ * (1 - a_in)) - int(W_ * a_out)
    return img, dx

def scene_title(lt):
    bg = fill_cover(COVER, cy=0.45).resize((int(W_ * 1.06), int(H_ * 1.06)))
    z = 1 + 0.04 * lt; c = bg.crop((0, 0, int(bg.width / z), int(bg.height / z))).resize((W_, H_), Image.BILINEAR)
    a = np.asarray(c).astype(np.float32) * 0.52 + np.array(TAUPE) * 0.35
    cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    k = [ease((lt - d) / .45) for d in (0.15, 0.35, 0.75, 1.05, 1.35)]
    put(cv, shadowed(big_lines(['CERÁMICA', 'PARA EL', 'BIENESTAR'], F(MB, 118), CREAM, 4, 122)), 0, 430 + 40 * (1 - k[0]), k[0])
    put(cv, shadowed(big_lines(['Experiencia guiada por maestros ceramistas', 'formados en técnicas europeas y latinoamericanas'], F(MSB, 33), CREAM, 0, 46)), 0, 860 + 30 * (1 - k[1]), k[1])
    p = pill('4 SESIONES  ·  DICIEMBRE 04 – 11', F(MXB, 38), DARK, CREAM + (255,), 34, 18, 2)
    put(cv, shadowed(p), (W_ - p.width) / 2, 1010 + 30 * (1 - k[2]), k[2])
    return cv

def scene_session(i, lt):
    bg, cut = SESS_IMG[i]; _, _, word, ordn, date, meth, motto = SESS[i]
    z = 1 + 0.05 * lt / 3.3; w, h = int(W_ * 1.08 / z * 0.926), int(H_ * 1.08 / z * 0.926)
    x0 = (bg.width - w) // 2; y0 = int((bg.height - h) * 0.4)
    b = bg.crop((x0, y0, x0 + w, y0 + h)).resize((W_, H_), Image.BILINEAR)
    c = cut.crop((x0, y0, x0 + w, y0 + h)).resize((W_, H_), Image.BILINEAR)
    a = np.asarray(b).astype(np.float32) * 0.62 + np.array(TAUPE) * 0.28
    cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    k = [ease((lt - d) / .4) for d in (0.1, 0.25, 0.45, 0.7, 0.95)]
    num = pill(f'0{i + 1}', F(MB, 40), CREAM, CLAY + (255,), 22, 10)
    put(cv, num, (W_ - num.width) / 2, 300, k[0])
    put(cv, shadowed(big_lines([' '.join(ordn)], F(MSB, 30), CREAM)), 0, 380, k[0])
    hdr_after = (num, k[0])
    fs = 190 if len(word) <= 7 else 150
    put(cv, shadowed(big_lines([word], F(MB, fs), CREAM, 2), 16, 0.35), 0, 430 + 50 * (1 - k[1]), k[1])
    if i == 1: cv.alpha_composite(c)                    # subject in front of the title (where it stays legible)
    put(cv, shadowed(big_lines([' '.join(date)], F(MSB, 32), CREAM)), 0, 440 + fs + 20, k[2])
    card = Image.new('RGBA', (940, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, 939, 209], 26, fill=CREAM + (240,))
    for j, ln in enumerate(meth): draw_text(card, (470, 26 + j * 50), ln, F(MSB, 36), DARK, 0, 'c')
    draw_text(card, (470, 140), motto.upper(), F(MXB, 26), CLAY, 3, 'c')
    put(cv, shadowed(card, 16, 0.4), 70, 1110 + 40 * (1 - k[3]), k[3])
    return cv

def scene_outro(lt):
    bg = fill_cover(COVER, cy=0.4)
    a = np.asarray(bg).astype(np.float32) * 0.35 + np.array(DARK) * 0.45
    cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    k = [ease((lt - d) / .45) for d in (0.1, 0.3, 0.55, 0.8, 1.0, 1.2, 1.4, 1.7, 2.0)]
    put(cv, HEADER, 0, 0, k[0])
    put(cv, shadowed(big_lines(['CERÁMICA PARA', 'EL BIENESTAR'], F(MB, 96), CREAM, 3, 100)), 0, 230 + 30 * (1 - k[1]), k[1])
    put(cv, shadowed(big_lines(['Dirige: Dra. Marta Liliana Torres · Maestra ceramista'], F(MSB, 30), (255, 214, 92))), 0, 450, k[2])
    for j, r in enumerate(ROWS):
        rs = r.resize((int(r.width * 0.86), int(r.height * 0.86)), Image.LANCZOS)
        put(cv, rs, (W_ - rs.width) / 2 + 60 * (1 - k[3 + min(j, 3)]), 520 + j * 122, k[3 + min(j, 3)])
    put(cv, QRC_S, (W_ - QRC_S.width) / 2, 1010 + 40 * (1 - k[7]), k[7])
    pulse = 1 + 0.04 * np.sin(lt * 6) * (lt > 2.4)
    p = pill('INSCRÍBETE · CUPOS LIMITADOS', F(MB, 44), (255, 255, 255), GREEN + (255,), 40, 22, 2)
    p = p.resize((int(p.width * pulse), int(p.height * pulse)), Image.LANCZOS)
    put(cv, shadowed(p), (W_ - p.width) / 2, 1600 - (p.height - 102) / 2, k[8])
    put(cv, big_lines(['MATERIALES, HERRAMIENTAS Y QUEMA INCLUIDOS'], F(MSB, 24), CREAM, 3), 0, 1750, k[8])
    return cv

def scene_intro(t):
    bg = fill_cover(COVER, cy=0.45)
    z = 1.12 - 0.08 * t / tI; w, h = int(W_ / z), int(H_ / z)
    c = bg.crop(((W_ - w) // 2, (H_ - h) // 3, (W_ - w) // 2 + w, (H_ - h) // 3 + h)).resize((W_, H_), Image.BILINEAR)
    a = np.asarray(c).astype(np.float32) * 0.6 + np.array(TAUPE) * 0.25
    cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    cv.alpha_composite(TOPGRAD); put(cv, HEADER, 0, 0, ease(t / .4))
    l1 = ['Entre tus manos,', 'la materia cambia;']; l2 = ['en el proceso,', 'cambias tú.']
    for i, ln in enumerate(l1):
        k = ease((t - 0.1 - i * 0.25) / .35)
        put(cv, shadowed(big_lines([ln], F(MXB, 78), CREAM)), 0, 720 + i * 92 + 30 * (1 - k), k)
    for i, ln in enumerate(l2):
        k = ease((t - 0.9 - i * 0.25) / .35)
        put(cv, shadowed(big_lines([ln], F(MB, 92), (255, 214, 92) if i else CREAM)), 0, 940 + i * 104 + 30 * (1 - k), k)
    return cv

# ---------------------------------------------------------------- compositor
def make_frame(f):
    t = f / FPS
    if t < tI - 0.25:
        cv = scene_intro(t)
    else:
        base = footage(f).convert('RGBA') if t < tE + 0.4 else None
        cv = base if base is not None else Image.new('RGBA', (W_, H_), DARK + (255,))
        if t < tI:                               # whip from intro
            k = ease_io((t - (tI - 0.25)) / 0.25)
            intro = scene_intro(t); cv = cv.copy(); cv.paste(intro, (int(-W_ * k), 0)); cv.paste(base, (int(W_ * (1 - k)), 0))
        on_full = False
        # artwork inserts: blurred footage bg + card sliding in
        for t0, t1, n in ART_INS:
            if t0 - 0.05 <= t <= t1 + 0.3:
                a_in, a_out = slide_alpha(t, t0, t1 + 0.3)
                bg = blur_bg(base.convert('RGB')).convert('RGBA')
                cv = Image.blend(cv, bg, min(a_in, 1 - a_out))
                card = ARTS[n]; z = 1 + 0.03 * (t - t0)
                cs = card.resize((int(card.width * z), int(card.height * z)), Image.BILINEAR)
                x = (W_ - cs.width) / 2 + W_ * (1 - a_in) - W_ * a_out; y = 820 - cs.height / 2
                put(cv, cs, x, y)
        # full-screen scenes
        for (t0, t1), fn in [(TITLE, scene_title)] + [((a, b), (lambda i: (lambda lt: scene_session(i, lt)))(i)) for i, (a, b) in enumerate(SESS_T)]:
            if t0 <= t <= t1:
                img, dx = full_scene(t, t0, t1, fn)
                prev_cv = cv; cv = prev_cv.copy(); cv.paste(img, (dx, 0)); on_full = True
        # info overlays on the talking head
        if not on_full and tI <= t < tE:
            cv = cv.copy()
            a = min(ease((t - tI - 0.2) / .35), 1 - ease((t - tI - 4.6) / .3))
            if a > 0: put(cv, LT, -900 * (1 - a) + 60, 1150, a)
            if 39.6 <= t <= 43.9:
                k = min(ease((t - 39.6) / .35), 1 - ease((t - 43.6) / .3))
                p = Image.new('RGBA', (960, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
                d.rounded_rectangle([0, 0, 959, 199], 26, fill=DARK + (232,))
                draw_text(p, (480, 30), 'MAESTROS CERAMISTAS FORMADOS EN', F(MSB, 30), CREAM, 2, 'c')
                draw_text(p, (480, 80), 'técnicas europeas', F(MXB, 44), (255, 214, 92), 0, 'c')
                draw_text(p, (480, 132), 'y latinoamericanas', F(MXB, 44), (255, 214, 92), 0, 'c')
                put(cv, shadowed(p), 60, 1100 + 40 * (1 - k), k)
            if QR_T[0] <= t <= QR_T[1]:
                k = min(ease((t - QR_T[0]) / .3), 1 - ease((t - QR_T[1] + .3) / .3))
                z = 0.7 + 0.3 * k; q = QRC.resize((int(QRC.width * z), int(QRC.height * z)), Image.BILINEAR)
                put(cv, q, (W_ - q.width) / 2, 700 - q.height / 2 + 60, k)
            if CUPOS_T[0] <= t <= CUPOS_T[1]:
                k = min(ease((t - CUPOS_T[0]) / .25), 1 - ease((t - CUPOS_T[1] + .25) / .25))
                p = pill('CUPOS LIMITADOS', F(MB, 70), (255, 255, 255), CLAY + (255,), 48, 26, 4)
                z = 1.35 - 0.35 * k; p = p.resize((int(p.width * z), int(p.height * z)), Image.BILINEAR)
                put(cv, shadowed(p), (W_ - p.width) / 2, 560 - p.height / 2, k)
            if INFO_T[0] <= t <= INFO_T[1]:
                for j, r in enumerate(ROWS):
                    k = min(ease((t - INFO_T[0] - j * 0.18) / .35), 1 - ease((t - INFO_T[1] + .3) / .3))
                    put(cv, r, (W_ - r.width) / 2 + 300 * (1 - k), 640 + j * 146, k)
        # header on top of everything in the talking section
        if tI - 0.25 <= t < tE + 0.1:
            cv = cv.copy() if cv is base else cv
            cv.alpha_composite(TOPGRAD); cv.alpha_composite(HEADER)
        # subtitles
        if tI <= t < tE:
            for ci, c in enumerate(cues):
                if c['s'] <= t < c['e']:
                    act = max([k for k, w in enumerate(c['words']) if w['s'] - 0.04 <= t], default=-1)
                    s = subtitle(ci, act); cv.alpha_composite(s, (0, 1420 - s.height // 2)); break
        # outro: slide up
        if t >= tE:
            lt = t - tE; k = ease_io(lt / 0.4)
            o = scene_outro(lt); cv = cv.copy(); cv.paste(o, (0, int(H_ * (1 - k))))
            cv = Image.fromarray((np.asarray(cv.convert('RGB')).astype(np.float32) * (1 - ease_io((t - (T - 0.6)) / 0.6))).astype(np.uint8)).convert('RGBA')
    return np.asarray(cv.convert('RGB'))

if PREVIEW:
    for f in PREVIEW: Image.fromarray(make_frame(f)).save(S + f'look/q{f:05d}.jpg', quality=88)
    sys.exit()
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(FPS), '-i', '-',
                        '-i', S + 'work/mix2.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest',
                        S + 'out/spot_TV_ceramica_bienestar_UIS.mp4'], stdin=subprocess.PIPE)
for f in range(TOTAL):
    enc.stdin.write(make_frame(f).tobytes())
    if f % 150 == 0: print(f, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait()
def ts(x):
    ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
with open(S + 'out/spot_TV_ceramica_bienestar_UIS.srt', 'w') as fh:
    for k, c in enumerate(cues):
        fh.write(f"{k + 1}\n{ts(c['s'])} --> {ts(c['e'])}\n" + '\n'.join(' '.join(w['w'] for w in l) for l in wrap(c['words'])) + '\n\n')
print('done')
