# Renaissance-styled vertical promo renderer (1080x1920 @30fps).
import json, subprocess, sys, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

S = '/tmp/claude-0/-home-user-Test-Claude/e33c2fef-d0ac-5f96-a87f-244a03a09f07/scratchpad/'
W_, H_ = 1080, 1920
D = json.load(open(S + 'work/edl.json'))
FPS, TOTAL, INTRO, ENDV = D['fps'], D['total'], D['intro'], D['end_voice']
PREVIEW = [int(a) for a in sys.argv[1:]]          # frame numbers to dump as stills (no video)

F = lambda n, s: ImageFont.truetype(S + 'fonts/' + n, s)
GOLD = (212, 175, 55); GOLD_HI = (246, 224, 150); GOLD_LO = (140, 104, 30)
IVORY = (250, 243, 226); UMBER = (32, 20, 12)

# ---------------------------------------------------------------- helpers
def gold_fill(mask):
    """Fill an L mask with a vertical burnished-gold gradient -> RGBA."""
    w, h = mask.size
    y = np.linspace(0, 1, h)[:, None]
    stops = np.array([GOLD_HI, GOLD, GOLD_LO, GOLD], float)
    pos = np.array([0, .45, .8, 1])
    rgb = np.stack([np.interp(y, pos, stops[:, c]) for c in range(3)], -1)
    rgb = np.repeat(rgb, w, 1).astype(np.uint8)
    im = Image.fromarray(rgb, 'RGB').convert('RGBA'); im.putalpha(mask); return im

def text_layer(lines, size=(W_, 400)):
    """lines: list of (text, font, color|'gold', y, tracking). Returns RGBA with soft shadow."""
    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    sh = Image.new('L', size, 0)
    for txt, font, col, y, trk in lines:
        # tracked text: draw char by char
        widths = [font.getlength(ch) for ch in txt]
        tw = sum(widths) + trk * (len(txt) - 1)
        x = (size[0] - tw) / 2
        m = Image.new('L', size, 0); dm = ImageDraw.Draw(m)
        for ch, cw in zip(txt, widths):
            dm.text((x, y), ch, font=font, fill=255); x += cw + trk
        sh.paste(255, (0, 0), m)
        if col == 'gold':
            lay.alpha_composite(gold_fill(m))
        else:
            c = Image.new('RGBA', size, col + (255,)); c.putalpha(m); lay.alpha_composite(c)
    shadow = sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.85))
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    sc = Image.new('RGBA', size, (0, 0, 0, 255)); sc.putalpha(shadow)
    out.alpha_composite(sc, (0, 4)); out.alpha_composite(lay)
    return out

def ornament(width=520, color='gold'):
    """Thin rule with a central lozenge and two dots — classical divider."""
    h = 40; m = Image.new('L', (width, h), 0); d = ImageDraw.Draw(m); c = h // 2
    d.line([(0, c), (width / 2 - 26, c)], fill=255, width=2)
    d.line([(width / 2 + 26, c), (width, c)], fill=255, width=2)
    d.polygon([(width / 2, c - 12), (width / 2 + 14, c), (width / 2, c + 12), (width / 2 - 14, c)], fill=255)
    for dx in (-40, 40): d.ellipse([width / 2 + dx - 4, c - 4, width / 2 + dx + 4, c + 4], fill=255)
    for x0 in (0, width - 8): d.ellipse([x0, c - 4, x0 + 8, c + 4], fill=255)
    return gold_fill(m)

def gold_frame(w, h, pad=26):
    """Double gilded frame with corner squares around a w x h picture. Returns RGBA (w+2pad, h+2pad)."""
    W2, H2 = w + 2 * pad, h + 2 * pad
    m = Image.new('L', (W2, H2), 0); d = ImageDraw.Draw(m)
    d.rectangle([0, 0, W2 - 1, H2 - 1], outline=255, width=7)
    d.rectangle([14, 14, W2 - 15, H2 - 15], outline=255, width=2)
    for (x, y) in [(0, 0), (W2 - 30, 0), (0, H2 - 30), (W2 - 30, H2 - 30)]:
        d.rectangle([x, y, x + 29, y + 29], fill=255)
        d.rectangle([x + 9, y + 9, x + 20, y + 20], fill=0)
    return gold_fill(m)

def warm(im, sat=0.85):
    """Apply the same warm 'old master' grade used on the footage."""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    g = a.mean(-1, keepdims=True); a = g + (a - g) * sat
    a = a * np.array([1.05, 1.0, 0.88]) + np.array([0.02, 0.01, -0.01])
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def vignette_mask(w, h, strength=0.75):
    y, x = np.mgrid[0:h, 0:w]
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h * 0.47) / (h / 2)) ** 2)
    return np.clip(1 - strength * np.clip(r - 0.35, 0, None) ** 1.6, 0, 1)[..., None].astype(np.float32)
VIG = vignette_mask(W_, H_)

def cover(im, w, h):
    return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.45))

# ---------------------------------------------------------------- source images (crop phone-UI icons)
def load_img(n):
    im = Image.open(S + f'in/IMG_{n}.PNG').convert('RGB')
    w, h = im.size
    land = w > h
    box = (int(w * 0.015), int(h * 0.01), int(w * 0.905), int(h * (0.86 if land else 0.905)))
    return warm(im.crop(box))
IMGS = {n: load_img(n) for n in range(8067, 8077)}

# ---------------------------------------------------------------- footage readers
class Reader:
    def __init__(self, c):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', S + f'work/g{c}.mp4', '-f', 'rawvideo',
                                   '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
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
    if f < edl[0]['dst0']:
        e, src = edl[0], max(0, edl[0]['src0'] - (edl[0]['dst0'] - f))
    elif f >= edl[-1]['dst1']:
        e = edl[-1]; src = e['src1'] + (f - e['dst1'])
    else:
        e = next(e for e in edl if e['dst0'] <= f < e['dst1']); src = e['src0'] + f - e['dst0']
    c = e['clip']
    if c not in readers:
        for k in list(readers): readers[k].p.kill(); del readers[k]
        readers[c] = Reader(c)
    fr = readers[c].get(src)
    # punch-in on the second part of a split clip so jump cuts read as intentional
    same = [x for x in edl if x['clip'] == c]
    if len(same) > 1 and same.index(e) % 2 == 1:
        z = 1.08; cw, ch = int(W_ / z), int(H_ / z)
        x0, y0 = (W_ - cw) // 2, int((H_ - ch) * 0.35)
        fr = np.asarray(Image.fromarray(fr[y0:y0 + ch, x0:x0 + cw]).resize((W_, H_), Image.BILINEAR))
    return fr

# ---------------------------------------------------------------- inserts (time in seconds on the final timeline)
INSERTS = [(12.0, 14.35, 8073), (15.35, 17.85, 8068), (17.85, 20.35, 8069), (22.35, 24.95, 8074),
           (29.35, 31.95, 8075), (32.35, 35.25, 8070), (40.55, 43.35, 8071), (43.35, 45.75, 8072),
           (50.85, 53.35, 8067), (53.95, 55.65, 8076)]
XF = 0.3
FRAME_CY = 800
def art_panel(n):
    im = IMGS[n]; w, h = im.size
    s = min(940 / w, 1120 / h); w2, h2 = int(w * s), int(h * s)
    return im, (w2, h2)
PANELS = {n: art_panel(n) for _, _, n in INSERTS}
FRAMES = {n: gold_frame(*PANELS[n][1]) for n in PANELS}

def blurred_bg(fr, dark=0.42):
    small = Image.fromarray(fr).resize((135, 240), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(small.resize((W_, H_), Image.BILINEAR)).astype(np.float32)
    a = a * dark * np.array([1.0, 0.9, 0.75]) + np.array(UMBER) * 0.25
    return a

def insert_frame(base, n, t, t0, t1):
    im, (w2, h2) = PANELS[n]
    p = (t - t0) / (t1 - t0)
    bg = blurred_bg(base.astype(np.uint8))
    z = 1.0 + 0.07 * p                                   # slow Ken Burns push-in
    cw, ch = int(im.width / z), int(im.height / z)
    ox = int((im.width - cw) * (0.5 + 0.15 * np.sin(n))); oy = int((im.height - ch) * 0.5)
    pic = im.crop((ox, oy, ox + cw, oy + ch)).resize((w2, h2), Image.BILINEAR)
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert('RGBA')
    fr = FRAMES[n]; x = (W_ - fr.width) // 2; y = FRAME_CY - fr.height // 2
    shadow = Image.new('RGBA', (fr.width + 80, fr.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([40, 50, fr.width + 40, fr.height + 50], fill=(0, 0, 0, 200))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(22)), (x - 40, y - 40))
    canvas.paste(pic, (x + 26, y + 26))
    canvas.alpha_composite(fr, (x, y))
    return np.asarray(canvas.convert('RGB')).astype(np.float32)

# ---------------------------------------------------------------- subtitles
FIX = {'especiales': 'especialmente'}
words = [dict(w) for w in D['words']]
for w in words: w['w'] = FIX.get(w['w'], w['w'])
phrases, cur = [], []
for i, w in enumerate(words):
    cur.append(w); nxt = words[i + 1] if i + 1 < len(words) else None
    if w['w'][-1] in '.,' or nxt is None or nxt['s'] - w['e'] > 0.45 or nxt['clip'] != w['clip']:
        phrases.append(cur); cur = []
cues = []
def L(ws): return len(' '.join(x['w'] for x in ws))
for ph in phrases:
    n = max(1, -(-L(ph) // 30))
    target = L(ph) / n; cur = []
    for w in ph:
        if cur and L(cur + [w]) > target + 6 and len(cues) >= 0 and L(ph[ph.index(w):]) > 4:
            cues.append(cur); cur = []
        cur.append(w)
    if cur:
        if cues and L(cur) <= 4 and cues[-1][-1]['clip'] == cur[0]['clip'] and cues[-1][-1]['w'][-1] not in '.,' and L(cues[-1]) + L(cur) <= 34:
            cues[-1] += cur
        else: cues.append(cur)
# sentence capitalisation
prev_end = '.'
for c in cues:
    for w in c:
        if prev_end in '.' and w['w']: w['w'] = w['w'][0].upper() + w['w'][1:]
        prev_end = w['w'][-1] if w['w'][-1] in '.,' else 'x'
for k, c in enumerate(cues):
    c_start = c[0]['s'] - 0.08
    c_end = (cues[k + 1][0]['s'] - 0.08) if k + 1 < len(cues) else c[-1]['e'] + 0.4
    c_end = min(c_end, c[-1]['e'] + 0.9)
    cues[k] = dict(words=c, s=c_start, e=c_end)

SUBF = F('EBGaramond-Bold.ttf', 70)
SUB_CY = 1500
def wrap(ws):
    full = ' '.join(w['w'] for w in ws)
    if SUBF.getlength(full) < 760: return [ws]
    best = None
    for k in range(1, len(ws)):
        a = ' '.join(w['w'] for w in ws[:k]); b = ' '.join(w['w'] for w in ws[k:])
        sc = max(SUBF.getlength(a), SUBF.getlength(b))
        if best is None or sc < best[0]: best = (sc, k)
    return [ws[:best[1]], ws[best[1]:]]

sub_cache = {}
def subtitle_img(ci, active):
    key = (ci, active)
    if key in sub_cache: return sub_cache[key]
    c = cues[ci]; lines = wrap(c['words'])
    lh = 86; h = lh * len(lines) + 60
    lay = Image.new('RGBA', (W_, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('L', (W_, h), 0); ds = ImageDraw.Draw(sh)
    idx = 0
    for li, ln in enumerate(lines):
        txt = ' '.join(w['w'] for w in ln)
        x = (W_ - SUBF.getlength(txt)) / 2; y = 22 + li * lh
        for w in ln:
            col = (255, 214, 102) if idx == active else IVORY
            d.text((x, y), w['w'], font=SUBF, fill=col, stroke_width=6, stroke_fill=(12, 8, 5))
            ds.text((x, y), w['w'], font=SUBF, fill=255, stroke_width=10)
            x += SUBF.getlength(w['w'] + ' '); idx += 1
    out = Image.new('RGBA', (W_, h), (0, 0, 0, 0))
    sc = Image.new('RGBA', (W_, h), (0, 0, 0, 255)); sc.putalpha(sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .7)))
    out.alpha_composite(sc, (0, 5)); out.alpha_composite(lay)
    sub_cache[key] = out
    return out

# ---------------------------------------------------------------- titles
def title_intro():
    L = []
    L.append(text_layer([("UNIVERSIDAD INDUSTRIAL", F('Cinzel-Medium.ttf', 40), IVORY, 0, 6),
                         ("DE SANTANDER", F('Cinzel-Medium.ttf', 40), IVORY, 54, 6)], (W_, 120)))
    L.append(text_layer([("Programa especial de", F('Cormorant-Italic.ttf', 76), IVORY, 0, 0)], (W_, 110)))
    L.append(text_layer([("CERÁMICA", F('Cinzel-Bold.ttf', 132), 'gold', 0, 8),
                         ("ARTÍSTICA", F('Cinzel-Bold.ttf', 132), 'gold', 150, 8)], (W_, 320)))
    L.append(text_layer([("Bucaramanga · Colombia", F('Cormorant-Italic.ttf', 58), IVORY, 0, 0)], (W_, 90)))
    return L
INTRO_L = title_intro()
def fullw(l, h=None):
    o = Image.new('RGBA', (W_, h or l.height), (0, 0, 0, 0)); o.alpha_composite(l, ((W_ - l.width) // 2, 0)); return o
ORN = fullw(ornament(560)); ORN_S = fullw(ornament(380))

NAME_L = text_layer([("DRA. MARTA LILIANA TORRES", F('Cinzel-Bold.ttf', 52), 'gold', 0, 3),
                     ("Maestra ceramista · Directora del programa", F('Cormorant-Italic.ttf', 46), IVORY, 74, 0)], (W_, 150))
BADGE_IV = text_layer([("IV", F('Cinzel-Bold.ttf', 120), 'gold', 0, 6),
                       ("SESIONES", F('Cinzel-Medium.ttf', 46), IVORY, 136, 10)], (W_, 210))
BADGE_CUPOS = text_layer([("CUPOS LIMITADOS", F('Cinzel-Bold.ttf', 64), 'gold', 0, 6)], (W_, 100))
def plate(layer, w, h, y0=0):
    o = Image.new('RGBA', layer.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    x0 = (W_ - w) // 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 18, fill=(28, 18, 10, 200), outline=GOLD + (255,), width=3)
    o.alpha_composite(layer); return o
_bl = text_layer([("ENLACE DE INSCRIPCIÓN", F('Cinzel-Bold.ttf', 50), 'gold', 34, 3)], (W_, 190))
_m = Image.new('L', (W_, 190), 0); ImageDraw.Draw(_m).polygon([(W_/2 - 22, 118), (W_/2 + 22, 118), (W_/2, 150)], fill=255)
_bl.alpha_composite(gold_fill(_m))
BADGE_LINK = plate(_bl, 780, 170, 10)
OUT_L = [text_layer([("Dirige", F('Cormorant-Italic.ttf', 56), IVORY, 0, 0)], (W_, 80)),
         text_layer([("DRA. MARTA", F('Cinzel-Bold.ttf', 84), 'gold', 0, 5),
                     ("LILIANA TORRES", F('Cinzel-Bold.ttf', 84), 'gold', 100, 5)], (W_, 210)),
         text_layer([("Maestra ceramista", F('Cormorant-Italic.ttf', 54), IVORY, 0, 0)], (W_, 80)),
         text_layer([("Programa especial de Cerámica Artística", F('Cormorant-SemiBold.ttf', 50), IVORY, 0, 0),
                     ("Cuatro sesiones · Cupos limitados", F('Cormorant-Italic.ttf', 48), IVORY, 64, 0)], (W_, 130)),
         text_layer([("INSCRÍBETE", F('Cinzel-Bold.ttf', 96), 'gold', 0, 10)], (W_, 130)),
         text_layer([("UNIVERSIDAD INDUSTRIAL DE SANTANDER", F('Cinzel-Medium.ttf', 34), IVORY, 0, 3),
                     ("Bucaramanga", F('Cormorant-Italic.ttf', 46), IVORY, 52, 0)], (W_, 120))]

def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def put(canvas, layer, y, t, t_in, t_out=None, rise=24, dur=0.7):
    a = ease((t - t_in) / dur)
    if t_out is not None: a *= 1 - ease((t - t_out) / 0.4)
    if a <= 0: return
    l = layer
    if a < 1:
        l = layer.copy(); l.putalpha(l.getchannel('A').point(lambda v: int(v * a)))
    canvas.alpha_composite(l, (0, int(y + rise * (1 - a))))

# intro / outro backgrounds
def dark_cover(n, dark=0.42):
    a = np.asarray(cover(IMGS[n], int(W_ * 1.1), int(H_ * 1.1))).astype(np.float32)
    return a * dark
INTRO_BG = dark_cover(8072, 0.40)
OUTRO_BG = dark_cover(8076, 0.30)
OUT_PIC = IMGS[8070]; ow = 820; oh = int(OUT_PIC.height * ow / OUT_PIC.width)
OUT_PIC = OUT_PIC.resize((ow, oh), Image.LANCZOS); OUT_FR = gold_frame(ow, oh, 22)

def drift_bg(bg, p, dx=0.0):
    H2, W2 = bg.shape[:2]
    z = 1.0 + 0.05 * p
    cw, ch = int(W_ * 1.1 / z * 0.909), int(H_ * 1.1 / z * 0.909)
    x0 = int((W2 - cw) * (0.5 + dx * (p - .5))); y0 = int((H2 - ch) * 0.5)
    return np.asarray(Image.fromarray(bg[y0:y0 + ch, x0:x0 + cw].astype(np.uint8)).resize((W_, H_), Image.BILINEAR)).astype(np.float32)

_g = np.zeros((H_, W_, 4), np.float32); _g[..., :3] = (20, 12, 6)
_g[..., 3] = (np.clip(1 - np.arange(H_) / 520, 0, 1) ** 1.4 * 190)[:, None]
TOPBAND = _g; TOPBAND_IM = Image.fromarray(_g.astype(np.uint8), 'RGBA')
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 5.0, (H_ // 2, W_ // 2, 1)).astype(np.float32) for _ in range(6)]

# ---------------------------------------------------------------- frame compositor
def make_frame(f):
    t = f / FPS
    intro_end = INTRO / FPS; endv = ENDV / FPS; T = TOTAL / FPS
    need_foot = t > intro_end - 0.6 and t < endv + 0.8
    base = footage(f).astype(np.float32) if need_foot else None
    # inserts
    if base is not None:
        img = base
        for (t0, t1, n) in INSERTS:
            if t0 - XF <= t <= t1 + XF:
                ins = insert_frame(base, n, t, t0 - XF, t1 + XF)
                a = ease((t - (t0 - XF)) / XF) * (1 - ease((t - t1) / XF))
                img = img * (1 - a) + ins * a
        img = img * (0.86 + 0.14 * VIG)
    # intro
    if t < intro_end + 0.1:
        p = t / intro_end
        bg = drift_bg(INTRO_BG, p) * VIG
        cv = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert('RGBA')
        put(cv, INTRO_L[0], 470, t, 0.2)
        put(cv, ORN, 620, t, 0.5, rise=0)
        cv.alpha_composite(Image.new('RGBA', (1, 1)), (0, 0))
        put(cv, INTRO_L[1], 700, t, 0.8)
        put(cv, INTRO_L[2], 820, t, 1.2, rise=40, dur=1.0)
        put(cv, ORN_S, 1170, t, 1.9, rise=0)
        cv2 = Image.new('RGBA', cv.size); cv2.alpha_composite(cv)
        put(cv2, INTRO_L[3], 1230, t, 2.1)
        ia = np.asarray(cv2.convert('RGB')).astype(np.float32)
        a = ease((t - (intro_end - 0.5)) / 0.5) if base is not None else 0
        img = ia * (1 - a) + (base * a if base is not None else 0)
    # outro
    if t > endv - 0.05:
        p = (t - endv) / (T - endv)
        bg = drift_bg(OUTRO_BG, p, 0.3) * VIG
        cv = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert('RGBA')
        tt = t - endv
        px = (W_ - OUT_FR.width) // 2; py = 150
        pa = ease(tt / 0.8)
        pic_layer = Image.new('RGBA', (W_, H_), (0, 0, 0, 0))
        pic_layer.paste(OUT_PIC, (px + 22, py + 22)); pic_layer.alpha_composite(OUT_FR, (px, py))
        pic_layer.putalpha(pic_layer.getchannel('A').point(lambda v: int(v * pa)))
        cv.alpha_composite(pic_layer)
        y0 = py + OUT_FR.height + 40
        put(cv, OUT_L[0], y0, tt, 0.4)
        put(cv, OUT_L[1], y0 + 70, tt, 0.7, rise=34, dur=0.9)
        put(cv, OUT_L[2], y0 + 280, tt, 1.1)
        put(cv, ORN, y0 + 370, tt, 1.4, rise=0)
        put(cv, OUT_L[3], y0 + 430, tt, 1.6)
        put(cv, OUT_L[4], y0 + 580, tt, 2.2, rise=30, dur=0.9)
        put(cv, OUT_L[5], H_ - 250, tt, 2.6)
        oa = np.asarray(cv.convert('RGB')).astype(np.float32)
        a = ease((t - (endv - 0.05)) / 0.5)
        img = (img * (1 - a) + oa * a) if base is not None else oa
        img = img * (1 - ease((t - (T - 0.8)) / 0.8))                       # fade to black
    # overlays on the talking section
    cv = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    if intro_end <= t < endv:
        # top gradient for name card / badges
        band_a = max(ease((t - intro_end) / .5) * (1 - ease((t - intro_end - 4.6) / .5)),
                     *[ease((t - a) / .5) * (1 - ease((t - b) / .5)) for a, b in ((26.0, 29.4), (35.6, 38.6), (48.6, 50.9), (55.6, 56.6))])
        if band_a > 0:
            cv.alpha_composite(Image.fromarray((TOPBAND * band_a).astype(np.uint8), 'RGBA') if band_a < 1 else TOPBAND_IM)
        put(cv, NAME_L, 150, t, intro_end + 0.4, intro_end + 4.4)
        put(cv, ORN_S, 300, t, intro_end + 0.6, intro_end + 4.4, rise=0)
        put(cv, BADGE_IV, 140, t, 26.0, 29.2)
        put(cv, BADGE_IV, 140, t, 35.6, 38.4)
        put(cv, BADGE_LINK, 1200, t, 46.8, 48.7)
        put(cv, BADGE_CUPOS, 170, t, 48.6, 50.7)
        put(cv, BADGE_CUPOS, 170, t, 55.6, 56.4)
        # subtitles
        for ci, c in enumerate(cues):
            if c['s'] <= t < c['e']:
                act = -1
                for k, w in enumerate(c['words']):
                    if w['s'] - 0.04 <= t: act = k
                si = subtitle_img(ci, act)
                cv.alpha_composite(si, (0, SUB_CY - si.height // 2))
                break
    out = np.asarray(cv.convert('RGB')).astype(np.float32)
    g = GRAIN[f % len(GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    return np.clip(out + g, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- run
if PREVIEW:
    for f in sorted(PREVIEW):
        Image.fromarray(make_frame(f)).save(S + f'look/p{f:05d}.jpg', quality=88)
    sys.exit()

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}',
                        '-r', str(FPS), '-i', '-', '-i', S + 'work/mix.wav', '-map', '0:v', '-map', '1:a',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                        '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest',
                        S + 'out/promo_ceramica_UIS.mp4'], stdin=subprocess.PIPE)
for f in range(TOTAL):
    enc.stdin.write(make_frame(f).tobytes())
    if f % 150 == 0: print(f, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait()
# SRT
def ts(x):
    ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
with open(S + 'out/promo_ceramica_UIS.srt', 'w') as fh:
    for k, c in enumerate(cues):
        lines = wrap(c['words'])
        fh.write(f"{k + 1}\n{ts(c['s'])} --> {ts(c['e'])}\n" + '\n'.join(' '.join(w['w'] for w in l) for l in lines) + '\n\n')
print('done')
