"""Prueba de look ~12.8 s: Tarantino x VHS ochentero + animatronic stop-motion de Tian.
Uso: python3 -I render_test.py [--stills t1,t2,...]
"""
import sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
SR = 48000
FONTS = '/home/user/prod/fonts/'
WORK = '/home/user/prod/work/'
V1 = '/home/user/tian_media/copy_2051A27E-6DE1-450E-A1FF-6A625AF67803.mov'
OUT = '/home/user/Test-Claude/renders/prueba_look_tarantino80s.mp4'
STILLS = '/tmp/claude-0/-home-user-Test-Claude/ba257152-9213-5ed5-b6df-46cacb693b87/scratchpad/stills/'

ANTON, VT, MONO, BEBAS = 'Anton-Regular.ttf', 'VT323-Regular.ttf', 'Monoton-Regular.ttf', 'BebasNeue-Regular.ttf'
_fc = {}
def font(n, s):
    k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTS + n, s)
    return _fc[k]

YEL = (255, 212, 0)
PINK = (255, 46, 150)

# ---------------- timeline ----------------
T_B, T_C, T_D, T_E, T_F, T_END = 1.4, 4.8, 6.5, 6.8, 11.2, 12.8
SRC0 = 2.25                     # source time in V1 that maps to T_B
N = int(round(T_END * FPS))
def src2tl(s): return T_B + (s - SRC0)

SUBS = [(2.38, 3.16, 'PARA MÍ', 'w'), (3.16, 3.86, 'ESTA ES LA OFERTA', 'w'),
        (3.86, 4.58, 'MÁS JUGOSA', 'y'), (4.58, 5.66, 'DEL BLACK FRIDAY', 'w')]
T_ZOOM = src2tl(4.16)           # crash zoom on "jugosa"
ZC = (0.55, 0.53)               # zoom center (face higher than center)

# puppet speech windows and text cards
SPEECH = [(6.95, 8.35), (8.75, 10.7)]
T_PZOOM = 9.35

# ---------------- shared FX ----------------
xx = np.linspace(-1, 1, W)[None, :]; yv = np.linspace(-1, 1, H)[:, None]
VIG = (1 - 0.38 * np.clip((xx ** 2 + yv ** 2) / 1.7, 0, 1) ** 1.4)[..., None].astype(np.float32)
SCAN = np.where((np.arange(H)[:, None] // 3) % 2 == 0, 0.9, 1.0).astype(np.float32)[..., None]

def grade(img, sat=1.18):
    x = img.astype(np.float32) / 255
    x = np.clip(0.5 + (x - 0.5) * 1.12, 0, 1) ** 1.06
    L = (0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2])[..., None]
    x = x + np.array([-0.035, 0.015, 0.05], np.float32) * (1 - L) ** 2 \
          + np.array([0.06, 0.015, -0.06], np.float32) * L ** 2
    x = L + (x - L) * sat
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)

def vhs(img, i, amount=1.0):
    r = np.random.default_rng(500 + i)
    im = Image.fromarray(img).resize((W // 2, H // 2), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    x = np.asarray(im).astype(np.float32)
    out = x.copy()
    sh = int(6 * amount)
    out[..., 0] = np.roll(x[..., 0], sh, axis=1)
    out[..., 2] = np.roll(x[..., 2], -sh, axis=1)
    if r.random() < 0.35 * amount:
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
        cx, cy = int(r.integers(0, W)), int(r.integers(0, H)); rr = int(r.integers(2, 8))
        c = int(r.choice([12, 240])); d.ellipse([cx - rr, cy - rr // 2, cx + rr, cy + rr // 2], fill=(c, c, c))
    if r.random() < 0.35:
        sx = int(r.integers(60, W - 60)); y0 = int(r.integers(0, H // 2))
        d.line([sx, y0, sx + int(r.integers(-6, 6)), y0 + int(r.integers(300, H))], fill=(225, 220, 205), width=2)
    return np.asarray(im)

def zoom(img, s, cx, cy):
    if s <= 1.001: return img
    cw, ch = W / s, H / s
    x0 = min(max(cx * W - cw / 2, 0), W - cw); y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return np.asarray(Image.fromarray(img).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))

def comp(base, layer):
    b = Image.fromarray(base).convert('RGBA'); b.alpha_composite(layer); return np.asarray(b.convert('RGB'))

def glow_text(layer, xy, s, fnt, fill, glow, radius=18, stroke=0, sfill=(0, 0, 0), anchor='mm'):
    g = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).text(xy, s, font=fnt, fill=glow + (255,), anchor=anchor, stroke_width=stroke + 6, stroke_fill=glow + (255,))
    g = g.filter(ImageFilter.GaussianBlur(radius))
    layer.alpha_composite(g); layer.alpha_composite(g)
    ImageDraw.Draw(layer).text(xy, s, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def pop(t, t0, dur=0.12, k=0.25):
    """scale factor for a stamp-in pop"""
    if t < t0: return None
    u = (t - t0) / dur
    return 1 + k * max(0.0, 1 - u)

# ---------------- footage ----------------
def load_footage():
    dur = T_C - T_B + 0.1
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(SRC0), '-i', V1, '-t', str(dur),
           '-vf', 'scale=1080:1920:flags=lanczos,fps=30', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)

def zoom_at(t):
    if t < T_ZOOM: return 1.0
    u = (t - T_ZOOM) / 0.1
    if u < 1: return 1 + 0.32 * u
    return 1.32 + 0.06 * (t - T_ZOOM - 0.1) / (T_C - T_ZOOM)

def osd(layer, i):
    d = ImageDraw.Draw(layer)
    d.text((80, 300), 'PLAY', font=font(VT, 100), fill=(255, 255, 255, 235), anchor='ls')
    d.polygon([(255, 228), (255, 290), (305, 259)], fill=(255, 255, 255, 235))
    d.text((W - 80, 300), 'NOV.27 1987', font=font(VT, 80), fill=(255, 255, 255, 235), anchor='rs')
    secs = i / FPS
    d.text((80, 370), f'SP  0:00:{int(secs):02d}', font=font(VT, 64), fill=(255, 255, 255, 200), anchor='ls')

def subs_layer(layer, t):
    d = ImageDraw.Draw(layer)
    for s0, s1, txt, col in SUBS:
        a, b = src2tl(s0), src2tl(s1)
        if a <= t < b:
            base = 150 if col == 'y' else 118
            sc = pop(t, a, 0.1, 0.18)
            f = font(ANTON, int(base * sc))
            d.text((W // 2, 1330), txt, font=f, fill=YEL if col == 'y' else (255, 255, 255),
                   stroke_width=10, stroke_fill=(0, 0, 0), anchor='mm')

# ---------------- chapter card ----------------
def chapter_card(t, i):
    r = np.random.default_rng(i)
    img = Image.new('RGB', (W, H), (10, 8, 6)); d = ImageDraw.Draw(img)
    jx, jy = int(r.integers(-3, 4)), int(r.integers(-3, 4))
    if t >= 0.07:
        d.text((W // 2 + jx, 760 + jy), 'CAPÍTULO  UNO', font=font(BEBAS, 96), fill=(240, 236, 225), anchor='mm')
        d.line([W // 2 - 200 + jx, 830 + jy, W // 2 + 200 + jx, 830 + jy], fill=(240, 236, 225), width=4)
    if t >= 0.45:
        sc = pop(t, 0.45, 0.1, 0.12)
        d.text((W // 2 + jx, 980 + jy), 'LA OFERTA', font=font(ANTON, int(210 * sc)), fill=YEL, anchor='mm')
        d.text((W // 2 + jx, 1210 + jy), 'MÁS JUGOSA', font=font(ANTON, int(210 * sc)), fill=YEL, anchor='mm')
    return film(np.asarray(img), i, 1.3)

# ---------------- freeze frame ----------------
def freeze(base_graded, t, i):
    u = (t - T_C) / (T_D - T_C)
    img = zoom(base_graded, 1 + 0.05 * u, 0.5, 0.45)
    x = img.astype(np.float32); L = x.mean(2, keepdims=True)
    x = L + (x - L) * 0.55; x = np.clip(128 + (x - 128) * 1.15, 0, 255)
    img = vhs(x.astype(np.uint8), i, 0.6)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([0, 1030, W, 1480], fill=(0, 0, 0, 150))
    if t >= T_C + 0.12:
        sc = pop(t, T_C + 0.12, 0.1, 0.15)
        d.text((70, 1250), 'TIAN', font=font(ANTON, int(250 * sc)), fill=YEL, anchor='ls')
        # arrow toward face
        d.line([(440, 1040), (480, 930), (500, 860)], fill=YEL, width=14, joint='curve')
        d.polygon([(465, 880), (535, 875), (505, 800)], fill=YEL)
    if t >= T_C + 0.45:
        d.text((76, 1370), 'RODRÍGUEZ', font=font(ANTON, int(118 * pop(t, T_C + 0.45, 0.1, 0.15))), fill=(255, 255, 255), anchor='ls')
    if t >= T_C + 0.85:
        d.text((80, 1440), 'SHERPA FINANCIERO.  PELIGROSO CON UNA CALCULADORA.', font=font(BEBAS, 50), fill=(255, 255, 255), anchor='ls')
    img = comp(img, lay)
    if t < T_C + 2 / FPS:   # white flash
        a = 0.85 if t < T_C + 1 / FPS else 0.4
        img = (img.astype(np.float32) * (1 - a) + 255 * a).astype(np.uint8)
    return img

# ---------------- static ----------------
def static(t, i, prev):
    r = np.random.default_rng(3000 + i)
    n = r.integers(0, 255, (H // 4, W // 4, 1), dtype=np.uint8).repeat(3, 2)
    n = np.asarray(Image.fromarray(n).resize((W, H), Image.NEAREST)).astype(np.float32)
    u = (t - T_D) / (T_E - T_D)
    bar = int((u * 2 % 1) * H)
    n[max(0, bar - 60):bar + 60] *= 1.4
    mix = n * min(1, 0.5 + u) + prev.astype(np.float32) * max(0, 0.5 - u)
    img = Image.fromarray(np.clip(mix * SCAN, 0, 255).astype(np.uint8))
    ImageDraw.Draw(img).text((80, 300), 'TRACKING', font=font(VT, 100), fill=(255, 255, 255), anchor='ls')
    return np.asarray(img)

# ---------------- diorama background ----------------
HOR = 1200
def build_set(buildings=True):
    r = np.random.default_rng(42)
    M = 40; SW, SH = W + 2 * M, H + 2 * M
    y = np.arange(SH)[:, None, None].astype(np.float32)
    c0, c1, c2 = np.array([18, 4, 42.]), np.array([110, 18, 110.]), np.array([255, 70, 140.])
    u = np.clip(y / (HOR + M), 0, 1)
    sky = np.where(u < 0.6, c0 + (c1 - c0) * (u / 0.6), c1 + (c2 - c1) * ((u - 0.6) / 0.4))
    arr = np.broadcast_to(sky, (SH, SW, 3)).copy()
    img = Image.fromarray(arr.astype(np.uint8)); d = ImageDraw.Draw(img)
    # paper stars
    for _ in range(45):
        sx, sy = int(r.integers(20, SW - 20)), int(r.integers(20, 760)); s = int(r.integers(5, 14))
        d.polygon([(sx, sy - s), (sx + s // 3, sy - s // 3), (sx + s, sy), (sx + s // 3, sy + s // 3),
                   (sx, sy + s), (sx - s // 3, sy + s // 3), (sx - s, sy), (sx - s // 3, sy - s // 3)], fill=(225, 225, 235))
    # sun with stripes
    cx, cy, R = SW // 2, HOR + M - 150, 330
    sun = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    for k in range(2 * R):
        yy = cy - R + k; v = k / (2 * R)
        half = int(math.sqrt(max(0, R * R - (yy - cy) ** 2)))
        col = (255, int(235 - 170 * v), int(90 + 70 * v), 255)
        gap = yy > cy - 60 and ((yy - (cy - 60)) % 46) < 8 + (yy - cy + 60) // 22
        if not gap: sd.line([cx - half, yy, cx + half, yy], fill=col)
    img.paste(sun, (0, 0), sun); d = ImageDraw.Draw(img)
    # cardboard skyline with paper edges
    if buildings:
        x = 0
        while x < SW:
            bw = int(r.integers(90, 200)); bh = int(r.integers(160, 470))
            top = HOR + M - bh
            d.rectangle([x, top, x + bw, HOR + M], fill=(26, 9, 50), outline=(240, 230, 210), width=5)
            for wy in range(top + 25, HOR + M - 20, 42):
                for wx in range(x + 18, x + bw - 25, 36):
                    if r.random() < 0.45: d.rectangle([wx, wy, wx + 14, wy + 20], fill=(255, 220, 90))
            x += bw - int(r.integers(0, 20))
    # floor + neon grid
    d.rectangle([0, HOR + M, SW, SH], fill=(14, 0, 30))
    d.line([0, HOR + M, SW, HOR + M], fill=(240, 230, 210), width=6)
    return img, M

def draw_grid(img, M, phase=0.0):
    d = ImageDraw.Draw(img); SW, SH = img.size; vx = SW // 2; hy = HOR + M
    for k in range(-14, 15):
        d.line([vx + k * 30, hy, vx + k * 260, SH], fill=PINK, width=3)
    for j in range(12):
        z = (j + phase) / 12
        yy = hy + (SH - hy) * z ** 2.2
        d.line([0, yy, SW, yy], fill=PINK, width=3)

# ---------------- puppet ----------------
class Puppet:
    S = 0.8
    def __init__(self):
        cut = Image.open(WORK + 'cut_Tian_Foto_4.png').convert('RGBA')
        P = cut.resize((int(cut.width * self.S), int(cut.height * self.S)), Image.LANCZOS)
        pw, ph = P.size
        r = np.random.default_rng(9)
        tex = np.asarray(Image.fromarray((r.random((ph // 4, pw // 4)) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC)).astype(np.float32) / 255
        a = np.asarray(P).astype(np.float32)
        a[..., :3] *= (0.93 + 0.1 * tex)[..., None]
        # posterize slightly -> handmade feel
        a[..., :3] = np.round(a[..., :3] / 12) * 12
        P = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        alpha = P.split()[3]
        def ell(c, ax):
            m = Image.new('L', P.size, 0)
            ImageDraw.Draw(m).ellipse([c[0] - ax[0], c[1] - ax[1], c[0] + ax[0], c[1] + ax[1]], fill=255)
            return m
        headm = ImageChops.multiply(ell((374, 264), (142, 214)), alpha)
        jm = np.array(ell((370, 378), (114, 92))); jm[:357] = 0; jm[:, :300] = 0; jm[:, 442:] = 0
        jawm = ImageChops.multiply(Image.fromarray(jm), headm)
        self.P = P
        self.head = P.copy(); self.head.putalpha(ImageChops.subtract(headm, jawm))
        self.jaw = P.copy(); self.jaw.putalpha(jawm)
        self.dark = Image.new('RGBA', P.size, (30, 8, 6, 255)); self.dark.putalpha(jawm)
        self.size = P.size

    def render(self, head_ang, d):
        pw, ph = self.size
        c = Image.new('RGBA', self.size, (0, 0, 0, 0)); c.alpha_composite(self.P)
        hc = Image.new('RGBA', self.size, (0, 0, 0, 0))
        hc.alpha_composite(self.dark); hc.alpha_composite(self.head); hc.alpha_composite(self.jaw, (0, int(d)))
        dd = ImageDraw.Draw(hc)
        jd = ImageDraw.Draw(hc)
        for sx in (301, 441):                       # dummy seams move with the jaw
            jd.line([sx, 357 + int(d), sx, 445 + int(d)], fill=(25, 12, 10, 230), width=3)
        for bx, by in [(300, 360), (442, 360)]:     # hinge bolts
            dd.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(165, 165, 175, 255), outline=(35, 35, 40, 255), width=3)
            dd.line([bx - 5, by, bx + 5, by], fill=(35, 35, 40, 255), width=3)
        hc = hc.rotate(head_ang, resample=Image.BICUBIC, center=(374, 480))
        c.alpha_composite(hc)
        # paper border + shadow
        M = 40
        full = Image.new('RGBA', (pw + 2 * M, ph + 2 * M), (0, 0, 0, 0)); full.alpha_composite(c, (M, M))
        a = full.split()[3]
        small = a.resize((full.width // 4, full.height // 4), Image.BILINEAR).filter(ImageFilter.MaxFilter(5))
        border = small.resize(full.size, Image.BILINEAR).point(lambda v: 255 if v > 60 else 0)
        cream = Image.new('RGBA', full.size, (244, 236, 216, 255)); cream.putalpha(border)
        shadow = small.filter(ImageFilter.GaussianBlur(4)).resize(full.size, Image.BILINEAR).point(lambda v: int(v * 0.6))
        out = Image.new('RGBA', full.size, (0, 0, 0, 0)); out.alpha_composite(cream); out.alpha_composite(full)
        return out, shadow, M

def jaw_schedule():
    """per stop-frame (12 fps) jaw opening; also returns beep times"""
    r = np.random.default_rng(77); sched = {}; beeps = []
    for k in range(int(T_E * 12), int(T_F * 12) + 1):
        t = k / 12
        talking = any(a <= t < b for a, b in SPEECH)
        if talking and k % 2 == 0:
            sched[k] = float(r.integers(20, 38)); beeps.append(t)
        elif talking:
            sched[k] = float(r.integers(0, 5))
        else:
            sched[k] = 0.0
    return sched, beeps

def puppet_scene(t, i, ctx):
    k = int(t * 12)
    r = np.random.default_rng(7000 + k)
    bgimg, M = ctx['set']
    jx, jy = int(r.integers(-3, 4)), int(r.integers(-3, 4))
    frame = bgimg.crop((M + jx, M + jy, M + jx + W, M + jy + H)).convert('RGBA')
    g = frame.copy(); draw_grid(g, 0, 0); frame = g
    pup = ctx['puppet']
    head_ang = 5 * math.sin(k * 0.8) + r.uniform(-1.5, 1.5)
    out, shadow, PM = pup.render(head_ang, ctx['jaw'][k])
    rot = r.uniform(-0.9, 0.9)
    out = out.rotate(rot, resample=Image.BICUBIC); shadow = shadow.rotate(rot, resample=Image.BICUBIC)
    bob = 8 * math.sin(k * 0.6)
    px = W // 2 - out.width // 2 + int(r.integers(-4, 5)); py = 720 - PM + int(bob) + int(r.integers(-4, 5))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 255)); sh.putalpha(shadow)
    frame.alpha_composite(sh, (px + 24, py + 28))
    frame.alpha_composite(out, (px, py))
    d = ImageDraw.Draw(frame)
    for ax, ay, off in [(PM + 374, PM + 60, 0), (PM + 250, PM + 470, -230), (PM + 620, PM + 560, 120)]:   # marionette strings
        d.line([ax + px + off + int(r.integers(-6, 6)), 0, ax + px, ay + py], fill=(225, 225, 235, 190), width=2)
    # text cards
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    tj = (int(r.integers(-3, 4)), int(r.integers(-3, 4)))
    if 6.95 <= t < 8.5:
        ld.text((W // 2 + tj[0], 380 + tj[1]), 'NORMALMENTE:', font=font(BEBAS, 120), fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0), anchor='mm')
        if t >= 7.45:
            ld.text((W // 2 + tj[0], 570 + tj[1]), '1 AÑO.', font=font(ANTON, int(230 * pop(t, 7.45, 0.1, 0.2))), fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0), anchor='mm')
    if 8.75 <= t:
        ld.text((W // 2 + tj[0], 360 + tj[1]), 'ESTE BLACK FRIDAY:', font=font(BEBAS, 120), fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0), anchor='mm')
        if t >= T_PZOOM:
            glow_text(lay, (W // 2 + tj[0], 570 + tj[1]), '5 AÑOS.', font(ANTON, int(300 * pop(t, T_PZOOM, 0.1, 0.25))), YEL, PINK, 22, stroke=10)
    frame.alpha_composite(lay)
    img = np.asarray(frame.convert('RGB')).astype(np.float32) * r.uniform(0.95, 1.04)
    img = np.clip(img, 0, 255).astype(np.uint8)
    if t >= T_PZOOM:
        img = zoom(img, 1.14, 0.5, 0.4)
    return film(img, i, 0.9)

# ---------------- end card ----------------
def chrome_text(txt, fnt):
    bbox = fnt.getbbox(txt); tw, th = bbox[2] - bbox[0] + 60, bbox[3] - bbox[1] + 60
    mask = Image.new('L', (tw, th), 0); ImageDraw.Draw(mask).text((30 - bbox[0], 30 - bbox[1]), txt, font=fnt, fill=255)
    y = np.linspace(0, 1, th)[:, None]
    top = np.array([230, 246, 255.]); mid = np.array([70, 150, 220.]); hor = np.array([255, 255, 255.])
    lo1 = np.array([60, 25, 10.]); lo2 = np.array([235, 150, 60.]); lo3 = np.array([255, 225, 160.])
    def lerp(a, b, u): return a + (b - a) * u[..., None]
    g = np.where((y < 0.52)[..., None], lerp(top, mid, np.clip(y / 0.52, 0, 1)),
                 np.where((y < 0.56)[..., None], hor, np.where((y < 0.75)[..., None], lerp(lo1, lo2, np.clip((y - 0.56) / 0.19, 0, 1)), lerp(lo2, lo3, np.clip((y - 0.75) / 0.25, 0, 1)))))
    g = np.broadcast_to(g, (th, tw, 3)).astype(np.uint8)
    face = Image.fromarray(g).convert('RGBA'); face.putalpha(mask)
    outline = Image.new('RGBA', (tw, th), (40, 0, 60, 255)); outline.putalpha(mask.filter(ImageFilter.MaxFilter(9)))
    glow = Image.new('RGBA', (tw, th), PINK + (255,)); glow.putalpha(mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(20)))
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    out.alpha_composite(glow); out.alpha_composite(glow); out.alpha_composite(outline); out.alpha_composite(face)
    return out

def end_card(t, i, ctx):
    u = t - T_F
    bgimg, M = ctx['set_end']
    frame = bgimg.crop((M, M, M + W, M + H)).convert('RGBA')
    draw_grid(frame, 0, (u * 1.6) % 1)
    ch = ctx['chrome']
    sc = 1 + 0.25 * max(0, 1 - u / 0.22)
    c2 = ch.resize((int(ch.width * sc), int(ch.height * sc)), Image.BICUBIC)
    frame.alpha_composite(c2, (W // 2 - c2.width // 2, 640 - c2.height // 2))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if u >= 0.3:
        glow_text(lay, (W // 2, 990), 'SHERPAS', font(MONO, 104), (255, 225, 245), PINK, 16)
        glow_text(lay, (W // 2, 1115), 'FINANCIEROS', font(MONO, 74), (255, 225, 245), PINK, 14)
    if u >= 0.55:
        ImageDraw.Draw(lay).text((W // 2, 1260), 'HASTA EL VIERNES 27 DE NOVIEMBRE', font=font(BEBAS, 78), fill=(255, 255, 255), stroke_width=5, stroke_fill=(30, 0, 50), anchor='mm')
    frame.alpha_composite(lay)
    img = np.asarray(frame.convert('RGB'))
    if u < 2 / FPS: img = np.clip(img.astype(np.float32) * 0.3 + 180, 0, 255).astype(np.uint8)
    img = vhs(img, i, 0.6)
    # CRT power-off
    if t > T_END - 0.3:
        v = (t - (T_END - 0.3)) / 0.3
        hh = max(4, int(H * (1 - v / 0.6))) if v < 0.6 else 4
        ww = W if v < 0.6 else max(4, int(W * (1 - (v - 0.6) / 0.4)))
        small = Image.fromarray(img).resize((ww, hh), Image.BILINEAR)
        canvas = Image.new('RGB', (W, H), (0, 0, 0))
        bright = Image.eval(small, lambda p: min(255, int(p * (1 + v * 2))))
        canvas.paste(bright, (W // 2 - ww // 2, H // 2 - hh // 2)); img = np.asarray(canvas)
    return img

# ---------------- audio ----------------
def tone_saw(f, n):
    t = np.arange(n) / SR; return 2 * ((t * f) % 1) - 1

def fft_filter(x, lo=0, hi=None):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    m = (fr >= lo) & ((fr <= hi) if hi else True); X[~m] = 0
    return np.fft.irfft(X, len(x))

def env(n, a=0.005, dcy=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / dcy)

def add(buf, t0, sig, g=1.0):
    i0 = int(t0 * SR); i1 = min(len(buf), i0 + len(sig))
    if i0 < len(buf): buf[i0:i1] += sig[:i1 - i0] * g

def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / 0.04); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.12)

def snare(r):
    n = int(0.3 * SR); t = np.arange(n) / SR
    s = fft_filter(r.normal(0, 1, n), 1200, 8000) * np.exp(-t / 0.09) * 0.8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
    return s

def hat(r):
    n = int(0.06 * SR); return fft_filter(r.normal(0, 1, n), 7000) * np.exp(-np.arange(n) / SR / 0.015)

def impact(r, dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 38 + 90 * np.exp(-t / 0.15); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.5) + fft_filter(r.normal(0, 1, n), 80, 3000) * np.exp(-t / 0.08) * 0.6

def stamp(r):
    n = int(0.18 * SR); t = np.arange(n) / SR
    return fft_filter(r.normal(0, 1, n), 200, 4000) * np.exp(-t / 0.02) * 0.9 + np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.06)

def whoosh(r, dur=0.35):
    n = int(dur * SR); x = r.normal(0, 1, n); out = np.zeros(n); seg = n // 8
    for k in range(8):
        lo = 300 + k * 600; out[k * seg:(k + 1) * seg] = fft_filter(x[k * seg:(k + 1) * seg], lo, lo + 1500)
    return out * np.sin(np.linspace(0, np.pi, n)) ** 2

def beep(f):
    n = int(0.07 * SR); t = np.arange(n) / SR
    return np.sign(np.sin(2 * np.pi * f * t)) * 0.35 * np.minimum(1, (n - np.arange(n)) / 400)

def music(total):
    r = np.random.default_rng(5); bpm = 112; beat = 60 / bpm; n = int(total * SR)
    bass = np.zeros(n); drums = np.zeros(n); pad = np.zeros(n)
    notes = [55, 55, 110, 55, 65.41, 55, 49, 82.41]
    t = 0.0; k = 0
    while t < total:
        sig = tone_saw(notes[k % 8], int(beat / 2 * SR)) * env(int(beat / 2 * SR), 0.003, 0.18)
        add(bass, t, sig); t += beat / 2; k += 1
    bass = fft_filter(bass, 0, 900)
    t = 0.0; b = 0
    while t < total:
        add(drums, t, kick(), 0.9)
        if b % 2 == 1: add(drums, t, snare(r), 0.55)
        add(drums, t + beat / 2, hat(r), 0.25)
        t += beat; b += 1
    for f in (220, 261.63, 329.63):
        for det in (0.997, 1.003): pad += tone_saw(f * det, n)
    pad = fft_filter(pad, 0, 1400) * 0.06 * np.minimum(1, np.arange(n) / SR / 0.6)
    return bass * 0.35, drums, pad

def tape_stop(x, start, dur):
    i0 = int(start * SR); n = int(dur * SR)
    seg = x[i0:i0 + n].copy(); pos = np.cumsum(np.linspace(1, 0, n)); pos = np.clip(pos, 0, len(seg) - 1)
    x[i0:i0 + n] = np.interp(pos, np.arange(len(seg)), seg) * np.linspace(1, 0.3, n)
    return x

def build_audio(beeps, path):
    total = T_END + 0.2; n = int(total * SR); r = np.random.default_rng(11)
    bass, drums, pad = music(total)
    t = np.arange(n) / SR
    # music gain envelope
    gm = np.zeros(n)
    gm[(t >= T_B) & (t < T_C)] = 0.32
    gm[(t >= T_E) & (t < T_F)] = 0.55
    gm[(t >= T_F)] = 0.7
    gp = np.where(t < T_B, 0.8, 0) + gm * 0.6
    gb = np.where(t < T_B, 0, 1) * gm
    mus = (bass + drums) * gb + pad * (gp + 0.2 * (t < T_B))
    mus = tape_stop(mus, T_END - 0.45, 0.45)
    sfx = np.zeros(n)
    add(sfx, 0.07, impact(r, 1.3), 0.9); add(sfx, 0.07, stamp(r), 0.6); add(sfx, 0.45, stamp(r), 0.8)
    add(sfx, T_ZOOM - 0.18, whoosh(r), 0.5); add(sfx, T_ZOOM, stamp(r), 0.5)
    add(sfx, T_C, impact(r, 1.5), 1.0)
    for dt in (0.12, 0.45, 0.85): add(sfx, T_C + dt, stamp(r), 0.7)
    stn = int((T_E - T_D) * SR); add(sfx, T_D, fft_filter(r.normal(0, 1, stn), 500, 9000) * 0.25)
    for tb in (6.95, 7.45, 8.75): add(sfx, tb, stamp(r), 0.6)
    add(sfx, T_PZOOM, impact(r, 1.0), 0.9)
    for tb in beeps: add(sfx, tb, beep(float(r.choice([520, 660, 780, 880]))), 0.5)
    add(sfx, T_F, impact(r, 1.2), 0.8)
    zn = int(0.3 * SR); zt = np.arange(zn) / SR
    add(sfx, T_END - 0.3, np.sin(2 * np.pi * np.cumsum(2500 * np.exp(-zt / 0.08) + 80) / SR) * 0.3)
    # voice
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(SRC0), '-i', V1, '-t', str(T_C - T_B),
                          '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
    v = fft_filter(v, 90, 9000); v = v / (np.abs(v).max() + 1e-9) * 0.9
    fade = int(0.03 * SR); v[-fade:] *= np.linspace(1, 0, fade)
    voice = np.zeros(n); add(voice, T_B, np.tanh(v * 1.6) * 0.85)
    mix = mus * 0.55 + sfx * 0.6 + voice
    mix = np.tanh(mix * 1.1) * 0.95
    st = np.stack([mix, mix], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())

# ---------------- main ----------------
def make_frame(i, ctx):
    t = i / FPS
    if t < T_B:
        return chapter_card(t, i)
    if t < T_C:
        fi = min(int(round((t - T_B) * FPS)), len(ctx['foot']) - 1)
        img = grade(ctx['foot'][fi])
        img = zoom(img, zoom_at(t), *ZC)
        ctx['last'] = img
        img = vhs(img, i)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); osd(lay, i); subs_layer(lay, t)
        return comp(img, lay)
    if t < T_D:
        if 'freeze_base' not in ctx:
            fi = len(ctx['foot']) - 1
            ctx['freeze_base'] = zoom(grade(ctx['foot'][min(fi, int(round((T_C - T_B) * FPS)) - 1)]), zoom_at(T_C - 0.01), *ZC)
        img = freeze(ctx['freeze_base'], t, i); ctx['last_freeze'] = img; return img
    if t < T_E:
        if 'last_freeze' not in ctx: ctx['last_freeze'] = freeze(make_freeze_base(ctx), T_D - 0.01, i)
        return static(t, i, ctx['last_freeze'])
    if t < T_F:
        return puppet_scene(t, i, ctx)
    return end_card(t, i, ctx)

def make_freeze_base(ctx):
    fi = min(len(ctx['foot']) - 1, int(round((T_C - T_B) * FPS)) - 1)
    ctx['freeze_base'] = zoom(grade(ctx['foot'][fi]), zoom_at(T_C - 0.01), *ZC)
    return ctx['freeze_base']

def setup():
    ctx = {'foot': load_footage(), 'set': build_set(True), 'set_end': build_set(False), 'puppet': Puppet()}
    ctx['jaw'], ctx['beeps'] = jaw_schedule()
    ctx['chrome'] = chrome_text('5 AÑOS', font(ANTON, 330))
    make_freeze_base(ctx)
    return ctx

if __name__ == '__main__':
    ctx = setup()
    if len(sys.argv) > 2 and sys.argv[1] == '--stills':
        import os; os.makedirs(STILLS, exist_ok=True)
        for ts in sys.argv[2].split(','):
            i = int(round(float(ts) * FPS))
            Image.fromarray(make_frame(i, ctx)).save(f'{STILLS}s_{float(ts):05.2f}.jpg', quality=85)
        sys.exit()
    import os; os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wav = WORK + 'test_audio.wav'; build_audio(ctx['beeps'], wav)
    vid = WORK + 'test_video.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(np.ascontiguousarray(make_frame(i, ctx)).tobytes())
        if i % 60 == 0: print('frame', i, '/', N, flush=True)
    p.stdin.close(); p.wait()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', OUT], check=True)
    print('OK', OUT)
