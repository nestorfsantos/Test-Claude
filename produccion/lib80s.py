"""Motor de producción: reels verticales estilo Tarantino x VHS 80s + animatronic stop-motion.
Todo se dibuja con PIL/numpy y se codifica con ffmpeg.
"""
import math, subprocess, wave, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, SR = 1080, 1920, 30, 48000
ROOT = '/home/user/prod/'
FONTS, WORK, MEDIA = ROOT + 'fonts/', ROOT + 'work/', '/home/user/tian_media/'
VOICES = ROOT + 'voices/'
ANTON, VT, MONO, BEBAS = 'Anton-Regular.ttf', 'VT323-Regular.ttf', 'Monoton-Regular.ttf', 'BebasNeue-Regular.ttf'
YEL, PINK, WHITE, BLACK = (255, 212, 0), (255, 46, 150), (255, 255, 255), (0, 0, 0)
CREAM = (244, 236, 216)

VID = {
    'V1': MEDIA + 'copy_2051A27E-6DE1-450E-A1FF-6A625AF67803.mov',
    'V2': MEDIA + 'copy_2F3C99CC-1609-4AFB-966F-5DA124089463.mov',
    'V3': MEDIA + 'copy_98CA8697-8D76-4A5B-9EEA-AC81203920D7.mov',
    'V4': MEDIA + 'copy_99448418-BF5F-4A2F-8A78-20AA9C57E62C.mov',
    'V5': MEDIA + 'copy_E55A17D0-B313-4BCF-9BBD-24EE3C39BB9E.mov',
    'V6': MEDIA + 'copy_EEB928ED-75C2-4364-914D-BFAE9AFF7ABE.mov',
}

_fc = {}
def font(n, s):
    s = max(8, int(s)); k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTS + n, s)
    return _fc[k]

def rng(*seed): return np.random.default_rng(abs(hash(seed)) % (2 ** 32))

# ======================= image FX =======================
_xx = np.linspace(-1, 1, W)[None, :]; _yy = np.linspace(-1, 1, H)[:, None]
VIG = (1 - 0.38 * np.clip((_xx ** 2 + _yy ** 2) / 1.7, 0, 1) ** 1.4)[..., None].astype(np.float32)
SCAN = np.where((np.arange(H)[:, None] // 3) % 2 == 0, 0.9, 1.0).astype(np.float32)[..., None]

def grade(img, sat=1.18, tint=None):
    x = img.astype(np.float32) / 255
    x = np.clip(0.5 + (x - 0.5) * 1.12, 0, 1) ** 1.06
    L = (0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2])[..., None]
    x = x + np.array([-0.035, 0.015, 0.05], np.float32) * (1 - L) ** 2 + np.array([0.06, 0.015, -0.06], np.float32) * L ** 2
    x = L + (x - L) * sat
    if tint is not None: x = x * np.array(tint, np.float32)
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)

def vhs(img, i, amount=1.0):
    r = np.random.default_rng(500 + i)
    x = np.asarray(Image.fromarray(img).resize((W // 2, H // 2), Image.BILINEAR).resize((W, H), Image.BILINEAR)).astype(np.float32)
    out = x.copy(); sh = int(6 * amount)
    out[..., 0] = np.roll(x[..., 0], sh, axis=1); out[..., 2] = np.roll(x[..., 2], -sh, axis=1)
    if r.random() < 0.3 * amount:
        y0 = int(r.integers(250, H - 300)); hg = int(r.integers(18, 70)); s = int(r.integers(-30, 30))
        out[y0:y0 + hg] = np.roll(out[y0:y0 + hg], s, axis=1) + 22
    yb = H - 130 + int(r.integers(-10, 10))
    out[yb:yb + 14] += r.normal(0, 70, (14, W, 1)).astype(np.float32)
    out = out * SCAN * VIG
    out += r.normal(0, 9, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    return np.clip(out, 0, 255).astype(np.uint8)

def film(img, i, strength=1.0):
    r = np.random.default_rng(1000 + i)
    x = img.astype(np.float32) * (1 + r.uniform(-0.04, 0.04) * strength)
    x += r.normal(0, 13 * strength, (H // 3, W // 3, 1)).astype(np.float32).repeat(3, 0).repeat(3, 1)
    x *= VIG
    im = Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(int(r.integers(2, 8))):
        cx, cy = int(r.integers(0, W)), int(r.integers(0, H)); rr = int(r.integers(2, 8)); c = int(r.choice([12, 240]))
        d.ellipse([cx - rr, cy - rr // 2, cx + rr, cy + rr // 2], fill=(c, c, c))
    if r.random() < 0.35:
        sx = int(r.integers(60, W - 60)); y0 = int(r.integers(0, H // 2))
        d.line([sx, y0, sx + int(r.integers(-6, 6)), y0 + int(r.integers(300, H))], fill=(225, 220, 205), width=2)
    return np.asarray(im)

def zoom(img, s, cx=0.5, cy=0.5):
    if abs(s - 1) < 0.002: return img
    cw, ch = W / s, H / s
    x0 = min(max(cx * W - cw / 2, 0), W - cw); y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return np.asarray(Image.fromarray(img).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))

def shake(img, r, amt):
    dx, dy = int(r.integers(-amt, amt + 1)), int(r.integers(-amt, amt + 1))
    return np.roll(np.roll(img, dy, 0), dx, 1)

def flash(img, a, col=255):
    return np.clip(img.astype(np.float32) * (1 - a) + col * a, 0, 255).astype(np.uint8)

def comp(base, layer):
    b = Image.fromarray(base).convert('RGBA'); b.alpha_composite(layer); return np.asarray(b.convert('RGB'))

def new_layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))

# ======================= text =======================
def pop(t, t0, dur=0.1, k=0.2):
    if t < t0: return None
    return 1 + k * max(0.0, 1 - (t - t0) / dur)

def text(layer, xy, s, fnt, fill=WHITE, stroke=0, sfill=BLACK, anchor='mm'):
    ImageDraw.Draw(layer).text(xy, s, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=sfill, anchor=anchor)

def fit_font(name, s, size, maxw):
    f = font(name, size)
    while f.getlength(s) > maxw and size > 20:
        size -= 4; f = font(name, size)
    return f

def glow_text(layer, xy, s, fnt, fill, glow, radius=18, stroke=0, sfill=BLACK, anchor='mm'):
    g = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).text(xy, s, font=fnt, fill=glow + (255,), anchor=anchor, stroke_width=stroke + 6, stroke_fill=glow + (255,))
    g = g.filter(ImageFilter.GaussianBlur(radius)); layer.alpha_composite(g); layer.alpha_composite(g)
    ImageDraw.Draw(layer).text(xy, s, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def bubble(layer, lines, center, tail, size=74, maxw=760, fill=WHITE):
    """comic speech bubble (paper look)"""
    d = ImageDraw.Draw(layer)
    fs = [fit_font(BEBAS, ln, size, maxw) for ln in lines]
    lh = [f.size * 1.02 for f in fs]
    bw = max(f.getlength(ln) for f, ln in zip(fs, lines)) + 90; bh = sum(lh) + 70
    cx, cy = center; x0, y0, x1, y1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
    tx, ty = tail
    base = (min(max(tx, x0 + 60), x1 - 60), y1 if ty > cy else y0)
    d.polygon([(base[0] - 34, base[1]), (base[0] + 34, base[1]), (tx, ty)], fill=fill, outline=BLACK)
    d.rounded_rectangle([x0, y0, x1, y1], radius=46, fill=fill, outline=BLACK, width=7)
    d.polygon([(base[0] - 30, base[1] + (-6 if ty > cy else 6)), (base[0] + 30, base[1] + (-6 if ty > cy else 6)), (tx, ty)], fill=fill)
    d.line([(base[0] - 34, base[1]), (tx, ty), (base[0] + 34, base[1])], fill=BLACK, width=7)
    y = y0 + 35
    for f, ln, h in zip(fs, lines, lh):
        d.text((cx, y + h / 2), ln, font=f, fill=BLACK, anchor='mm'); y += h

def chrome_text(txt, fnt):
    bbox = fnt.getbbox(txt); tw, th = bbox[2] - bbox[0] + 60, bbox[3] - bbox[1] + 60
    mask = Image.new('L', (tw, th), 0); ImageDraw.Draw(mask).text((30 - bbox[0], 30 - bbox[1]), txt, font=fnt, fill=255)
    y = np.linspace(0, 1, th)[:, None]
    def lerp(a, b, u): return np.array(a, float) + (np.array(b, float) - np.array(a, float)) * u[..., None]
    g = np.where((y < 0.52)[..., None], lerp((230, 246, 255), (70, 150, 220), np.clip(y / 0.52, 0, 1)),
        np.where((y < 0.56)[..., None], np.array([255, 255, 255.]),
        np.where((y < 0.75)[..., None], lerp((60, 25, 10), (235, 150, 60), np.clip((y - 0.56) / 0.19, 0, 1)),
                 lerp((235, 150, 60), (255, 225, 160), np.clip((y - 0.75) / 0.25, 0, 1)))))
    face = Image.fromarray(np.broadcast_to(g, (th, tw, 3)).astype(np.uint8)).convert('RGBA'); face.putalpha(mask)
    outline = Image.new('RGBA', (tw, th), (40, 0, 60, 255)); outline.putalpha(mask.filter(ImageFilter.MaxFilter(9)))
    glow = Image.new('RGBA', (tw, th), PINK + (255,)); glow.putalpha(mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(20)))
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    for l in (glow, glow, outline, face): out.alpha_composite(l)
    return out

def drip_text(layer, xy, s, fnt, col=(200, 10, 20), seed=1):
    """B-movie horror title with drips"""
    r = np.random.default_rng(seed); d = ImageDraw.Draw(layer)
    d.text(xy, s, font=fnt, fill=col + (255,), anchor='mm', stroke_width=4, stroke_fill=(40, 0, 0, 255))
    bb = d.textbbox(xy, s, font=fnt, anchor='mm')
    for _ in range(int((bb[2] - bb[0]) / 38)):
        x = int(r.integers(bb[0] + 10, bb[2] - 10)); L = int(r.integers(20, 110)); w = int(r.integers(6, 14))
        d.line([x, bb[3] - 12, x, bb[3] + L], fill=col + (255,), width=w)
        d.ellipse([x - w * 0.8, bb[3] + L - w * 0.6, x + w * 0.8, bb[3] + L + w], fill=col + (255,))

# ======================= paper helpers =======================
def paperize(sprite, border=12, shadow=True):
    """add cream cut-paper border + returns (sprite_with_border, shadow_alpha)"""
    M = border + 14
    full = Image.new('RGBA', (sprite.width + 2 * M, sprite.height + 2 * M), (0, 0, 0, 0)); full.alpha_composite(sprite, (M, M))
    a = full.split()[3]
    q = 4; small = a.resize((max(1, full.width // q), max(1, full.height // q)), Image.BILINEAR)
    k = max(3, (border // q) * 2 + 1)
    border_m = small.filter(ImageFilter.MaxFilter(k)).resize(full.size, Image.BILINEAR).point(lambda v: 255 if v > 60 else 0)
    cream = Image.new('RGBA', full.size, CREAM + (255,)); cream.putalpha(border_m)
    out = Image.new('RGBA', full.size, (0, 0, 0, 0)); out.alpha_composite(cream); out.alpha_composite(full)
    sh = small.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(4)).resize(full.size, Image.BILINEAR).point(lambda v: int(v * 0.6))
    return out, sh, M

def paste_paper(frame, spr, x, y, shadow=None, off=(22, 26)):
    if shadow is not None:
        s = Image.new('RGBA', spr.size, (0, 0, 0, 255)); s.putalpha(shadow); frame.alpha_composite(s, (int(x + off[0]), int(y + off[1])))
    frame.alpha_composite(spr, (int(x), int(y)))

def safe_paste(frame, spr, x, y):
    x, y = int(x), int(y)
    l, t = max(0, -x), max(0, -y)
    r, b = min(spr.width, W - x), min(spr.height, H - y)
    if r > l and b > t: frame.alpha_composite(spr.crop((l, t, r, b)), (x + l, y + t))

# ======================= sets (cardboard dioramas) =======================
HOR = 1200
def _sky(SW, SH, c0, c1, c2, hor):
    y = np.arange(SH)[:, None, None].astype(np.float32); u = np.clip(y / hor, 0, 1)
    c0, c1, c2 = [np.array(c, np.float32) for c in (c0, c1, c2)]
    sky = np.where(u < 0.6, c0 + (c1 - c0) * (u / 0.6), c1 + (c2 - c1) * ((u - 0.6) / 0.4))
    return Image.fromarray(np.broadcast_to(sky, (SH, SW, 3)).astype(np.uint8))

def _stars(d, r, SW, n=45, ymax=760):
    for _ in range(n):
        sx, sy = int(r.integers(20, SW - 20)), int(r.integers(20, ymax)); s = int(r.integers(5, 14))
        d.polygon([(sx, sy - s), (sx + s // 3, sy - s // 3), (sx + s, sy), (sx + s // 3, sy + s // 3), (sx, sy + s), (sx - s // 3, sy + s // 3), (sx - s, sy), (sx - s // 3, sy - s // 3)], fill=(225, 225, 235))

def _sun(img, cx, cy, R, top=(255, 235, 90), bot=(255, 65, 160)):
    sun = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    for k in range(2 * R):
        yy = cy - R + k; v = k / (2 * R); half = int(math.sqrt(max(0, R * R - (yy - cy) ** 2)))
        col = tuple(int(top[j] + (bot[j] - top[j]) * v) for j in range(3)) + (255,)
        gap = yy > cy - 60 and ((yy - (cy - 60)) % 46) < 8 + (yy - cy + 60) // 22
        if not gap: sd.line([cx - half, yy, cx + half, yy], fill=col)
    img.paste(sun, (0, 0), sun)

def _skyline(d, r, SW, base, col=(26, 9, 50), lit=0.45):
    x = 0
    while x < SW:
        bw = int(r.integers(90, 200)); bh = int(r.integers(160, 470)); top = base - bh
        d.rectangle([x, top, x + bw, base], fill=col, outline=CREAM, width=5)
        for wy in range(top + 25, base - 20, 42):
            for wx in range(x + 18, x + bw - 25, 36):
                if r.random() < lit: d.rectangle([wx, wy, wx + 14, wy + 20], fill=(255, 220, 90))
        x += bw - int(r.integers(0, 20))

def build_set(kind='city', M=40):
    r = np.random.default_rng(42); SW, SH = W + 2 * M, H + 2 * M; hor = HOR + M
    if kind in ('city', 'end', 'rooftop', 'night'):
        pal = {'city': ((18, 4, 42), (110, 18, 110), (255, 70, 140)), 'end': ((18, 4, 42), (110, 18, 110), (255, 70, 140)),
               'rooftop': ((40, 20, 90), (230, 90, 90), (255, 190, 90)), 'night': ((4, 2, 16), (30, 10, 60), (90, 20, 90))}[kind]
        img = _sky(SW, SH, *pal, hor); d = ImageDraw.Draw(img)
        _stars(d, r, SW, 45 if kind != 'rooftop' else 10)
        if kind != 'night': _sun(img, SW // 2, hor - 150, 330, *(((255, 240, 150), (255, 120, 60)) if kind == 'rooftop' else ((255, 235, 90), (255, 65, 160))))
        else:
            d.ellipse([SW - 300, 180, SW - 140, 340], fill=(235, 235, 210)); d.ellipse([SW - 270, 170, SW - 120, 320], fill=pal[0])
        d = ImageDraw.Draw(img)
        if kind in ('city', 'night'): _skyline(d, r, SW, hor, lit=0.45 if kind == 'city' else 0.25)
        if kind == 'rooftop':
            _skyline(d, r, SW, hor, col=(60, 25, 70), lit=0.1)
        d.rectangle([0, hor, SW, SH], fill=(14, 0, 30) if kind != 'rooftop' else (45, 30, 50))
        d.line([0, hor, SW, hor], fill=CREAM, width=6)
        if kind == 'rooftop':   # roof ledge
            d.rectangle([0, hor + 60, SW, hor + 120], fill=(90, 70, 80), outline=CREAM, width=5)
    elif kind == 'garage':
        img = Image.new('RGB', (SW, SH), (38, 22, 30)); d = ImageDraw.Draw(img)
        for row, y in enumerate(range(0, hor, 60)):   # cardboard bricks
            off = 0 if row % 2 == 0 else 70
            for x in range(-off, SW, 140):
                c = int(r.integers(70, 95)); d.rectangle([x + 4, y + 4, x + 136, y + 56], fill=(c, c // 2 + 5, c // 2 - 5))
        d.rectangle([140, 380, 560, 420], fill=(90, 60, 40), outline=CREAM, width=4)       # shelf
        for k, x in enumerate(range(170, 540, 70)):
            d.rectangle([x, 300 - (k % 3) * 20, x + 50, 380], fill=[(180, 40, 40), (40, 120, 180), (200, 170, 40)][k % 3], outline=CREAM, width=3)
        d.line([SW // 2, 0, SW // 2, 220], fill=(20, 20, 20), width=4)                      # bulb
        d.ellipse([SW // 2 - 30, 210, SW // 2 + 30, 280], fill=(255, 240, 170))
        d.rectangle([0, hor, SW, SH], fill=(55, 50, 58)); d.line([0, hor, SW, hor], fill=CREAM, width=6)
        for x in range(-400, SW + 400, 120): d.line([SW // 2 + (x - SW // 2) * 0.3, hor, x, SH], fill=(70, 65, 75), width=3)
    elif kind == 'teleshop':
        img = _sky(SW, SH, (40, 0, 80), (200, 20, 160), (255, 140, 60), SH); d = ImageDraw.Draw(img)
        cx, cy = SW // 2, 900
        for a in range(0, 360, 12):
            ang = math.radians(a); d.line([cx, cy, cx + math.cos(ang) * 2000, cy + math.sin(ang) * 2000], fill=(255, 120, 230) if a % 24 == 0 else (120, 220, 255), width=6)
        d.ellipse([cx - 330, cy - 330, cx + 330, cy + 330], fill=(30, 0, 60), outline=CREAM, width=8)
        d.rectangle([0, 1500 + M, SW, SH], fill=(20, 0, 40)); d.line([0, 1500 + M, SW, 1500 + M], fill=CREAM, width=6)
    elif kind == 'apartment':
        img = Image.new('RGB', (SW, SH), (40, 30, 60)); d = ImageDraw.Draw(img)
        for x in range(0, SW, 90): d.rectangle([x, 0, x + 44, hor], fill=(46, 34, 68))      # wallpaper stripes
        win = Image.new('RGB', (520, 620)); wi = _sky(520, 620, (5, 2, 20), (40, 10, 70), (120, 30, 110), 620); win.paste(wi)
        wd = ImageDraw.Draw(win); _skyline(wd, r, 520, 620, lit=0.35)
        img.paste(win, (SW // 2 - 260, 230)); d = ImageDraw.Draw(img)
        d.rectangle([SW // 2 - 270, 220, SW // 2 + 270, 860], outline=CREAM, width=14)
        d.line([SW // 2, 220, SW // 2, 860], fill=CREAM, width=10); d.line([SW // 2 - 270, 540, SW // 2 + 270, 540], fill=CREAM, width=10)
        d.rectangle([0, hor, SW, SH], fill=(60, 35, 30)); d.line([0, hor, SW, hor], fill=CREAM, width=6)
    # cardboard texture
    a = np.asarray(img).astype(np.float32)
    tex = np.asarray(Image.fromarray((r.random((SH // 6, SW // 6)) * 255).astype(np.uint8)).resize((SW, SH), Image.BICUBIC)).astype(np.float32) / 255
    a *= (0.92 + 0.12 * tex)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), M

def draw_grid(img, phase=0.0, hor=HOR, col=PINK):
    d = ImageDraw.Draw(img); SW, SH = img.size; vx = SW // 2
    for k in range(-14, 15): d.line([vx + k * 30, hor, vx + k * 260, SH], fill=col, width=3)
    for j in range(12):
        z = (j + phase) / 12; d.line([0, hor + (SH - hor) * z ** 2.2, SW, hor + (SH - hor) * z ** 2.2], fill=col, width=3)

# ======================= puppets =======================
class Puppet:
    """Cut-paper animatronic built from a studio photo."""
    CFG = {   # in cutout pixel coords (cut images are half-res photos)
        'foto4': dict(file='cut_Tian_Foto_4.png', head=((468, 330), (178, 268)), pivot=(468, 600), jaw=((463, 472), (142, 115)),
                      jaw_top=446, jaw_x=(375, 553), eye=(530, 318), eye2=(410, 314), cap=(468, 70), hand=(300, 600), hand_box=(100, 560, 470, 900)),
        'foto5': dict(file='cut_Tian_Foto_5.png', head=((465, 250), (165, 245)), pivot=(465, 470), jaw=None, cap=(465, 40)),
        'foto1b': dict(file='cut_Tian_Foto_1b.png', head=((520, 230), (160, 235)), pivot=(520, 440), jaw=None, cap=(520, 40)),
    }
    def __init__(self, pose='foto4', scale=0.8, gray=False, fanny=False, robot=False, tie=False, sunglasses=False):
        c = self.CFG[pose]; self.c = c; S = scale; self.S = S
        cut = Image.open(WORK + c['file']).convert('RGBA')
        P = cut.resize((int(cut.width * S), int(cut.height * S)), Image.LANCZOS)
        def sc(p): return (p[0] * S, p[1] * S)
        a = np.asarray(P).astype(np.float32)
        r = np.random.default_rng(9)
        tex = np.asarray(Image.fromarray((r.random((P.height // 4, P.width // 4)) * 255).astype(np.uint8)).resize(P.size, Image.BICUBIC)).astype(np.float32) / 255
        a[..., :3] *= (0.93 + 0.1 * tex)[..., None]
        hc, ha = sc(c['head'][0]), sc(c['head'][1])
        if gray:   # grey beard + hair for the 2031 version
            Y, X = np.mgrid[0:P.height, 0:P.width]
            inhead = ((X - hc[0]) / ha[0]) ** 2 + ((Y - hc[1]) / ha[1]) ** 2 < 1
            lum = a[..., :3].mean(2); warm = a[..., 0] - a[..., 2]
            hair = (lum < 95) & (warm < 30) & (warm > -10)
            beard = inhead & (Y > hc[1] + ha[1] * 0.12) & hair
            brow = inhead & (Y > hc[1] - ha[1] * 0.3) & (Y < hc[1] - ha[1] * 0.08) & hair
            m = beard | brow
            g = 95 + lum[m] * 1.35
            a[m, 0] = g; a[m, 1] = g; a[m, 2] = g + 6
        a[..., :3] = np.round(a[..., :3] / 12) * 12
        P = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(P)
        if robot and 'hand_box' in c:   # foil hand
            x0, y0, x1, y1 = [v * S for v in c['hand_box']]
            arr = np.asarray(P).astype(np.float32)
            Y, X = np.mgrid[0:P.height, 0:P.width]
            box = (X > x0) & (X < x1) & (Y > y0) & (Y < y1) & (((X - hc[0]) / ha[0]) ** 2 + ((Y - hc[1]) / ha[1]) ** 2 > 1)
            lum = arr[..., :3].mean(2); skin = box & (arr[..., 0] > arr[..., 2] + 25)
            v = np.clip(lum * 1.25 + 40 + 40 * np.sin(X / 9.0 + Y / 13.0), 0, 255)
            arr[skin, 0] = v[skin]; arr[skin, 1] = v[skin]; arr[skin, 2] = v[skin] + 12
            P = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(P)
            for k in range(6):
                rx = x0 + (x1 - x0) * (0.25 + 0.1 * k); ry = y0 + (y1 - y0) * 0.75
                d.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(90, 90, 100, 255))
        if fanny:
            bx, by = P.width * 0.5, P.height * 0.83
            d.line([0, by - 40, P.width, by + 10], fill=(70, 40, 20, 255), width=18)
            d.rounded_rectangle([bx - 150, by - 70, bx + 150, by + 60], radius=40, fill=(95, 120, 50, 255), outline=(40, 50, 20, 255), width=6)
            for yy in range(int(by - 55), int(by + 50), 22):
                for xx in range(int(bx - 135), int(bx + 135), 26):
                    d.rounded_rectangle([xx, yy, xx + 20, yy + 16], radius=5, outline=(60, 80, 30, 255), width=2)
            d.line([bx - 120, by - 30, bx + 120, by - 30], fill=(200, 200, 200, 255), width=5)
        if tie:
            tx, ty = P.width * 0.5 + (hc[0] - P.width * 0.5), hc[1] + ha[1] * 1.05
            d.polygon([(tx - 30, ty), (tx + 30, ty), (tx + 18, ty + 40), (tx - 18, ty + 40)], fill=(200, 20, 40, 255))
            d.polygon([(tx - 18, ty + 40), (tx + 18, ty + 40), (tx + 45, ty + 330), (tx, ty + 380), (tx - 45, ty + 330)], fill=(220, 30, 50, 255), outline=(90, 0, 10, 255))
            for k in range(5): d.line([tx - 30, ty + 80 + k * 55, tx + 30, ty + 60 + k * 55], fill=(255, 210, 0, 255), width=6)
        alpha = P.split()[3]
        def ell(cc, ax):
            m = Image.new('L', P.size, 0); ImageDraw.Draw(m).ellipse([cc[0] - ax[0], cc[1] - ax[1], cc[0] + ax[0], cc[1] + ax[1]], fill=255); return m
        headm = ImageChops.multiply(ell(hc, ha), alpha)
        self.P, self.size, self.pivot = P, P.size, sc(c['pivot'])
        self.hc, self.ha = hc, ha
        self.cap = sc(c['cap']); self.robot = robot; self.sunglasses = sunglasses
        if c.get('jaw'):
            jm = np.array(ell(sc(c['jaw'][0]), sc(c['jaw'][1]))); jt = int(c['jaw_top'] * S)
            jx0, jx1 = int(c['jaw_x'][0] * S), int(c['jaw_x'][1] * S)
            jm[:jt] = 0; jm[:, :jx0] = 0; jm[:, jx1:] = 0
            jawm = ImageChops.multiply(Image.fromarray(jm), headm)
            self.head = P.copy(); self.head.putalpha(ImageChops.subtract(headm, jawm))
            self.jaw = P.copy(); self.jaw.putalpha(jawm)
            self.dark = Image.new('RGBA', P.size, (30, 8, 6, 255)); self.dark.putalpha(jawm)
            self.jt, self.jx = jt, (jx0, jx1)
            self.eye = sc(c['eye']); self.eye2 = sc(c['eye2'])
        else:
            self.head = P.copy(); self.head.putalpha(headm); self.jaw = None
        self._cache = {}

    def render(self, head_ang=0.0, d=0.0, blink=False, eye_on=True):
        key = (round(head_ang, 1), int(d), blink, eye_on)
        if key in self._cache: return self._cache[key]
        c = Image.new('RGBA', self.size, (0, 0, 0, 0)); c.alpha_composite(self.P)
        hc = Image.new('RGBA', self.size, (0, 0, 0, 0))
        if self.jaw is not None:
            hc.alpha_composite(self.dark); hc.alpha_composite(self.head); hc.alpha_composite(self.jaw, (0, int(d)))
            dd = ImageDraw.Draw(hc)
            for sx in self.jx: dd.line([sx + 1, self.jt, sx + 1, self.jt + 88 + int(d)], fill=(25, 12, 10, 230), width=3)
            for bx in self.jx:
                by = self.jt + 3
                dd.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(165, 165, 175, 255), outline=(35, 35, 40, 255), width=3)
                dd.line([bx - 5, by, bx + 5, by], fill=(35, 35, 40, 255), width=3)
            if blink:
                for ex, ey in (self.eye, self.eye2):
                    dd.ellipse([ex - 30, ey - 16, ex + 30, ey + 16], fill=(200, 150, 120, 255), outline=(60, 30, 20, 255), width=3)
            if self.sunglasses:
                ex0, ey0 = self.eye2; ex1, ey1 = self.eye
                for ex, ey in (self.eye, self.eye2): dd.rounded_rectangle([ex - 46, ey - 26, ex + 46, ey + 30], radius=14, fill=(20, 20, 30, 255), outline=(255, 46, 150, 255), width=4)
                dd.line([ex0 + 46, ey0, ex1 - 46, ey1], fill=(255, 46, 150, 255), width=5)
            if self.robot:
                ex, ey = self.eye
                dd.ellipse([ex - 34, ey - 34, ex + 34, ey + 34], fill=(70, 70, 80, 255), outline=(20, 20, 25, 255), width=4)
                col = (255, 30, 20, 255) if eye_on else (110, 10, 10, 255)
                dd.ellipse([ex - 20, ey - 20, ex + 20, ey + 20], fill=col)
                dd.ellipse([ex - 7, ey - 12, ex + 3, ey - 4], fill=(255, 200, 200, 255))
        else:
            hc.alpha_composite(self.head)
        if self.robot:   # antenna
            dd = ImageDraw.Draw(hc); ax, ay = self.cap
            dd.line([ax, ay + 20, ax + 10, ay - 90], fill=(170, 170, 180, 255), width=7)
            dd.ellipse([ax - 8, ay - 116, ax + 28, ay - 80], fill=(255, 30, 20, 255) if eye_on else (120, 10, 10, 255), outline=(30, 30, 30, 255), width=3)
        hc = hc.rotate(head_ang, resample=Image.BICUBIC, center=self.pivot)
        c.alpha_composite(hc)
        if self.robot and eye_on and self.jaw is not None:   # red glow
            g = Image.new('RGBA', self.size, (0, 0, 0, 0)); ex, ey = self.eye
            ImageDraw.Draw(g).ellipse([ex - 60, ey - 60, ex + 60, ey + 60], fill=(255, 0, 0, 120)); g = g.filter(ImageFilter.GaussianBlur(18))
            g = g.rotate(head_ang, resample=Image.BICUBIC, center=self.pivot); c.alpha_composite(g)
        out = paperize(c, 12)
        if len(self._cache) > 64: self._cache.clear()
        self._cache[key] = out
        return out

# ======================= paper props =======================
def ant_sprite(label=None, legphase=0, scale=1.0, flip=False):
    w, h = 620, 380
    im = Image.new('RGBA', (w, h + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    body = (150, 45, 30, 255); dark = (90, 20, 15, 255)
    # legs
    for k, lx in enumerate((200, 300, 390)):
        off = 18 if (k + legphase) % 2 == 0 else -18
        d.line([(lx, 230), (lx - 60 + off, 170), (lx - 110 + off, 330)], fill=dark, width=12, joint='curve')
        d.line([(lx, 240), (lx + 50 - off, 180), (lx + 95 - off, 335)], fill=dark, width=12, joint='curve')
    d.ellipse([20, 120, 250, 300], fill=body, outline=dark, width=6)        # abdomen
    d.ellipse([230, 170, 370, 270], fill=body, outline=dark, width=6)       # thorax
    d.ellipse([360, 120, 520, 260], fill=body, outline=dark, width=6)       # head
    d.line([(470, 140), (520, 40), (580, 20)], fill=dark, width=8); d.line([(440, 135), (450, 30), (500, 0)], fill=dark, width=8)
    for ex, ey in ((430, 175), (480, 170)):                                 # googly eyes
        d.ellipse([ex - 26, ey - 26, ex + 26, ey + 26], fill=WHITE + (255,), outline=BLACK + (255,), width=4)
        px = ex + (6 if legphase % 2 else -4); d.ellipse([px - 11, ey - 6, px + 11, ey + 16], fill=BLACK + (255,))
    d.arc([440, 205, 510, 245], 10, 170, fill=BLACK + (255,), width=5)
    d.line([(150, 150), (190, 135)], fill=(210, 110, 90, 255), width=6)    # highlight
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT); d = ImageDraw.Draw(im); flip = False
    if label:
        f = fit_font(BEBAS, label, 54, 560)
        tw = f.getlength(label) + 40
        d.rectangle([w / 2 - tw / 2, h + 30, w / 2 + tw / 2, h + 100], fill=CREAM + (255,), outline=BLACK + (255,), width=4)
        d.text((w / 2, h + 66), label, font=f, fill=BLACK, anchor='mm')
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if scale != 1: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    return im

def car_sprite():
    w, h = 900, 420
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    foil = (190, 195, 205, 255); dark = (60, 60, 70, 255)
    d.polygon([(60, 300), (120, 210), (300, 190), (380, 120), (620, 120), (720, 200), (860, 230), (870, 310), (60, 320)], fill=foil, outline=dark)
    d.line([(60, 300), (870, 300)], fill=dark, width=4)
    d.polygon([(390, 130), (450, -0), (480, 5), (430, 135)], fill=foil, outline=dark)          # gull wing door
    d.polygon([(400, 135), (610, 135), (690, 200), (330, 200)], fill=(40, 60, 90, 255), outline=dark)
    for k in range(10): d.line([(90 + k * 75, 215), (130 + k * 75, 300)], fill=(150, 155, 165, 255), width=3)   # foil creases
    for wx in (210, 690):
        d.ellipse([wx - 75, 240, wx + 75, 390], fill=(25, 25, 28, 255), outline=dark, width=6); d.ellipse([wx - 30, 285, wx + 30, 345], fill=(170, 170, 180, 255))
    d.rectangle([780, 240, 860, 270], fill=(255, 230, 120, 255))
    g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(g).rectangle([80, 330, 860, 360], fill=(80, 220, 255, 220)); g = g.filter(ImageFilter.GaussianBlur(14))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(im)
    return out

def burst_sprite(r, size=700, cols=((255, 230, 0), (255, 120, 0), (230, 20, 20))):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size / 2
    for li, col in enumerate(cols):
        R1 = c * (1 - li * 0.25); R0 = R1 * 0.55; pts = []
        n = 14
        for k in range(2 * n):
            ang = math.pi * k / n + r.uniform(-0.08, 0.08); rr = (R1 if k % 2 == 0 else R0) * r.uniform(0.85, 1.0)
            pts.append((c + math.cos(ang) * rr, c + math.sin(ang) * rr))
        d.polygon(pts, fill=col + (255,), outline=BLACK + (255,))
    return im

def fish_sprite(wink=False):
    im = Image.new('RGBA', (520, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(20, 60), (130, 150), (20, 240)], fill=(255, 140, 40, 255), outline=BLACK + (255,))
    d.ellipse([100, 50, 480, 250], fill=(80, 170, 230, 255), outline=BLACK + (255,), width=6)
    for k in range(5): d.arc([150 + k * 45, 90, 230 + k * 45, 210], 300, 60, fill=(40, 110, 180, 255), width=5)
    if wink: d.arc([360, 105, 420, 150], 200, 340, fill=BLACK + (255,), width=8)
    else:
        d.ellipse([365, 100, 415, 150], fill=WHITE + (255,), outline=BLACK + (255,), width=4); d.ellipse([385, 115, 405, 140], fill=BLACK + (255,))
    d.arc([400, 160, 470, 210], 100, 200, fill=BLACK + (255,), width=6)
    return im

def card_sprite():
    im = Image.new('RGBA', (360, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 359, 229], radius=22, fill=(30, 110, 200, 255), outline=BLACK + (255,), width=5)
    d.rectangle([0, 40, 359, 80], fill=(20, 20, 20, 255)); d.rectangle([30, 120, 90, 165], fill=(230, 190, 60, 255))
    d.text((30, 190), '4532 •••• ••••', font=font(VT, 40), fill=WHITE, anchor='lm')
    return im

def lightning(d, r, x0, y0, y1, col=(220, 240, 255), width=10):
    pts = [(x0, y0)]; x, y = x0, y0
    while y < y1:
        y += int(r.integers(40, 110)); x += int(r.integers(-90, 90)); pts.append((x, y))
    d.line(pts, fill=col, width=width, joint='curve'); d.line(pts, fill=WHITE, width=max(2, width // 3))

# ======================= audio synth =======================
def fft_filter(x, lo=0, hi=None):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    m = (fr >= lo) & ((fr <= hi) if hi else True); X[~m] = 0
    return np.fft.irfft(X, len(x))

def env(n, a=0.005, dcy=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / dcy)

def saw(f, n, ph=0): t = np.arange(n) / SR; return 2 * ((t * f + ph) % 1) - 1

class SFX:
    def __init__(self, seed=11): self.r = np.random.default_rng(seed)
    def kick(self):
        n = int(0.35 * SR); t = np.arange(n) / SR; f = 45 + 110 * np.exp(-t / 0.04)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    def snare(self):
        n = int(0.3 * SR); t = np.arange(n) / SR
        return fft_filter(self.r.normal(0, 1, n), 1200, 8000) * np.exp(-t / 0.09) * 0.8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
    def hat(self):
        n = int(0.06 * SR); return fft_filter(self.r.normal(0, 1, n), 7000) * np.exp(-np.arange(n) / SR / 0.015)
    def impact(self, dur=1.2):
        n = int(dur * SR); t = np.arange(n) / SR; f = 38 + 90 * np.exp(-t / 0.15)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5) + fft_filter(self.r.normal(0, 1, n), 80, 3000) * np.exp(-t / 0.08) * 0.6
    def stamp(self):
        n = int(0.18 * SR); t = np.arange(n) / SR
        return fft_filter(self.r.normal(0, 1, n), 200, 4000) * np.exp(-t / 0.02) * 0.9 + np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.06)
    def whoosh(self, dur=0.35):
        n = int(dur * SR); x = self.r.normal(0, 1, n); out = np.zeros(n); seg = n // 8
        for k in range(8):
            lo = 300 + k * 600; out[k * seg:(k + 1) * seg] = fft_filter(x[k * seg:(k + 1) * seg], lo, lo + 1500)
        return out * np.sin(np.linspace(0, np.pi, n)) ** 2
    def beep(self, f=None):
        f = f or float(self.r.choice([520, 660, 780, 880])); n = int(0.07 * SR); t = np.arange(n) / SR
        return np.sign(np.sin(2 * np.pi * f * t)) * 0.35 * np.minimum(1, (n - np.arange(n)) / 400)
    def static(self, dur):
        n = int(dur * SR); return fft_filter(self.r.normal(0, 1, n), 500, 9000) * 0.4
    def laser(self):
        n = int(0.28 * SR); t = np.arange(n) / SR; f = 2200 * np.exp(-t / 0.06) + 200
        return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / 0.12) * 0.5
    def thunder(self, dur=1.6):
        n = int(dur * SR); t = np.arange(n) / SR
        return fft_filter(self.r.normal(0, 1, n), 20, 600) * (np.exp(-t / 0.5) * (0.6 + 0.4 * np.sin(t * 23) ** 2)) * 1.5 + fft_filter(self.r.normal(0, 1, n), 1000, 6000) * np.exp(-t / 0.05)
    def zap(self):
        n = int(0.3 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(2500 * np.exp(-t / 0.08) + 80) / SR) * 0.4
    def type_click(self):
        n = int(0.03 * SR); return fft_filter(self.r.normal(0, 1, n), 1500, 7000) * np.exp(-np.arange(n) / SR / 0.006) * 0.6
    def sputter(self, dur=0.9):
        out = np.zeros(int(dur * SR)); t = 0.0
        while t < dur - 0.1:
            k = self.kick()[: int(0.12 * SR)] * 0.6; i0 = int(t * SR); out[i0:i0 + len(k)] += k[: len(out) - i0]; t += self.r.uniform(0.07, 0.2)
        return out
    def scratch(self):
        n = int(0.35 * SR); t = np.arange(n) / SR; f = 600 + 500 * np.sin(2 * np.pi * 7 * t)
        return fft_filter(self.r.normal(0, 1, n), 300, 3000) * 0.4 * np.sin(np.pi * t / t[-1]) + saw(1, n) * 0
    def cash(self):
        n = int(0.6 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 2093 * t) + np.sin(2 * np.pi * 2637 * t)) * np.exp(-t / 0.15) * 0.3
    def theremin(self, dur, f0=440):
        n = int(dur * SR); t = np.arange(n) / SR; f = f0 * (1 + 0.15 * np.sin(2 * np.pi * 0.5 * t)) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3) * 0.3

def music_track(total, bpm=112, notes=(55, 55, 110, 55, 65.41, 55, 49, 82.41), chord=(220, 261.63, 329.63), seed=5):
    r = np.random.default_rng(seed); beat = 60 / bpm; n = int(total * SR) + SR
    bass = np.zeros(n); drums = np.zeros(n); pad = np.zeros(n); arp = np.zeros(n)
    sf = SFX(seed)
    step = beat / 2; k = 0; t = 0.0
    while t < total:
        m = int(step * SR); i0 = int(t * SR)
        bass[i0:i0 + m] += (saw(notes[k % len(notes)], m) * env(m, 0.003, 0.18))[: n - i0]
        af = chord[(k // 2) % len(chord)] * 2; mm = int(step / 2 * SR)
        a = np.sign(np.sin(2 * np.pi * af * np.arange(mm) / SR)) * env(mm, 0.002, 0.06)
        arp[i0:i0 + mm] += a[: n - i0]
        t += step; k += 1
    bass = fft_filter(bass, 0, 900); arp = fft_filter(arp, 0, 3000)
    t = 0.0; b = 0
    while t < total:
        for sig, off, g in ((sf.kick(), 0, 0.9), (sf.snare(), 0, 0.55 if b % 2 else 0), (sf.hat(), step, 0.25)):
            if g == 0: continue
            i0 = int((t + off) * SR); drums[i0:i0 + len(sig)] += (sig * g)[: max(0, n - i0)]
        t += beat; b += 1
    for f in chord:
        for det in (0.997, 1.003): pad += saw(f * det, n)
    pad = fft_filter(pad, 0, 1400) * 0.06
    return dict(bass=bass[: int(total * SR)] * 0.35, drums=drums[: int(total * SR)], pad=pad[: int(total * SR)], arp=arp[: int(total * SR)] * 0.06)

def read_wav(path):
    with wave.open(path) as w:
        sr, ch = w.getframerate(), w.getnchannels(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    if sr != SR: a = np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a)
    return a

_tts_cache = {}
def tts(textline, voice='es_MX-ald-medium', kind='narrator', length=1.0):
    key = (textline, voice, kind, length)
    if key in _tts_cache: return _tts_cache[key]
    out = WORK + f'tts_{abs(hash(key)) % 10 ** 10}.wav'
    if not os.path.exists(out):
        subprocess.run(['piper', '-m', VOICES + voice + '.onnx', '-f', out, '--length-scale', str(length)], input=textline.encode(), capture_output=True, check=True)
    a = read_wav(out)
    if kind == 'narrator':     # deep trailer voice: pitch down + warm + reverb
        a = np.interp(np.arange(0, len(a), 0.86), np.arange(len(a)), a)
        a = fft_filter(a, 60, 7000); a = np.tanh(a * 2.2) * 0.8
        rev = np.zeros(len(a) + SR)
        for dl, g in ((0.043, 0.35), (0.071, 0.28), (0.113, 0.2), (0.173, 0.14), (0.251, 0.1)):
            i = int(dl * SR); rev[i:i + len(a)] += a * g
        rev[:len(a)] += a; a = rev
    elif kind == 'robot':      # 80s robot: ring mod + bitcrush + sample & hold
        t = np.arange(len(a)) / SR
        a = a * (0.55 + 0.45 * np.sin(2 * np.pi * 60 * t))
        hold = 4; a = np.repeat(a[::hold], hold)[: len(t)]
        a = np.round(a * 24) / 24
        a = fft_filter(a, 120, 5000) * 1.6
        echo = np.zeros(len(a) + int(0.09 * SR)); echo[:len(a)] += a; echo[int(0.09 * SR):] += a * 0.3; a = echo
    a = a / (np.abs(a).max() + 1e-9) * 0.85
    _tts_cache[key] = a
    return a

def clip_audio(vid, a, b):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', VID[vid], '-t', str(b - a), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
    v = fft_filter(v, 90, 9000)
    f = int(0.025 * SR)
    if len(v) > 2 * f: v[:f] *= np.linspace(0, 1, f); v[-f:] *= np.linspace(1, 0, f)
    return v

_vol_ref = {}
def voice_norm(vid, a, b):
    v = clip_audio(vid, a, b)
    rms = np.sqrt(np.mean(v ** 2)) + 1e-9
    return np.tanh(v * (0.16 / rms)) * 0.9

def snap_cut(vid, t, win=0.15):
    """move a cut point to the quietest 20ms within +-win"""
    a = clip_audio(vid, max(0, t - win), t + win)
    hop = int(0.01 * SR); fr = int(0.02 * SR)
    e = [np.sqrt(np.mean(a[i:i + fr] ** 2)) for i in range(0, max(1, len(a) - fr), hop)]
    k = int(np.argmin(e)); return max(0, t - win) + (k * hop + fr / 2) / SR

# ======================= scenes =======================
class Scene:
    dur = 1.0; music = 0.5; mstyle = 'full'
    def frame(self, t, i): raise NotImplementedError
    def audio(self, A, t0): pass
    def release(self): pass

class AudioBus:
    def __init__(self, total):
        self.n = int((total + 0.5) * SR); self.voice = np.zeros(self.n); self.fx = np.zeros(self.n); self.tts = np.zeros(self.n)
        self.sfx = SFX(); self.mlev = []
    def add(self, buf, t0, sig, g=1.0):
        b = getattr(self, buf); i0 = int(t0 * SR)
        if i0 < 0: sig = sig[-i0:]; i0 = 0
        i1 = min(self.n, i0 + len(sig))
        if i0 < self.n: b[i0:i1] += sig[: i1 - i0] * g
    def fxs(self, name, t0, g=0.7, *args):
        self.add('fx', t0, getattr(self.sfx, name)(*args), g)

class Chapter(Scene):
    """Tarantino chapter card: small label + big yellow lines"""
    def __init__(self, label, lines, dur=1.4, col=YEL, size=200, music=0.0):
        self.label, self.lines, self.dur, self.col, self.size, self.music = label, lines, dur, col, size, music
    def frame(self, t, i):
        r = np.random.default_rng(i); img = Image.new('RGB', (W, H), (10, 8, 6)); lay = new_layer()
        jx, jy = int(r.integers(-3, 4)), int(r.integers(-3, 4))
        n = len(self.lines); y0 = 980 - (n - 1) * self.size * 0.55
        if t >= 0.05 and self.label:
            text(lay, (W // 2 + jx, y0 - 230 + jy), self.label, font(BEBAS, 96), (240, 236, 225))
            ImageDraw.Draw(lay).line([W // 2 - 200 + jx, y0 - 165 + jy, W // 2 + 200 + jx, y0 - 165 + jy], fill=(240, 236, 225), width=4)
        if t >= 0.35:
            sc = pop(t, 0.35, 0.1, 0.12)
            for k, ln in enumerate(self.lines):
                f = fit_font(ANTON, ln, self.size * sc, 980)
                text(lay, (W // 2 + jx, y0 + k * self.size * 1.1 + jy), ln, f, self.col)
        img.paste(lay, (0, 0), lay)
        return film(np.asarray(img), i, 1.3)
    def audio(self, A, t0):
        A.fxs('impact', t0 + 0.05, 0.6, 1.0); A.fxs('stamp', t0 + 0.05, 0.5); A.fxs('stamp', t0 + 0.35, 0.8)

class TypeCard(Scene):
    """typewriter text on black, line by line"""
    def __init__(self, lines, dur=3.0, size=84, col=(240, 236, 225), music=0.15, cps=28, hl=None):
        self.lines, self.dur, self.size, self.col, self.music, self.cps, self.hl = lines, dur, size, col, music, cps, hl or {}
        self.starts = []; t = 0.15
        for ln in lines:
            self.starts.append(t); t += len(ln) / cps + 0.25
    def frame(self, t, i):
        img = Image.new('RGB', (W, H), (8, 6, 5)); d = ImageDraw.Draw(img)
        n = len(self.lines); lh = self.size * 1.25; y0 = 960 - (n - 1) * lh / 2
        for k, (ln, s) in enumerate(zip(self.lines, self.starts)):
            if t < s: continue
            m = min(len(ln), int((t - s) * self.cps)); col = self.hl.get(k, self.col)
            f = fit_font(BEBAS, ln, self.size if k not in self.hl else self.size * 1.5, 960)
            d.text((W // 2, y0 + k * lh), ln[:m] + ('_' if m < len(ln) and int(t * 6) % 2 == 0 else ''), font=f, fill=col, anchor='mm')
        return film(np.asarray(img), i, 1.1)
    def audio(self, A, t0):
        for ln, s in zip(self.lines, self.starts):
            for c in range(len(ln)):
                if ln[c] != ' ': A.fxs('type_click', t0 + s + c / self.cps, 0.6)

class Clip(Scene):
    """real footage with grade, VHS, subtitles, crash zooms, optional label"""
    def __init__(self, vid, a, b, subs=(), zooms=(), label=None, label_col=YEL, zc=(0.5, 0.42), osd=True, look='vhs', mute=False,
                 music=0.3, snap=True, freeze_end=0.0, tint=None, sublabel=None, flash_in=False, vol=1.0):
        if snap: a, b = snap_cut(vid, a, 0.08), snap_cut(vid, b, 0.1)
        self.vid, self.a, self.b = vid, a, b
        self.subs = list(subs); self.zooms = list(zooms); self.label = label; self.label_col = label_col; self.sublabel = sublabel
        self.zc, self.osd, self.look, self.mute, self.music, self.tint, self.flash_in, self.vol = zc, osd, look, mute, music, tint, flash_in, vol
        self.dur = (b - a) + freeze_end; self.frames = None
    def load(self):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(self.a), '-i', VID[self.vid], '-t', str(self.b - self.a + 0.1),
                              '-vf', 'scale=1080:1920:flags=lanczos,fps=30', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        self.frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    def release(self): self.frames = None
    def zoom_at(self, st):
        s = 1.0
        for zt, zs in self.zooms:
            if st >= zt: s = 1 + (zs - 1) * min(1, (st - zt) / 0.1) + 0.02 * max(0, st - zt - 0.1)
        return s
    def base(self, t):
        if self.frames is None: self.load()
        fi = min(int(round(t * FPS)), len(self.frames) - 1, int((self.b - self.a) * FPS) - 1)
        st = self.a + min(t, self.b - self.a)
        img = grade(self.frames[max(0, fi)], tint=self.tint)
        return zoom(img, self.zoom_at(st), *self.zc)
    def frame(self, t, i):
        img = self.base(t)
        img = vhs(img, i) if self.look == 'vhs' else film(img, i, 0.8)
        lay = new_layer(); d = ImageDraw.Draw(lay)
        if self.osd and self.look == 'vhs':
            d.text((80, 300), 'PLAY', font=font(VT, 100), fill=(255, 255, 255, 235), anchor='ls')
            d.polygon([(255, 228), (255, 290), (305, 259)], fill=(255, 255, 255, 235))
            d.text((W - 80, 300), getattr(self, 'osd_date', 'NOV.27 1987'), font=font(VT, 80), fill=(255, 255, 255, 235), anchor='rs')
            d.text((80, 370), f'SP  0:00:{int(i / FPS) % 60:02d}', font=font(VT, 64), fill=(255, 255, 255, 200), anchor='ls')
        if self.label:
            y = 470 if self.osd else 380
            f = fit_font(ANTON, self.label, 150, 960)
            text(lay, (W // 2, y), self.label, f, self.label_col, 10)
            if self.sublabel: text(lay, (W // 2, y + 110), self.sublabel, fit_font(BEBAS, self.sublabel, 70, 960), WHITE, 6)
        st = self.a + t
        for k, sub in enumerate(self.subs):
            s0, txt = sub[0], sub[1]; col = sub[2] if len(sub) > 2 else 'w'
            s1 = self.subs[k + 1][0] if k + 1 < len(self.subs) else self.b + 1
            if s0 <= st < s1:
                base = 140 if col == 'y' else 112
                f = fit_font(ANTON, txt, base * pop(st, s0, 0.1, 0.16), 980)
                text(lay, (W // 2, 1330), txt, f, YEL if col == 'y' else WHITE, 10)
        img = comp(img, lay)
        if self.flash_in and t < 2 / FPS: img = flash(img, 0.8 if t < 1 / FPS else 0.4)
        return img
    def audio(self, A, t0):
        if not self.mute: A.add('voice', t0, voice_norm(self.vid, self.a, self.b), self.vol)
        for zt, _ in self.zooms:
            A.fxs('whoosh', t0 + (zt - self.a) - 0.18, 0.45); A.fxs('stamp', t0 + (zt - self.a), 0.45)

class Freeze(Scene):
    """freeze frame of real footage + name card or comic bubble"""
    def __init__(self, vid, at, dur=1.7, name=None, bubble_lines=None, bubble_pos=(540, 560), bubble_tail=(560, 820), zoomv=1.25, zc=(0.5, 0.42),
                 music=0.0, caption=None, arrow=True, sat=0.55):
        self.vid, self.at, self.dur, self.name, self.bl, self.bp, self.bt = vid, at, dur, name, bubble_lines, bubble_pos, bubble_tail
        self.zoomv, self.zc, self.music, self.caption, self.arrow, self.sat = zoomv, zc, music, caption, arrow, sat; self.img = None
    def frame(self, t, i):
        if self.img is None:
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(self.at), '-i', VID[self.vid], '-frames:v', '1', '-vf', 'scale=1080:1920:flags=lanczos',
                                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            self.img = zoom(grade(np.frombuffer(raw, np.uint8).reshape(H, W, 3)), self.zoomv, *self.zc)
        u = t / self.dur; img = zoom(self.img, 1 + 0.05 * u, 0.5, 0.45)
        x = img.astype(np.float32); L = x.mean(2, keepdims=True); x = L + (x - L) * self.sat; x = np.clip(128 + (x - 128) * 1.15, 0, 255)
        img = vhs(x.astype(np.uint8), i, 0.6)
        lay = new_layer(); d = ImageDraw.Draw(lay)
        if self.name:
            first, last, tag = self.name
            d.rectangle([0, 1030, W, 1480], fill=(0, 0, 0, 150))
            if t >= 0.12:
                text(lay, (70, 1250), first, font(ANTON, 250 * pop(t, 0.12, 0.1, 0.15)), YEL, anchor='ls')
                if self.arrow:
                    d.line([(440, 1040), (480, 930), (500, 860)], fill=YEL, width=14, joint='curve'); d.polygon([(465, 880), (535, 875), (505, 800)], fill=YEL)
            if t >= 0.45: text(lay, (76, 1370), last, font(ANTON, 118 * pop(t, 0.45, 0.1, 0.15)), WHITE, anchor='ls')
            if t >= 0.85: text(lay, (80, 1440), tag, fit_font(BEBAS, tag, 50, 940), WHITE, anchor='ls')
        if self.bl and t >= 0.15: bubble(lay, self.bl, self.bp, self.bt)
        if self.caption and t >= 0.1:
            text(lay, (W // 2, 1330), self.caption, fit_font(ANTON, self.caption, 120, 980), YEL, 10)
        img = comp(img, lay)
        if t < 2 / FPS: img = flash(img, 0.85 if t < 1 / FPS else 0.4)
        return img
    def audio(self, A, t0):
        A.fxs('impact', t0, 0.9, 1.4)
        for dt in ((0.12, 0.45, 0.85) if self.name else (0.15,)): A.fxs('stamp', t0 + dt, 0.7)

class Static(Scene):
    def __init__(self, dur=0.3, label='TRACKING'): self.dur, self.label, self.music = dur, label, 0.0
    def frame(self, t, i):
        r = np.random.default_rng(3000 + i)
        n = r.integers(0, 255, (H // 4, W // 4, 1), dtype=np.uint8).repeat(3, 2)
        n = np.asarray(Image.fromarray(n).resize((W, H), Image.NEAREST)).astype(np.float32)
        bar = int(((t / self.dur) * 2 % 1) * H); n[max(0, bar - 60):bar + 60] *= 1.4
        img = Image.fromarray(np.clip(n * SCAN, 0, 255).astype(np.uint8))
        if self.label: ImageDraw.Draw(img).text((80, 300), self.label, font=font(VT, 100), fill=WHITE, anchor='ls')
        return np.asarray(img)
    def audio(self, A, t0): A.add('fx', t0, A.sfx.static(self.dur), 0.5)

class PuppetShot(Scene):
    """stop-motion diorama with an animatronic puppet.
    cards: list of dict(t0, t1, kind in top1/top2/bubble/big/low, text, col, glow)
    talk: list of (t0,t1) jaw-flap windows with beeps, or speech audio via self.voice_events
    extras: functions f(frame, t, k, r, layer_stage) with stage 'back'|'front'
    """
    def __init__(self, dur, setkind='city', puppet=None, cards=(), talk=(), voices=(), extras=(), pos=(540, 720), zooms=(),
                 music=0.55, grid=True, fade=None, shake_at=(), sets=None, flicker=True, beep=True, hide_puppet=None, film_amt=0.9):
        self.dur, self.setkind, self.pup = dur, setkind, puppet
        self.cards, self.talk, self.voices, self.extras = list(cards), list(talk), list(voices), list(extras)
        self.pos, self.zooms, self.music, self.grid, self.fade, self.shake_at, self.flicker, self.beep = pos, list(zooms), music, grid, fade, list(shake_at), flicker, beep
        self.hide_puppet = hide_puppet; self.film_amt = film_amt
        self._set = sets; self._last = (None, None)
        r = np.random.default_rng(77); self.jaw = {}; self.beeps = []
        for k in range(int(dur * 12) + 2):
            t = k / 12
            tk = any(a <= t < b for a, b in self.talk)
            if tk and k % 2 == 0: self.jaw[k] = float(r.integers(20, 38)); self.beeps.append(t)
            elif tk: self.jaw[k] = float(r.integers(0, 5))
            else: self.jaw[k] = 0.0
        # jaw from TTS envelope
        for (vt0, a, kind, g) in self.voices:
            hop = SR // 12
            for j in range(0, len(a), hop):
                k = int((vt0 + j / SR) * 12)
                e = np.sqrt(np.mean(a[j:j + hop] ** 2))
                self.jaw[k] = max(self.jaw.get(k, 0), float(min(38, e * 160)) if e > 0.03 else 0.0)
    def setimg(self):
        if self._set is None: self._set = build_set(self.setkind)
        return self._set
    def frame(self, t, i):
        k = int(t * 12)
        if self._last[0] == k: return film(self._last[1], i, self.film_amt)
        r = np.random.default_rng(7000 + k + int(self.dur * 100))
        bg, M = self.setimg()
        jx, jy = int(r.integers(-3, 4)), int(r.integers(-3, 4))
        fr = bg.crop((M + jx, M + jy, M + jx + W, M + jy + H)).convert('RGBA')
        if self.grid and self.setkind in ('city', 'night', 'end'): draw_grid(fr, 0)
        for ex in self.extras: ex(fr, t, k, r, 'back')
        hidden = self.hide_puppet and self.hide_puppet(t)
        if self.pup is not None and not hidden:
            head_ang = 5 * math.sin(k * 0.8) + r.uniform(-1.5, 1.5)
            blink = (k % 29) == 0
            out, shadow, PM = self.pup.render(head_ang, self.jaw.get(k, 0.0), blink, eye_on=(k % 6) != 0)
            rot = r.uniform(-0.9, 0.9)
            out = out.rotate(rot, resample=Image.BICUBIC); shadow = shadow.rotate(rot, resample=Image.BICUBIC)
            px = self.pos[0] - out.width // 2 + int(r.integers(-4, 5)); py = self.pos[1] - PM + int(8 * math.sin(k * 0.6)) + int(r.integers(-4, 5))
            if self.fade:
                a = self.fade(t)
                if a < 1:
                    al = out.split()[3].point(lambda v: int(v * a)); out = out.copy(); out.putalpha(al)
                    shadow = shadow.point(lambda v: int(v * a))
            paste_paper(fr, out, px, py, shadow)
            d = ImageDraw.Draw(fr)
            cap = self.pup.cap
            for ax, ay, off in [(PM + cap[0], PM + cap[1], 0), (PM + out.width * 0.33, PM + out.height * 0.38, -230), (PM + out.width * 0.8, PM + out.height * 0.45, 120)]:
                d.line([ax + px + off + int(r.integers(-6, 6)), 0, ax + px, ay + py], fill=(225, 225, 235, 170), width=2)
        for ex in self.extras: ex(fr, t, k, r, 'front')
        lay = new_layer(); tj = (int(r.integers(-3, 4)), int(r.integers(-3, 4)))
        for c in self.cards:
            if not (c['t0'] <= t < c.get('t1', 1e9)): continue
            kind = c.get('kind', 'top1'); col = c.get('col', WHITE); txt = c['text']
            sc = pop(t, c['t0'], 0.1, 0.2)
            if kind == 'top1': text(lay, (W // 2 + tj[0], c.get('y', 360) + tj[1]), txt, fit_font(BEBAS, txt, 120 * sc, 1000), col, 7)
            elif kind == 'top2':
                f = fit_font(ANTON, txt, c.get('size', 230) * sc, 1000)
                if c.get('glow'): glow_text(lay, (W // 2 + tj[0], c.get('y', 570) + tj[1]), txt, f, col, c['glow'], 22, stroke=10)
                else: text(lay, (W // 2 + tj[0], c.get('y', 570) + tj[1]), txt, f, col, 10)
            elif kind == 'bubble': bubble(lay, txt if isinstance(txt, list) else [txt], c.get('pos', (540, 420)), c.get('tail', (600, 760)), c.get('size', 74))
            elif kind == 'low': text(lay, (W // 2 + tj[0], c.get('y', 1330) + tj[1]), txt, fit_font(ANTON, txt, c.get('size', 110) * sc, 1000), col, 10)
        fr.alpha_composite(lay)
        img = np.asarray(fr.convert('RGB')).astype(np.float32) * (r.uniform(0.95, 1.04) if self.flicker else 1)
        img = np.clip(img, 0, 255).astype(np.uint8)
        for zt, zs, zx, zy in self.zooms:
            if t >= zt: img = zoom(img, zs, zx, zy)
        for st0, st1, amt in self.shake_at:
            if st0 <= t < st1: img = shake(img, r, amt)
        self._last = (k, img)
        return film(img, i, self.film_amt)
    def audio(self, A, t0):
        if self.beep:
            for tb in self.beeps: A.add('fx', t0 + tb, A.sfx.beep(), 0.45)
        for c in self.cards:
            if c.get('sfx', 'stamp'): A.fxs(c.get('sfx', 'stamp'), t0 + c['t0'], c.get('sg', 0.55))
        for (vt0, a, kind, g) in self.voices: A.add('tts', t0 + vt0, a, g)
        for zt, *_ in self.zooms: A.fxs('impact', t0 + zt, 0.8, 1.0)
        for ev in getattr(self, 'sfx_events', []): A.fxs(ev[1], t0 + ev[0], ev[2] if len(ev) > 2 else 0.7)

class EndCard(Scene):
    def __init__(self, dur=2.6, big='5 AÑOS', l1='SHERPAS', l2='FINANCIEROS', date='HASTA EL VIERNES 27 DE NOVIEMBRE', extra=None, crt=True, music=0.75):
        self.dur, self.big, self.l1, self.l2, self.date, self.extra, self.crt, self.music = dur, big, l1, l2, date, extra, crt, music
        self._set = None; self.ch = chrome_text(big, font(ANTON, 330))
    def frame(self, t, i):
        if self._set is None: self._set = build_set('end')
        bg, M = self._set; fr = bg.crop((M, M, M + W, M + H)).convert('RGBA'); draw_grid(fr, (t * 1.6) % 1)
        sc = 1 + 0.25 * max(0, 1 - t / 0.22); c2 = self.ch.resize((int(self.ch.width * sc), int(self.ch.height * sc)), Image.BICUBIC)
        fr.alpha_composite(c2, (W // 2 - c2.width // 2, 600 - c2.height // 2))
        lay = new_layer()
        if t >= 0.3:
            glow_text(lay, (W // 2, 950), self.l1, font(MONO, 104), (255, 225, 245), PINK, 16)
            glow_text(lay, (W // 2, 1075), self.l2, font(MONO, 74), (255, 225, 245), PINK, 14)
        if t >= 0.55: text(lay, (W // 2, 1215), self.date, fit_font(BEBAS, self.date, 78, 1000), WHITE, 5, (30, 0, 50))
        if self.extra and t >= self.extra[0]:
            f = fit_font(ANTON, self.extra[1], 120 * pop(t, self.extra[0], 0.1, 0.25), 1000)
            text(lay, (W // 2, 1370), self.extra[1], f, YEL, 10)
        fr.alpha_composite(lay)
        img = np.asarray(fr.convert('RGB'))
        if t < 2 / FPS: img = np.clip(img.astype(np.float32) * 0.3 + 180, 0, 255).astype(np.uint8)
        img = vhs(img, i, 0.6)
        if self.crt and t > self.dur - 0.3:
            v = (t - (self.dur - 0.3)) / 0.3
            hh = max(4, int(H * (1 - v / 0.6))) if v < 0.6 else 4; ww = W if v < 0.6 else max(4, int(W * (1 - (v - 0.6) / 0.4)))
            small = Image.eval(Image.fromarray(img).resize((ww, hh), Image.BILINEAR), lambda p: min(255, int(p * (1 + v * 2))))
            cv = Image.new('RGB', (W, H)); cv.paste(small, (W // 2 - ww // 2, H // 2 - hh // 2)); img = np.asarray(cv)
        return img
    def audio(self, A, t0):
        A.fxs('impact', t0, 0.8, 1.2)
        if self.extra: A.fxs('stamp', t0 + self.extra[0], 0.7)
        if self.crt: A.fxs('zap', t0 + self.dur - 0.3, 0.6)

class Split(Scene):
    """split screen: left real footage freeze, right puppet diorama"""
    def __init__(self, dur, vid, at, puppet, left_label='2026', right_label='2031', cards=(), setkind='city', music=0.5):
        self.dur, self.vid, self.at, self.left_label, self.right_label, self.music = dur, vid, at, left_label, right_label, music
        self.ps = PuppetShot(dur, setkind, puppet, cards=(), pos=(540, 760)); self.cards = list(cards); self.left = None
    def frame(self, t, i):
        if self.left is None:
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(self.at), '-i', VID[self.vid], '-frames:v', '1', '-vf', 'scale=1080:1920:flags=lanczos',
                                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            im = grade(np.frombuffer(raw, np.uint8).reshape(H, W, 3)); x = im.astype(np.float32); L = x.mean(2, keepdims=True)
            self.left = np.clip(L + (x - L) * 0.35, 0, 255).astype(np.uint8)
        right = self.ps.frame(t, i)
        img = np.concatenate([self.left[:, W // 4: W // 4 + W // 2], right[:, W // 4: W // 4 + W // 2]], 1)
        img = vhs(img, i, 0.5)
        lay = new_layer(); d = ImageDraw.Draw(lay)
        d.rectangle([W // 2 - 6, 0, W // 2 + 6, H], fill=YEL)
        if t >= 0.1: text(lay, (W // 4, 330), self.left_label, font(ANTON, 160 * pop(t, 0.1, 0.1, 0.2)), WHITE, 10)
        if t >= 0.4: glow_text(lay, (3 * W // 4, 330), self.right_label, font(ANTON, 160 * pop(t, 0.4, 0.1, 0.2)), YEL, PINK, 18, stroke=10)
        for c in self.cards:
            if c['t0'] <= t < c.get('t1', 1e9):
                text(lay, (W // 2, c.get('y', 1330)), c['text'], fit_font(ANTON, c['text'], c.get('size', 104) * pop(t, c['t0'], 0.1, 0.15), 1000), c.get('col', WHITE), 10)
        return comp(img, lay)
    def audio(self, A, t0):
        A.fxs('impact', t0, 0.7, 1.0); A.fxs('stamp', t0 + 0.4, 0.7)
        for c in self.cards: A.fxs('stamp', t0 + c['t0'], 0.6)

class Custom(Scene):
    def __init__(self, dur, fn, afn=None, music=0.5): self.dur, self.fn, self.afn, self.music = dur, fn, afn, music
    def frame(self, t, i): return self.fn(t, i)
    def audio(self, A, t0):
        if self.afn: self.afn(A, t0)

# ======================= reel renderer =======================
def tape_stop(x, start, dur):
    i0 = int(start * SR); n = min(int(dur * SR), len(x) - i0)
    if n <= 0: return x
    seg = x[i0:i0 + n].copy(); pos = np.clip(np.cumsum(np.linspace(1, 0, n)), 0, n - 1)
    x[i0:i0 + n] = np.interp(pos, np.arange(n), seg) * np.linspace(1, 0.3, n); return x

def render_reel(name, scenes, out_dir, bpm=112, notes=None, chord=None, stills=None, music_seed=5, drone=False):
    starts = []; t = 0.0
    for s in scenes: starts.append(t); t += s.dur
    total = t; N = int(round(total * FPS))
    print(f'[{name}] total {total:.1f}s, {N} frames, {len(scenes)} scenes', flush=True)
    def scene_at(tt):
        for k in range(len(scenes) - 1, -1, -1):
            if tt >= starts[k]: return k
        return 0
    if stills:
        os.makedirs(out_dir + 'stills/', exist_ok=True)
        for ts in stills:
            k = scene_at(ts); img = scenes[k].frame(ts - starts[k], int(ts * FPS))
            Image.fromarray(img).save(f'{out_dir}stills/{name}_{ts:05.2f}.jpg', quality=82)
        return total
    # audio
    A = AudioBus(total)
    for s, st in zip(scenes, starts):
        s.audio(A, st)
        for dt, a, g in getattr(s, 'tts_events', []): A.add('tts', st + dt, a, g)
    mk = dict(bpm=bpm, seed=music_seed)
    if notes: mk['notes'] = notes
    if chord: mk['chord'] = chord
    m = music_track(total + 0.5, **mk); n = A.n
    def pad(x): return np.pad(x, (0, max(0, n - len(x))))[:n]
    lev = np.zeros(n); sty = np.zeros(n)
    for s, st in zip(scenes, starts):
        i0, i1 = int(st * SR), int((st + s.dur) * SR); lev[i0:i1] = s.music; sty[i0:i1] = 1 if getattr(s, 'mstyle', 'full') == 'drone' else 0
    k = int(0.03 * SR); lev = np.convolve(lev, np.ones(k) / k, 'same')
    full = (pad(m['bass']) + pad(m['drums']) + pad(m['arp'])) * (1 - sty) + pad(m['pad']) * (1 + 2 * sty)
    if drone: full = pad(m['pad']) * 3 + pad(m['bass']) * 0.5
    mus = full * lev
    mus = tape_stop(mus, total - 0.45, 0.45)
    duck = 1 - 0.45 * np.clip(np.convolve(np.abs(A.voice) + np.abs(A.tts), np.ones(SR // 10) / (SR // 10), 'same') * 8, 0, 1)
    mix = mus * 0.5 * duck + A.fx * 0.6 + A.voice + A.tts * 0.95
    mix = np.tanh(mix * 1.1) * 0.95
    wav = WORK + f'{name}.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    vid = WORK + f'{name}_v.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    cur = -1
    for i in range(N):
        tt = i / FPS; k = scene_at(tt)
        if k != cur:
            if cur >= 0: scenes[cur].release()
            cur = k
        p.stdin.write(np.ascontiguousarray(scenes[k].frame(tt - starts[k], i)).tobytes())
        if i % 150 == 0: print(f'[{name}] frame {i}/{N}', flush=True)
    p.stdin.close(); p.wait()
    os.makedirs(out_dir, exist_ok=True)
    out = out_dir + f'{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '27', '-maxrate', '4.5M', '-bufsize', '9M',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    print(f'[{name}] OK {out}', flush=True)
    return out
