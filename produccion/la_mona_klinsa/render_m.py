# La Mona Klinsa — "La Tía Chismosa": 70s grindhouse / chapter-card style vertical spot (1080x1920 @30).
import json, subprocess, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops

S = '/tmp/claude-0/-home-user-Test-Claude/e33c2fef-d0ac-5f96-a87f-244a03a09f07/scratchpad/'
SRC = S + 'mona/'
W_, H_ = 1080, 1920
D = json.load(open(S + 'mw/edl.json'))
FPS, TOTAL, INTRO, ENDV = D['fps'], D['total'], D['intro'], D['end_voice']
GAPS = [(g['f0'] / FPS, g['f1'] / FPS) for g in D['gaps']]
MODE = sys.argv[1] if len(sys.argv) > 1 else 'render'
PREVIEW = [int(a) for a in sys.argv[2:]]
F = lambda n, s: ImageFont.truetype(S + 'fonts/' + n, s)
ANTON, BEBAS, OSW, COUR, COURB, PLAY = 'Anton.ttf', 'BebasNeue.ttf', 'Oswald-Bold.ttf', 'CP_a.ttf', 'CP_b.ttf', 'Playfair-BlackItalic.ttf'
YEL = (255, 206, 0); RED = (205, 28, 30); BLK = (8, 8, 8); PAPER = (236, 222, 190); BLUE = (14, 44, 118); CYAN = (40, 160, 230)
WHITE = (255, 255, 255)
PHONE = '320 919 6541'

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def smooth(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- source crops (comic B-rolls)
A = '054DE09D-506B-4248-A5B5-81A0F7A2D2A6.png'; Bf = '62AD5FF2-E372-43D9-AAD1-C644E237F8C3.png'
C = '7A3DB4E7-72AD-4775-B574-17087D4445DF.png'; Df = '923529FC-E042-4A76-B5A5-53927FFD19F8.png'
POSTER = '833653CF-27DA-4ECF-B498-9E036DEEF67D.png'; VAN = '7DDBB287-3E53-43B3-81F4-DE6922244388.png'
CROPS = {
    'wall_before': (A, (510, 12, 1020, 488)), 'worker_wall': (A, (8, 502, 507, 908)), 'tia_glasses': (A, (518, 502, 1020, 908)),
    'floor_ba': (A, (8, 918, 1020, 1170)),
    'drive_dirty': (Bf, (527, 12, 1018, 510)), 'worker_drive': (Bf, (9, 518, 489, 918)), 'drive_clean': (Bf, (497, 518, 1018, 918)),
    'tia_coffee': (Bf, (9, 922, 1018, 1178)),
    'facade_dirty': (C, (507, 12, 1017, 495)), 'worker_facade': (C, (8, 507, 488, 930)), 'facade_clean': (C, (495, 507, 1017, 930)),
    'van_equip': (C, (593, 938, 1017, 1253)),
    'house_before': (Df, (539, 12, 1018, 660)), 'house_after': (Df, (12, 675, 519, 1140)), 'tia_shock': (Df, (527, 675, 1018, 1140)),
    'logo': (POSTER, (190, 780, 870, 1205)), 'mona_hero': (POSTER, (500, 40, 1024, 960)),
    'van_mona': (VAN, (520, 0, 1130, 1024)),
}
_cache = {}
def crop(name):
    if name not in _cache:
        f, box = CROPS[name]; _cache[name] = Image.open(SRC + f).convert('RGB').crop(box)
    return _cache[name]
def cover(im, w=W_, h=H_, c=(0.5, 0.5)): return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=c)

def grade70(im, warm=1.0):
    a = np.asarray(im).astype(np.float32) / 255
    a = a * np.array([1.06, 1.0, 0.88]) ** warm + np.array([0.02, 0.0, -0.01])
    a = 0.5 + (a - 0.5) * 1.08
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def halftone_duo(im, c_dark, c_light, cell=9, gamma=1.0):
    """Two-tone halftone print look (pulp poster)."""
    g = np.asarray(im.convert('L')).astype(np.float32) / 255
    h, w = g.shape
    y, x = np.mgrid[0:h, 0:w]
    # rotate grid 30°
    ca, sa = math.cos(0.52), math.sin(0.52)
    u = (x * ca + y * sa) / cell; v = (-x * sa + y * ca) / cell
    du = u - np.round(u); dv = v - np.round(v)
    dist = np.sqrt(du ** 2 + dv ** 2)
    small = Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(cell / 2.5))
    gb = (np.asarray(small).astype(np.float32) / 255) ** gamma
    r = np.sqrt(np.clip(1 - gb, 0, 1)) * 0.62
    ink = (dist < r).astype(np.float32)
    ink = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)[..., None] / 255
    out = np.array(c_light) * (1 - ink) + np.array(c_dark) * ink
    return Image.fromarray(out.astype(np.uint8))

def paper_texture(w, h, base=PAPER, seed=1):
    r = np.random.default_rng(seed)
    n = r.normal(0, 1, (h // 4, w // 4)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) - 128
    fine = r.normal(0, 7, (h, w)).astype(np.float32)
    a = np.array(base, np.float32)[None, None] + (n * 0.35 + fine)[..., None]
    y, x = np.mgrid[0:h, 0:w]
    vig = 1 - 0.35 * (((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) ** 1.5
    a = a * vig[..., None].clip(0.5, 1)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def tw(t, f, trk=0): return sum(f.getlength(c) for c in t) + trk * max(len(t) - 1, 0)
def text(img, xy, t, f, fill, trk=0, anchor='l', stroke=0, sfill=BLK):
    d = ImageDraw.Draw(img); x, y = xy; w = tw(t, f, trk)
    if anchor == 'c': x -= w / 2
    elif anchor == 'r': x -= w
    for ch in t:
        d.text((x, y), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill); x += f.getlength(ch) + trk
    return w
def offset_title(img, y, t, f, fill=YEL, shadow=BLK, off=10, trk=2, x=None):
    x = W_ / 2 if x is None else x
    text(img, (x + off, y + off), t, f, shadow, trk, 'c'); text(img, (x, y), t, f, fill, trk, 'c', 3, BLK)

def fit_font(name, t, maxw, start):
    s = start
    while s > 20 and tw(t, F(name, s), 2) > maxw: s -= 4
    return F(name, s)

# ---------------------------------------------------------------- generated images
def make_poster():
    p = paper_texture(W_, H_, seed=3).convert('RGB')
    art = cover(crop('tia_shock'), 940, 1000, (0.55, 0.35))
    ht = halftone_duo(art, (150, 18, 24), (250, 196, 40), cell=10, gamma=0.9)
    m = Image.new('L', ht.size, 0); ImageDraw.Draw(m).rectangle([0, 0, ht.width, ht.height], fill=255)
    p.paste(ht, (70, 470))
    d = ImageDraw.Draw(p)
    d.rectangle([70, 470, 70 + 940, 470 + 1000], outline=BLK, width=10)
    text(p, (W_ / 2, 120), 'LA MONA KLINSA', F(BEBAS, 64), BLK, 10, 'c')
    text(p, (W_ / 2, 195), 'presenta', F(PLAY, 58), RED, 0, 'c')
    offset_title(p, 1300, 'LA TÍA', F(ANTON, 230), YEL, BLK, 12, 4)
    offset_title(p, 1520, 'CHISMOSA', F(ANTON, 200), YEL, BLK, 12, 4)
    d.rectangle([90, 300, W_ - 90, 306], fill=BLK); d.rectangle([90, 440, W_ - 90, 446], fill=BLK)
    text(p, (W_ / 2, 322), 'UNA HISTORIA DE NAVIDAD,', F(BEBAS, 54), BLK, 6, 'c')
    text(p, (W_ / 2, 376), 'MUGRE Y VENGANZA LIMPIA', F(BEBAS, 54), RED, 6, 'c')
    billing = 'LIMPIEZA A PRESIÓN · FACHADAS · ENTRADAS · PISOS · PATIOS'
    text(p, (W_ / 2, 1765), billing, F(OSW, 30), BLK, 2, 'c')
    text(p, (W_ / 2, 1812), 'BUCARAMANGA · DICIEMBRE', F(BEBAS, 46), BLK, 8, 'c')
    # wear: folds + edge darkening
    a = np.asarray(p).astype(np.float32)
    for x0 in (W_ // 2,):
        a[:, x0 - 2:x0 + 2] *= 0.82
    a[H_ // 2 - 2:H_ // 2 + 2] *= 0.85
    r = np.random.default_rng(9)
    for _ in range(60):
        x, y = r.integers(0, W_), r.integers(0, H_); s = r.integers(2, 7)
        a[max(0, y - s):y + s, max(0, x - s):x + s] *= r.uniform(0.75, 0.95)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def chapter_card(num, title_lines, tag):
    c = Image.new('RGB', (W_, H_), BLK)
    text(c, (W_ / 2, 640), f'CAPÍTULO {num}', F(BEBAS, 92), YEL, 16, 'c')
    d = ImageDraw.Draw(c); d.rectangle([340, 760, 740, 766], fill=YEL)
    y = 820
    for ln in title_lines:
        f = fit_font(ANTON, ln, 940, 200); text(c, (W_ / 2, y), ln, f, WHITE, 2, 'c'); y += int(f.size * 1.12)
    text(c, (W_ / 2, y + 40), tag, F(COUR, 40), (200, 200, 200), 0, 'c')
    return c

def stamp_layer(word, color=RED, size=150, angle=-10, seed=0):
    f = F(ANTON, size); w = int(tw(word, f, 6) + 120); h = int(size * 1.55)
    l = Image.new('L', (w, h), 0); d = ImageDraw.Draw(l)
    d.rounded_rectangle([10, 10, w - 10, h - 10], 24, outline=255, width=14)
    text(l, (w / 2, (h - size * 1.2) / 2), word, f, 255, 6, 'c')
    r = np.random.default_rng(seed)
    grit = (r.random((h, w)) > 0.025).astype(np.uint8) * 255
    grit = Image.fromarray(grit)
    l = ImageChops.multiply(l, grit)
    l = l.rotate(angle, expand=True, resample=Image.BICUBIC)
    rgba = Image.new('RGBA', l.size, color + (0,)); rgba.putalpha(l)
    pad = 30; out = Image.new('RGBA', (l.width + 2 * pad, l.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0); sh.paste(l.filter(ImageFilter.MaxFilter(9)), (pad, pad))
    shl = Image.new('RGBA', out.size, (0, 0, 0, 255)); shl.putalpha(sh.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .8)))
    out.alpha_composite(shl); out.alpha_composite(rgba, (pad, pad)); return out

def name_card(name, sub):
    """Freeze-frame character intro: big yellow name + typewriter descriptor + arrow."""
    l = Image.new('RGBA', (W_, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    f = fit_font(ANTON, name, 960, 170)
    text(l, (60 + 8, 120 + 8), name, f, BLK, 3); text(l, (60, 120), name, f, YEL, 3, 'l', 3, BLK)
    d.rectangle([60, 120 + f.size * 1.25, 60 + 620, 120 + f.size * 1.25 + 64], fill=BLK)
    text(l, (80, 128 + f.size * 1.25), sub, F(COURB, 38), WHITE)
    # arrow
    d.line([(760, 60), (900, 0 + 40), (980, -40 + 40)], fill=YEL, width=12)
    d.polygon([(700, 90), (790, 30), (770, 100)], fill=YEL)
    return l

def split3(names, labels):
    c = Image.new('RGB', (W_, H_), BLK)
    hh = (H_ - 40) // 3
    for i, n in enumerate(names):
        im = grade70(cover(crop(n), W_ - 40, hh - 20))
        c.paste(im, (20, 20 + i * (hh + 0) + 10 * i))
    return c

def end_card():
    bg = cover(crop('mona_hero'), W_, H_, (0.5, 0.2))
    bg = grade70(bg).filter(ImageFilter.GaussianBlur(5))
    bg = Image.fromarray((np.asarray(bg).astype(np.float32) * 0.33 + np.array(BLUE) * 0.4).clip(0, 255).astype(np.uint8))
    return bg

def phone_bar(scale=1.0):
    w, h = int(980 * scale), int(250 * scale)
    l = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    d.rounded_rectangle([0, 0, w - 1, h - 1], int(36 * scale), fill=YEL + (255,), outline=BLK, width=int(8 * scale))
    # whatsapp-like bubble icon (generic)
    cx, cy, r = int(120 * scale), h // 2, int(70 * scale)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(37, 170, 80), outline=BLK, width=int(5 * scale))
    d.polygon([(cx - r * 0.7, cy + r * 0.55), (cx - r * 1.05, cy + r * 1.05), (cx - r * 0.2, cy + r * 0.85)], fill=(37, 170, 80))
    d.rounded_rectangle([cx - r * 0.42, cy - r * 0.5, cx + r * 0.42, cy + r * 0.5], int(10 * scale), outline=WHITE, width=int(7 * scale))
    text(l, (int(230 * scale), int(28 * scale)), 'ESCRÍBENOS POR WHATSAPP', F(BEBAS, int(52 * scale)), BLK, 3)
    text(l, (int(226 * scale), int(78 * scale)), PHONE, F(ANTON, int(130 * scale)), BLK, 3)
    return l

LOGO = crop('logo').copy()
_lp = np.asarray(LOGO).astype(np.float32)
_blue = np.median(_lp[110:130, 20:60].reshape(-1, 3), 0)
ImageDraw.Draw(LOGO).rectangle([0, 0, 255, 92], fill=tuple(int(v) for v in _blue))
LOGO = LOGO.filter(ImageFilter.SMOOTH) if False else LOGO
_lm = np.asarray(LOGO).astype(np.float32)
POSTER_IMG = make_poster()
CH2 = chapter_card('DOS', ['TE TOCA', 'A TI'], '…y la tía ya confirmó asistencia.')
CH3 = chapter_card('TRES', ['LA VENGANZA', 'LIMPIA'], 'Nada que decir. Nada que criticar.')
NAME_TIA = name_card('LA TÍA CHISMOSA', 'Inspectora oficial de mugre.')
NAME_MONA = name_card('LA MONA KLINSA', 'Limpieza a presión. Bucaramanga.')
STAMPS = {w: stamp_layer(w, seed=i) for i, w in enumerate(['PROBLEMAS', 'LÍOS', 'MANCHITAS', 'MUGRE', 'PERFECTO'])}
PHONE_BAR = phone_bar()

# ---------------------------------------------------------------- footage
class Reader:
    def __init__(self, c):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', S + f'mw/g{c}.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE, bufsize=10 ** 8); self.idx = -1; self.last = None
    def get(self, i):
        while self.idx < i:
            b = self.p.stdout.read(W_ * H_ * 3)
            if len(b) < W_ * H_ * 3: return self.last
            self.last = np.frombuffer(b, np.uint8).reshape(H_, W_, 3); self.idx += 1
        return self.last
readers = {}
def footage(f):
    edl = D['edl']
    e = next((e for e in edl if e['dst0'] <= f < e['dst1']), None)
    if e is None:
        prev = [x for x in edl if x['dst1'] <= f]
        e = prev[-1] if prev else edl[0]
        src = e['src1'] - 1 if prev else e['src0']
    else: src = e['src0'] + f - e['dst0']
    c = e['clip']
    if c not in readers:
        for k in list(readers): readers[k].p.kill(); del readers[k]
        readers[c] = Reader(c)
    fr = Image.fromarray(readers[c].get(src))
    same = [x for x in edl if x['clip'] == c]
    if len(same) > 1 and same.index(e) % 2 == 1: fr = zoom(fr, 1.12, 0.5, 0.35)
    return fr
def zoom(im, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-3: return im
    w, h = im.size; cw, ch = int(w / z), int(h / z)
    x0 = int((w - cw) * cx); y0 = int((h - ch) * cy)
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)

# ---------------------------------------------------------------- scenes (seconds on final timeline)
g1, g2 = GAPS
SC = [
    ('poster', 1.9, 4.0),
    ('tia_intro', 10.15, 12.7),
    ('split_perfect', 13.1, 17.2),
    ('tia_shock', 20.25, 22.55),
    ('mugre', 22.55, g1[0]),
    ('chapter2', g1[0], g1[1]),
    ('versus', 29.2, 31.2),
    ('stamp_problemas', 32.7, 33.55), ('stamp_lios', 34.1, 34.6), ('stamp_manchitas', 34.6, 36.6),
    ('worker', 36.7, 38.15),
    ('mona_intro', 38.15, g2[0] + 0.4),
    ('chapter3', g2[0] + 0.4, g2[1]),
    ('dream_house', 43.0, 46.4),
    ('tia_wow', 46.4, 48.6),
]
EVENTS = [dict(type='type', t=0.25, end=1.6), dict(type='impact', t=1.9), dict(type='scratch', t=10.15), dict(type='click', t=10.75),
          dict(type='whoosh', t=13.1), dict(type='whoosh', t=20.25), dict(type='impact', t=22.6), dict(type='impact', t=g1[0] + 0.05),
          dict(type='whoosh', t=29.2), dict(type='impact', t=32.75), dict(type='impact', t=34.15), dict(type='impact', t=34.65),
          dict(type='whoosh', t=36.7), dict(type='scratch', t=38.15), dict(type='click', t=38.7), dict(type='impact', t=g2[0] + 0.45),
          dict(type='whoosh', t=43.0), dict(type='whoosh', t=46.4), dict(type='whoosh', t=49.2), dict(type='impact', t=ENDV / FPS + 0.05)]
if MODE == 'events':
    json.dump(EVENTS, open(S + 'mw/events.json', 'w')); print('events written'); sys.exit()

def crash(im, lt, z0=1.35, dur=0.22, cx=0.5, cy=0.5):
    return zoom(im, 1 + (z0 - 1) * (1 - ease(lt / dur)) + 0.03 * lt, cx, cy)

def scene(kind, lt, dur, base):
    if kind == 'poster':
        return crash(POSTER_IMG, lt, 1.25, 0.25)
    if kind == 'tia_intro':
        im = grade70(cover(crop('tia_glasses'), c=(0.6, 0.4)))
        frz = 0.55
        if lt < frz: return crash(im, lt, 1.5, 0.3, 0.6, 0.4)
        im = zoom(im, 1.0 + 0.03 * frz, 0.6, 0.4)
        a = np.asarray(im).astype(np.float32); g = a.mean(-1, keepdims=True)
        k = ease((lt - frz) / 0.15)
        a = a * (1 - k) + (g * np.array([1.1, 0.95, 0.7])) * k        # freeze → sepia
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')
        put(im, NAME_TIA, 0, 1080 + 40 * (1 - ease((lt - frz) / .25)), ease((lt - frz) / .2))
        return im.convert('RGB')
    if kind == 'split_perfect':
        c = Image.new('RGB', (W_, H_), BLK); hh = 600
        items = [('drive_clean', 'LA ENTRADA', 0.0), ('facade_clean', 'LA FACHADA', 1.7), ('house_after', 'TODO', 2.9)]
        for i, (n, lab, ts) in enumerate(items):
            k = ease((lt - ts) / 0.25)
            if k <= 0: continue
            im = grade70(cover(crop(n), W_ - 40, hh - 20)).convert('RGBA')
            x = 20 + int((W_) * (1 - k)) * (1 if i % 2 == 0 else -1)
            y = 30 + i * (hh + 20)
            c.paste(im, (x, y))
            lab_l = Image.new('RGBA', (W_, 120), (0, 0, 0, 0)); dd = ImageDraw.Draw(lab_l)
            wlab = tw(lab + '  ✓', F(ANTON, 76), 2) + 50
            dd.rectangle([40, 10, 40 + wlab, 110], fill=YEL)
            text(lab_l, (64, 14), lab, F(ANTON, 76), BLK, 2)
            ImageDraw.Draw(lab_l).line([(64 + tw(lab, F(ANTON, 76), 2) + 24, 66), (64 + tw(lab, F(ANTON, 76), 2) + 44, 92), (64 + tw(lab, F(ANTON, 76), 2) + 84, 30)], fill=BLK, width=12)
            c.paste(lab_l, (x, y + hh - 160), lab_l)
        if lt > 3.3:
            c = c.convert('RGBA'); st = STAMPS['PERFECTO']; put(c, st, (W_ - st.width) / 2, 1500 - st.height / 2 - 600, ease((lt - 3.3) / .12)); c = c.convert('RGB')
        return c
    if kind == 'tia_shock':
        return crash(grade70(cover(crop('tia_shock'), c=(0.55, 0.3))), lt, 1.3, 0.25, 0.55, 0.3)
    if kind == 'mugre':
        im = grade70(cover(crop('drive_dirty'), c=(0.35, 0.6)))
        z = 1 + 0.7 * ease(lt / 0.6); im = zoom(im, z, 0.35, 0.62).convert('RGBA')
        d = ImageDraw.Draw(im)
        if lt > 0.5:
            r = 260 + 30 * math.sin(lt * 12); cx, cy = W_ / 2, 820
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=16)
            d.line([(cx - r - 60, cy), (cx - r + 60, cy)], fill=RED, width=10); d.line([(cx + r - 60, cy), (cx + r + 60, cy)], fill=RED, width=10)
            st = STAMPS['MUGRE']; put(im, st, (W_ - st.width) / 2, 1120, ease((lt - 0.55) / .1))
        return im.convert('RGB')
    if kind == 'chapter2': return chapter_reveal(CH2, lt)
    if kind == 'chapter3': return chapter_reveal(CH3, lt)
    if kind == 'versus':
        c = Image.new('RGB', (W_, H_), BLK)
        top = zoom(base, 1.25, 0.5, 0.3).resize((W_, H_ // 2 - 6))
        top = top.crop((0, 0, W_, H_ // 2 - 6)) if False else ImageOps.fit(base, (W_, H_ // 2 - 6), Image.BILINEAR, centering=(0.5, 0.3))
        bot = grade70(cover(crop('facade_dirty'), W_, H_ // 2 - 6, (0.8, 0.5)))
        k = ease(lt / 0.25)
        c.paste(top, (int(-W_ * (1 - k)), 0)); c.paste(bot, (int(W_ * (1 - k)), H_ // 2 + 6))
        d = ImageDraw.Draw(c); d.rectangle([0, H_ // 2 - 6, W_, H_ // 2 + 6], fill=YEL)
        vs = Image.new('RGBA', (240, 240), (0, 0, 0, 0)); dv = ImageDraw.Draw(vs)
        dv.ellipse([0, 0, 239, 239], fill=BLK, outline=YEL, width=10); text(vs, (120, 40), 'VS', F(ANTON, 130), YEL, 2, 'c')
        c = c.convert('RGBA'); put(c, vs, W_ / 2 - 120, H_ / 2 - 120, ease((lt - 0.2) / .15))
        tg = Image.new('RGBA', (W_, 120), (0, 0, 0, 0)); text(tg, (50, 10), 'TÚ', F(ANTON, 100), YEL, 3, 'l', 4, BLK)
        put(c, tg, 0, 60, k)
        tg2 = Image.new('RGBA', (W_, 120), (0, 0, 0, 0)); text(tg2, (W_ - 50, 10), 'LA TÍA', F(ANTON, 100), YEL, 3, 'r', 4, BLK)
        put(c, tg2, 0, H_ // 2 + 40, k)
        return c.convert('RGB')
    if kind.startswith('stamp_'):
        word = kind.split('_')[1].upper().replace('LIOS', 'LÍOS')
        src = {'PROBLEMAS': 'wall_before', 'LÍOS': 'house_before', 'MANCHITAS': 'facade_dirty'}[word]
        cc = {'PROBLEMAS': (0.7, 0.5), 'LÍOS': (0.4, 0.5), 'MANCHITAS': (0.25, 0.5)}[word]
        im = crash(grade70(cover(crop(src), c=cc)), lt, 1.3, 0.18).convert('RGBA')
        st = STAMPS[word]; s = 1.6 - 0.6 * ease(lt / 0.12); st2 = st.resize((int(st.width * s), int(st.height * s)))
        put(im, st2, (W_ - st2.width) / 2, 820 - st2.height / 2, ease(lt / 0.08))
        return im.convert('RGB')
    if kind == 'worker':
        return crash(grade70(cover(crop('worker_drive'), c=(0.45, 0.5))), lt, 1.4, 0.25)
    if kind == 'mona_intro':
        im = grade70(cover(crop('van_mona'), c=(0.5, 0.3)))
        frz = 0.5
        if lt < frz: return crash(im, lt, 1.5, 0.3, 0.5, 0.3)
        im = zoom(im, 1 + 0.03 * frz, 0.5, 0.3).convert('RGBA')
        put(im, NAME_MONA, 0, 1080 + 40 * (1 - ease((lt - frz) / .25)), ease((lt - frz) / .2))
        return im.convert('RGB')
    if kind == 'dream_house':
        im = grade70(cover(crop('house_after'), c=(0.5, 0.5)))
        im = zoom(im, 1.0 + 0.06 * lt / dur).convert('RGBA')
        l = Image.new('RGBA', (W_, 400), (0, 0, 0, 0))
        text(l, (W_ / 2, 20), 'LA CASA DE LOS SUEÑOS', F(BEBAS, 84), YEL, 6, 'c', 4, BLK)
        text(l, (W_ / 2, 120), 'de la tía chismosa', F(PLAY, 70), WHITE, 0, 'c', 3, BLK)
        put(im, l, 0, 260, ease((lt - 0.2) / .3))
        return im.convert('RGB')
    if kind == 'tia_wow':
        im = crash(grade70(cover(crop('facade_clean'), c=(0.85, 0.5))), lt, 1.3, 0.22, 0.85, 0.5).convert('RGBA')
        l = Image.new('RGBA', (W_, 300), (0, 0, 0, 0)); dd = ImageDraw.Draw(l)
        dd.rectangle([60, 40, 1020, 230], fill=BLK)
        text(l, (W_ / 2, 62), 'SIN NADA QUE DECIR.', F(ANTON, 112), YEL, 3, 'c')
        put(im, l, 0, 240, ease((lt - 0.25) / .2))
        return im.convert('RGB')
    return base

def chapter_reveal(card, lt):
    k = ease(lt / 0.2)
    im = card if k >= 1 else Image.blend(Image.new('RGB', (W_, H_), BLK), card, k)
    return im

def put(cv, l, x, y, a=1.0):
    if a <= 0.003: return
    if a < 1: l = l.copy(); l.putalpha(l.getchannel('A').point(lambda v: int(v * a)))
    x, y = int(x), int(y)
    if x < 0 or y < 0: l = l.crop((max(0, -x), max(0, -y), l.width, l.height)); x, y = max(x, 0), max(y, 0)
    cv.alpha_composite(l, (x, y))

# ---------------------------------------------------------------- subtitles (high contrast, condensed sans)
words = [dict(w) for w in D['words']]
phr, cur = [], []
for i, w in enumerate(words):
    cur.append(w); nx = words[i + 1] if i + 1 < len(words) else None
    if w['w'][-1] in '.,?' or nx is None or nx['s'] - w['e'] > 0.45 or nx['clip'] != w['clip']: phr.append(cur); cur = []
def Lc(ws): return len(' '.join(x['w'] for x in ws))
cues = []
for ph in phr:
    n = max(1, -(-Lc(ph) // 26)); tgt = Lc(ph) / n; cur = []
    for w in ph:
        if cur and Lc(cur + [w]) > tgt + 5 and Lc(ph[ph.index(w):]) > 4: cues.append(cur); cur = []
        cur.append(w)
    if cur: cues.append(cur)
for k, c in enumerate(cues):
    e = (cues[k + 1][0]['s'] - 0.06) if k + 1 < len(cues) else c[-1]['e'] + 0.4
    cues[k] = dict(words=c, s=c[0]['s'] - 0.06, e=min(e, c[-1]['e'] + 0.8))
SUBF = F(OSW, 66)
def wrap(ws):
    if SUBF.getlength(' '.join(w['w'] for w in ws).upper()) < 900: return [ws]
    k = min(range(1, len(ws)), key=lambda k: max(SUBF.getlength(' '.join(w['w'] for w in ws[:k]).upper()), SUBF.getlength(' '.join(w['w'] for w in ws[k:]).upper())))
    return [ws[:k], ws[k:]]
subc = {}
def subtitle(ci, act):
    if (ci, act) in subc: return subc[(ci, act)]
    lines = wrap(cues[ci]['words']); lh = 90
    l = Image.new('RGBA', (W_, lh * len(lines) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(l); idx = 0
    for li, ln in enumerate(lines):
        t = ' '.join(w['w'] for w in ln).upper(); x = (W_ - SUBF.getlength(t)) / 2; y = 10 + li * lh
        for w in ln:
            u = w['w'].upper()
            d.text((x, y), u, font=SUBF, fill=YEL if idx == act else WHITE, stroke_width=7, stroke_fill=BLK)
            x += SUBF.getlength(u + ' '); idx += 1
    subc[(ci, act)] = l; return l

# ---------------------------------------------------------------- film look
rng = np.random.default_rng(4)
GRAIN = [rng.normal(0, 9, (H_ // 2, W_ // 2, 1)).astype(np.float32) for _ in range(8)]
def film(img, f):
    a = np.asarray(img).astype(np.float32)
    r = np.random.default_rng(f)
    a *= 1 + r.normal(0, 0.012)                                     # flicker
    g = GRAIN[f % 8]; a += np.repeat(np.repeat(g, 2, 0), 2, 1)
    if r.random() < 0.18:                                           # scratch
        x = r.integers(30, W_ - 30); a[:, x:x + 2] = a[:, x:x + 2] * 0.5 + 120
    for _ in range(r.integers(0, 4)):                               # dust
        x, y, s = r.integers(0, W_), r.integers(0, H_), r.integers(2, 6)
        a[max(0, y - s):y + s, max(0, x - s):x + s] = 20 if r.random() < 0.6 else 230
    dx, dy = r.integers(-2, 3), r.integers(-2, 3)                   # gate weave
    a = np.roll(a, (dy, dx), (0, 1))
    return np.clip(a, 0, 255).astype(np.uint8)

def cold_open(t):
    c = Image.new('RGB', (W_, H_), BLK)
    s1 = 'Bucaramanga, Colombia.'; s2 = 'Diciembre.'
    n1 = int(max(0, (t - 0.25)) / 0.055); n2 = int(max(0, (t - 1.35)) / 0.07)
    text(c, (W_ / 2 - tw(s1, F(COURB, 72)) / 2, 840), s1[:n1] + ('_' if int(t * 4) % 2 and n1 < len(s1) else ''), F(COURB, 72), WHITE)
    if t > 1.35: text(c, (W_ / 2 - tw(s2, F(COURB, 72)) / 2, 950), s2[:n2], F(COURB, 72), YEL)
    return c

def make_frame(f):
    t = f / FPS
    if t < 1.9: img = cold_open(t)
    else:
        base = footage(f) if INTRO / FPS - 0.01 <= t <= ENDV / FPS + 0.5 else None
        img = base
        for kind, t0, t1 in SC:
            if t0 <= t < t1: img = scene(kind, t - t0, t1 - t0, base); break
        if img is None: img = Image.new('RGB', (W_, H_), BLK)
        cv = img.convert('RGBA')
        tt = t
        # chapter one overlay at the start of the voice
        if INTRO / FPS <= tt < INTRO / FPS + 2.6:
            l = Image.new('RGBA', (W_, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(l)
            d.rectangle([0, 30, W_, 230], fill=(0, 0, 0, 200))
            text(l, (W_ / 2, 44), 'CAPÍTULO UNO', F(BEBAS, 64), YEL, 12, 'c')
            text(l, (W_ / 2, 108), 'LA FIESTA', F(ANTON, 100), WHITE, 3, 'c')
            a = ease((tt - INTRO / FPS) / .25) * (1 - ease((tt - INTRO / FPS - 2.3) / .3))
            put(cv, l, 0, 180, a)
        # phone call-to-action over the last lines
        if 49.2 <= tt < ENDV / FPS:
            k = ease((tt - 49.2) / .3); s = 1.3 - 0.3 * k
            pb = PHONE_BAR.resize((int(PHONE_BAR.width * s), int(PHONE_BAR.height * s)))
            put(cv, pb, (W_ - pb.width) / 2, 300, k)
        # subtitles during voice
        if INTRO / FPS <= tt < ENDV / FPS:
            for ci, c in enumerate(cues):
                if c['s'] <= tt < c['e']:
                    act = max([k for k, w in enumerate(c['words']) if w['s'] - 0.04 <= tt], default=-1)
                    s_ = subtitle(ci, act); cv.alpha_composite(s_, (0, 1520 - s_.height // 2)); break
        # end card
        if tt >= ENDV / FPS:
            lt = tt - ENDV / FPS
            ec = END_BG.convert('RGBA')
            ec = zoom(ec, 1.0 + 0.03 * lt)
            lg = LOGO_L; s = 1.25 - 0.25 * ease(lt / .3)
            lg2 = lg.resize((int(lg.width * s), int(lg.height * s)))
            put(ec, lg2, (W_ - lg2.width) / 2, 240 - (lg2.height - lg.height) / 2, ease(lt / .2))
            l = Image.new('RGBA', (W_, 300), (0, 0, 0, 0))
            text(l, (W_ / 2, 0), 'LAVADO A PRESIÓN · SOFT WASHING', F(BEBAS, 60), WHITE, 4, 'c', 3, BLK)
            text(l, (W_ / 2, 74), 'FACHADAS · ENTRADAS · PISOS · PATIOS · TECHOS', F(BEBAS, 46), YEL, 3, 'c', 3, BLK)
            put(ec, l, 0, 880, ease((lt - 0.4) / .3))
            pb = PHONE_BAR; put(ec, pb, (W_ - pb.width) / 2, 1100 + 60 * (1 - ease((lt - 0.7) / .3)), ease((lt - 0.7) / .3))
            l2 = Image.new('RGBA', (W_, 200), (0, 0, 0, 0))
            text(l2, (W_ / 2, 0), 'Cotiza enviando una foto por WhatsApp', F(COURB, 44), WHITE, 0, 'c', 3, BLK)
            text(l2, (W_ / 2, 70), 'BUCARAMANGA · COLOMBIA', F(BEBAS, 62), WHITE, 8, 'c', 3, BLK)
            put(ec, l2, 0, 1400, ease((lt - 1.0) / .3))
            if lt > 4.8:
                k = ease((lt - 4.8) / .4)
                fin = Image.new('RGBA', (W_, H_), (0, 0, 0, int(235 * k)))
                text(fin, (W_ / 2, 820), 'FIN', F(ANTON, 260), YEL + (int(255 * k),), 10, 'c')
                text(fin, (W_ / 2, 1110), '…de la mugre.', F(PLAY, 80), WHITE + (int(255 * k),), 0, 'c')
                ec.alpha_composite(fin)
            cv = ec
        img = cv.convert('RGB')
    return film(img, f)

END_BG = end_card()
LOGO_L = LOGO.convert('RGBA').resize((int(LOGO.width * 900 / LOGO.width), int(LOGO.height * 900 / LOGO.width)), Image.LANCZOS)
_m = Image.new('L', LOGO_L.size, 0); ImageDraw.Draw(_m).rounded_rectangle([0, 0, LOGO_L.width - 1, LOGO_L.height - 1], 40, fill=255)
LOGO_L.putalpha(_m)

if MODE == 'preview':
    for f in PREVIEW: Image.fromarray(make_frame(f)).save(S + f'look/k{f:05d}.jpg', quality=85)
    sys.exit()
if MODE == 'stills':
    POSTER_IMG.save(S + 'look/gen_poster.jpg', quality=92); CH2.save(S + 'look/gen_ch2.jpg'); sys.exit()
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(FPS), '-i', '-',
                        '-i', S + 'mw/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest',
                        S + 'out/La_Mona_Klinsa_La_Tia_Chismosa.mp4'], stdin=subprocess.PIPE)
for f in range(TOTAL):
    enc.stdin.write(make_frame(f).tobytes())
    if f % 150 == 0: print(f, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait()
def ts(x):
    ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
with open(S + 'out/La_Mona_Klinsa_La_Tia_Chismosa.srt', 'w') as fh:
    for k, c in enumerate(cues):
        fh.write(f"{k + 1}\n{ts(c['s'])} --> {ts(c['e'])}\n" + '\n'.join(' '.join(w['w'] for w in l) for l in wrap(c['words'])) + '\n\n')
print('done')
