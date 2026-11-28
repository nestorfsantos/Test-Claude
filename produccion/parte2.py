"""Parte 2: 3 opciones x (imagen estática 1080x1350 + video b-roll 9:16).
Uso: python3 -I parte2.py static            -> las 3 imágenes
     python3 -I parte2.py broll <1|2|3> [--stills t,..]
"""
import sys, math
sys.path.insert(0, '/home/user/prod/scripts')
from lib80s import *
from reels import ant, ANT_LABELS, laser_extra

OUT = '/home/user/Test-Claude/renders/parte2/'
BENEFITS = ['METODOLOGÍA SIEMPRE ACTUALIZADA', 'CALCULADORAS CON INTELIGENCIA ARTIFICIAL', 'OPORTUNIDADES DE INVERSIÓN FILTRADAS',
            'PROFES, CLASES Y FINANZAS EMOCIONALES', 'COMUNIDAD, EVENTOS Y PARCHES EN COLOMBIA']
SW_, SH_ = 1080, 1350

# ---------------- helpers for the static size ----------------
def grain_any(img, seed=1, amt=12, vig=0.35):
    a = np.asarray(img.convert('RGB')).astype(np.float32); h, w = a.shape[:2]; r = np.random.default_rng(seed)
    g = r.normal(0, amt, (h // 3 + 1, w // 3 + 1, 1)).repeat(3, 0).repeat(3, 1)[:h, :w]
    xx = np.linspace(-1, 1, w)[None, :]; yy = np.linspace(-1, 1, h)[:, None]
    v = (1 - vig * np.clip((xx ** 2 + yy ** 2) / 1.7, 0, 1) ** 1.4)[..., None]
    a = (a + g) * v
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(14):
        cx, cy = int(r.integers(0, w)), int(r.integers(0, h)); rr = int(r.integers(2, 6)); c = int(r.choice([15, 235]))
        d.ellipse([cx - rr, cy - rr // 2, cx + rr, cy + rr // 2], fill=(c, c, c))
    return im

def scanlines_any(img, amt=0.9):
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    a *= np.where((np.arange(a.shape[0])[:, None] // 3) % 2 == 0, amt, 1.0)[..., None]
    sh = 4; out = a.copy(); out[..., 0] = np.roll(a[..., 0], sh, 1); out[..., 2] = np.roll(a[..., 2], -sh, 1)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def puppet_still(p, ang=2.0, d=0.0, scale=1.0):
    spr, sh, M = p.render(ang, d)
    if scale != 1:
        spr = spr.resize((int(spr.width * scale), int(spr.height * scale)), Image.LANCZOS); sh = sh.resize(spr.size, Image.LANCZOS)
    return spr, sh

def strike(d, box, col=(230, 20, 30), w=22):
    x0, y0, x1, y1 = box; d.line([x0 - 10, (y0 + y1) / 2 + 18, x1 + 10, (y0 + y1) / 2 - 18], fill=col, width=w)

def bg_set_crop(kind, h=SH_, yoff=300):
    img, M = build_set(kind); return img.crop((M, M + yoff, M + SW_, M + yoff + h)).convert('RGBA')

# ======================= STATIC 1: «Capítulo cinco: la oferta» =======================
def static1():
    im = Image.new('RGBA', (SW_, SH_), (10, 8, 6, 255)); d = ImageDraw.Draw(im)
    # Tian cutout, graded, right side
    cut = Image.open(WORK + 'cut_Tian_Foto_4.png').convert('RGBA')
    cut = cut.resize((int(cut.width * 0.82), int(cut.height * 0.82)), Image.LANCZOS)
    rgb = Image.fromarray(grade(np.asarray(cut.convert('RGB')), sat=1.1)); rgb.putalpha(cut.split()[3]); cut = rgb
    im.alpha_composite(cut, (SW_ - cut.width + 230, SH_ - cut.height + 90))
    # yellow side bar + chapter
    d.rectangle([0, 0, 22, SH_], fill=YEL)
    d.text((70, 95), 'CAPÍTULO CINCO', font=font(BEBAS, 70), fill=(240, 236, 225), anchor='ls')
    d.line([70, 112, 400, 112], fill=(240, 236, 225), width=4)
    d.text((64, 270), 'LA OFERTA', font=font(ANTON, 170), fill=YEL, anchor='ls')
    d.text((70, 360), 'NORMALMENTE:', font=font(BEBAS, 72), fill=WHITE, anchor='ls', stroke_width=5, stroke_fill=(10, 8, 6))
    bb = d.textbbox((70, 480), '1 AÑO.', font=font(ANTON, 120), anchor='ls'); d.text((70, 480), '1 AÑO.', font=font(ANTON, 120), fill=WHITE, anchor='ls', stroke_width=5, stroke_fill=(10, 8, 6))
    strike(d, bb)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); glow_text(lay, (64, 815), '5 AÑOS', font(ANTON, 250), YEL, PINK, 18, anchor='ls'); im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    d.text((70, 565), 'ESTE BLACK FRIDAY:', font=font(BEBAS, 72), fill=WHITE, anchor='ls', stroke_width=6, stroke_fill=(10, 8, 6))

    d.text((70, 872), 'DE SHERPAS FINANCIEROS', font=font(BEBAS, 64), fill=WHITE, anchor='ls', stroke_width=5, stroke_fill=(10, 8, 6))
    for k, b in enumerate(BENEFITS):
        y = 945 + k * 58
        d.rectangle([70, y - 34, 112, y + 6], fill=YEL); d.text((91, y - 14), str(k + 1), font=font(ANTON, 34), fill=BLACK, anchor='mm')
        d.text((130, y), b, font=fit_font(BEBAS, b, 46, 560), fill=(240, 236, 225), anchor='ls', stroke_width=3, stroke_fill=(10, 8, 6))
    d.rectangle([0, SH_ - 105, SW_, SH_], fill=YEL)
    d.text((SW_ // 2, SH_ - 52), 'SOLO HASTA EL VIERNES 27 DE NOVIEMBRE', font=font(ANTON, 58), fill=BLACK, anchor='mm')
    return grain_any(im, 11)

# ======================= STATIC 2: «Rebobina» (carátula VHS) =======================
def static2():
    im = bg_set_crop('end', SH_, 260); d = ImageDraw.Draw(im); draw_grid(im, 0.3, hor=1200 - 260)
    d = ImageDraw.Draw(im)
    # rainbow stripes on the left like an 80s tape sleeve
    for k, c in enumerate([(255, 60, 60), (255, 150, 40), (255, 220, 40), (60, 200, 120), (60, 140, 255)]):
        d.polygon([(0, 380 + k * 34), (SW_, 120 + k * 34), (SW_, 148 + k * 34), (0, 408 + k * 34)], fill=c + (200,))
    d.rectangle([0, 0, SW_, 96], fill=(10, 8, 20, 255))
    d.text((SW_ // 2, 50), 'SHERPAS FINANCIEROS PRESENTA', font=font(BEBAS, 58), fill=(240, 236, 225), anchor='mm')
    p = Puppet('foto4', sunglasses=True, scale=0.62)
    spr, sh = puppet_still(p, 3, 0)
    paste_paper(im, spr, SW_ - spr.width + 30, SH_ - spr.height + 120, sh)
    ch = chrome_text('5 AÑOS', font(ANTON, 260)); im.alpha_composite(ch, (30, 170))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    glow_text(lay, (80, 560), 'REBOBINA', font(MONO, 74), (255, 225, 245), PINK, 14, anchor='ls')
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.text((80, 650), 'EDICIÓN BLACK FRIDAY', font=font(BEBAS, 64), fill=YEL, anchor='ls', stroke_width=4, stroke_fill=(30, 0, 50))
    d.rounded_rectangle([70, 700, 600, 1120], radius=26, fill=(10, 4, 30, 215), outline=CREAM, width=4)
    d.text((100, 760), 'INCLUYE 5 AÑOS DE:', font=font(BEBAS, 54), fill=WHITE, anchor='ls')
    for k, b in enumerate(['METODOLOGÍA ACTUALIZADA', 'CALCULADORAS CON I.A.', 'INVERSIONES FILTRADAS', 'PROFES Y FINANZAS EMOCIONALES', 'COMUNIDAD Y PARCHES']):
        d.text((100, 830 + k * 60), '▸ ' + b if False else '> ' + b, font=fit_font(VT, '> ' + b, 52, 480), fill=(120, 230, 255), anchor='ls')
    # sticker
    cx, cy, R = 890, 1120, 125
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(255, 212, 0, 255), outline=BLACK, width=6)
    d.text((cx, cy - 45), 'ANTES', font=font(BEBAS, 44), fill=BLACK, anchor='mm')
    bb = d.textbbox((cx, cy + 5), '1 AÑO', font=font(ANTON, 64), anchor='mm'); d.text((cx, cy + 5), '1 AÑO', font=font(ANTON, 64), fill=BLACK, anchor='mm'); strike(d, bb, w=12)
    d.text((cx, cy + 62), 'AHORA 5', font=font(ANTON, 50), fill=(200, 0, 60), anchor='mm')
    d.rectangle([0, SH_ - 110, SW_, SH_], fill=(10, 8, 20, 255))
    d.text((60, SH_ - 55), 'SP · HI-FI · 5 AÑOS', font=font(VT, 52), fill=(240, 236, 225), anchor='lm')
    d.text((SW_ - 50, SH_ - 55), 'SOLO HASTA EL 27 NOV', font=font(ANTON, 54), fill=YEL, anchor='rm')
    return grain_any(scanlines_any(im, 0.93), 12, 8)

# ======================= STATIC 3: «El ataque de los gastos hormiga» (póster B) =======================
def static3():
    im = bg_set_crop('night', SH_, 380); d = ImageDraw.Draw(im)
    rob = Puppet('foto4', robot=True, scale=0.6)
    spr, sh = puppet_still(rob, -3, 22)
    g = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([180, 330, 900, 1150], fill=(255, 30, 60, 90)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    paste_paper(im, spr, SW_ // 2 - spr.width // 2, 380, sh)
    for lb, x, y, sc, fl in [(ANT_LABELS[0], -60, 1000, 0.62, False), (ANT_LABELS[1], 640, 960, 0.62, True), (ANT_LABELS[2], 700, 330, 0.5, True)]:
        a, ash, M = ant(lb, 0, sc, fl); paste_paper(im, a, x, y, ash)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    text(lay, (SW_ // 2, 70), 'ESTE BLACK FRIDAY... LA PLATA CONTRAATACA', fit_font(BEBAS, 'ESTE BLACK FRIDAY... LA PLATA CONTRAATACA', 60, 1000), WHITE, 4)
    text(lay, (SW_ // 2, 150), 'EL ATAQUE DE', font(BEBAS, 80), WHITE, 5)
    drip_text(lay, (SW_ // 2, 255), 'LOS GASTOS HORMIGA', fit_font(ANTON, 'LOS GASTOS HORMIGA', 140, 1020), seed=4)
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.rectangle([0, SH_ - 250, SW_, SH_], fill=(6, 2, 14, 235))
    d.text((SW_ // 2, SH_ - 205), '5 AÑOS DE SHERPAS FINANCIEROS  ·  NORMALMENTE: 1', font=fit_font(ANTON, '5 AÑOS DE SHERPAS FINANCIEROS  ·  NORMALMENTE: 1', 56, 1000), fill=YEL, anchor='mm')
    credits = 'ARMAS: METODOLOGÍA ACTUALIZADA · CALCULADORAS CON I.A. · INVERSIONES FILTRADAS · PROFES · FINANZAS EMOCIONALES · COMUNIDAD Y PARCHES'
    words = credits.split(' '); lines = ['']
    for wd in words:
        if font(BEBAS, 38).getlength(lines[-1] + ' ' + wd) > 980: lines.append(wd)
        else: lines[-1] = (lines[-1] + ' ' + wd).strip()
    for k, ln in enumerate(lines): d.text((SW_ // 2, SH_ - 145 + k * 40), ln, font=font(BEBAS, 38), fill=(220, 215, 205), anchor='mm')
    d.text((SW_ // 2, SH_ - 40), 'ESTRENO: SOLO HASTA EL VIERNES 27 DE NOVIEMBRE', font=fit_font(ANTON, 'ESTRENO: SOLO HASTA EL VIERNES 27 DE NOVIEMBRE', 50, 1000), fill=(255, 70, 70), anchor='mm')
    return grain_any(im, 13, 13)

# ======================= B-ROLL building blocks =======================
class SpeedClip(Clip):
    """muted footage with speed ramp / reverse and VHS OSD text"""
    def __init__(self, vid, a, dur, speed=1.0, reverse=False, osd_txt=None, osd_icon=None, counter=None, top=None, low=None, low_col=YEL, **kw):
        self.speed, self.reverse = speed, reverse
        super().__init__(vid, a, a + dur * speed, [], mute=True, snap=False, osd=False, **kw)
        self.dur = dur; self.osd_txt, self.osd_icon, self.counter, self.top, self.low, self.low_col = osd_txt, osd_icon, counter, top, low, low_col
    def base(self, t):
        if self.frames is None: self.load()
        n = len(self.frames); fi = int(t * self.speed * FPS)
        if self.reverse: fi = n - 1 - fi
        img = grade(self.frames[max(0, min(n - 1, fi))], tint=self.tint)
        return zoom(img, self.zoom_at(self.a + t), *self.zc)
    def frame(self, t, i):
        img = vhs(self.base(t), i, 1.3 if (self.speed > 1.5 or self.reverse) else 1.0)
        if self.speed > 1.5 or self.reverse:   # tape-speed artefacts
            r = np.random.default_rng(i); img = img.copy()
            for _ in range(3):
                y0 = int(r.integers(200, H - 200)); img[y0:y0 + 6] = 255 - img[y0:y0 + 6] // 3
        lay = new_layer(); d = ImageDraw.Draw(lay)
        if self.osd_txt:
            d.text((80, 300), self.osd_txt, font=font(VT, 100), fill=(255, 255, 255, 240), anchor='ls')
        if self.counter:
            a, b = self.counter; v = a + (b - a) * min(1, t / max(0.01, self.dur - 0.2))
            d.text((W - 80, 300), f'AÑO {v:0.1f}', font=font(VT, 90), fill=(255, 255, 255, 240), anchor='rs')
        if self.top: text(lay, (W // 2, 520), self.top[1], fit_font(ANTON, self.top[1], 150 * pop(t, self.top[0], 0.1, 0.2), 980), YEL, 10) if t >= self.top[0] else None
        if self.low and t >= self.low[0]:
            text(lay, (W // 2, 1330), self.low[1], fit_font(ANTON, self.low[1], 110 * pop(t, self.low[0], 0.1, 0.18), 980), self.low_col, 10)
        return comp(img, lay)
    def audio(self, A, t0):
        if self.speed > 1.5 or self.reverse: A.fxs('static', t0, 0.25, self.dur)

class KineticCard(Scene):
    """animated typography card. lines: list of (t0, text, font, size, col, y, effect)"""
    def __init__(self, dur, lines, bg='black', strike_at=None, music=0.5, look='film', setkind='end', sfx=()):
        self.dur, self.lines, self.bg, self.strike_at, self.music, self.look, self.setkind, self.sfx = dur, lines, bg, strike_at, music, look, setkind, list(sfx)
        self._set = None
    def frame(self, t, i):
        if self.bg == 'black': fr = Image.new('RGBA', (W, H), (10, 8, 6, 255))
        else:
            if self._set is None: self._set = build_set(self.setkind)
            bg, M = self._set; fr = bg.crop((M, M, M + W, M + H)).convert('RGBA'); draw_grid(fr, (t * 1.6) % 1)
        r = np.random.default_rng(i); jx, jy = int(r.integers(-2, 3)), int(r.integers(-2, 3))
        lay = new_layer()
        for (t0, txt, fn, size, col, y, eff) in self.lines:
            if t < t0: continue
            sc = pop(t, t0, 0.1, 0.25) if eff in ('pop', 'glow') else 1
            f = fit_font(fn, txt, size * sc, 1000)
            if eff == 'type':
                m = min(len(txt), int((t - t0) * 30)); txt = txt[:m]
            if eff == 'glow': glow_text(lay, (W // 2 + jx, y + jy), txt, f, col, PINK, 18, stroke=8)
            elif eff == 'chrome':
                ch = chrome_text(txt, font(ANTON, size)); s2 = pop(t, t0, 0.2, 0.25)
                ch = ch.resize((int(ch.width * s2), int(ch.height * s2))); lay.alpha_composite(ch, (W // 2 - ch.width // 2, int(y - ch.height // 2)))
            else: text(lay, (W // 2 + jx, y + jy), txt, f, col, 8 if self.bg != 'black' else 0)
        if self.strike_at and t >= self.strike_at[0]:
            ImageDraw.Draw(lay).line(self.strike_at[1], fill=(230, 20, 30), width=26)
        fr.alpha_composite(lay)
        img = np.asarray(fr.convert('RGB'))
        return film(img, i, 1.1) if self.look == 'film' else vhs(img, i, 0.7)
    def audio(self, A, t0):
        for (tt, txt, fn, size, col, y, eff) in self.lines:
            if eff == 'type':
                for c in range(len(txt)):
                    if txt[c] != ' ': A.fxs('type_click', t0 + tt + c / 30, 0.5)
            else: A.fxs('stamp', t0 + tt, 0.6)
        if self.strike_at: A.fxs('impact', t0 + self.strike_at[0], 0.7, 0.8)
        for tt, nm, g in self.sfx: A.fxs(nm, t0 + tt, g)

# ======================= B-ROLL 1: «Capítulo cinco» (Tarantino) =======================
def broll1():
    beat = 60 / 112
    s = [Chapter('CAPÍTULO CINCO', ['LA OFERTA'], 1.4, size=240, music=0.2),
         SpeedClip('V1', 0.1, 2.2, low=(0.3, 'NORMALMENTE: 1 AÑO'), low_col=WHITE, look='film', music=0.4),
         KineticCard(1.6, [(0.0, '1 AÑO', ANTON, 300, WHITE, 900, 'none')], strike_at=(0.45, [140, 960, 940, 860]), music=0.0),
         Freeze('V1', 5.6, 1.7, caption='ESTE BLACK FRIDAY: 5 AÑOS', zoomv=1.38, zc=(0.55, 0.53)),
    ]
    picks = [('V6', 12.2, 'METODOLOGÍA ACTUALIZADA'), ('V6', 9.2, 'CALCULADORAS CON I.A.'), ('V4', 4.4, 'INVERSIONES FILTRADAS'),
             ('V4', 8.3, 'PROFES Y FINANZAS EMOCIONALES'), ('V3', 12.4, 'COMUNIDAD Y PARCHES')]
    for k, (v, a, lb) in enumerate(picks):
        s.append(SpeedClip(v, a, beat * 3, top=(0.0, f'5 AÑOS DE'), low=(0.12, lb), flash_in=True, zooms=[(a + beat * 1.5, 1.15)], music=0.6))
    s += [KineticCard(2.2, [(0.0, 'HASTA EL VIERNES', ANTON, 150, YEL, 860, 'pop'), (0.35, '27 DE NOVIEMBRE', ANTON, 150, YEL, 1040, 'pop')], music=0.6),
          EndCard(2.6, extra=(0.9, '¡CHAO, PESCAOS!'))]
    return s, dict(bpm=112)

# ======================= B-ROLL 2: «Rebobina» (VHS) =======================
def broll2():
    s = [KineticCard(1.3, [(0.1, 'PLAY ▶' if False else 'PLAY', VT, 200, WHITE, 900, 'none'), (0.5, 'SHERPAS FINANCIEROS', BEBAS, 90, (120, 230, 255), 1060, 'type')], look='vhs', music=0.3),
         SpeedClip('V3', 6.5, 2.0, osd_txt='PLAY', low=(0.3, 'TU PLATA, HOY.'), low_col=WHITE, music=0.4),
         SpeedClip('V3', 6.5, 1.3, speed=3.0, reverse=True, osd_txt='◀◀ REW' if False else '<< REW', low=(0.1, 'ANTES: 1 AÑO'), low_col=WHITE, music=0.0),
         Static(0.2, 'TRACKING'),
         SpeedClip('V5', 3.0, 2.6, speed=4.0, osd_txt='>> FF x5', counter=(2026, 2031), low=(0.2, 'AHORA: 5 AÑOS'), music=0.5),
    ]
    chans = [('V6', 2.0, 'CH 01', 'METODOLOGÍA ACTUALIZADA'), ('V6', 9.6, 'CH 02', 'CALCULADORAS CON I.A.'), ('V4', 3.4, 'CH 03', 'INVERSIONES FILTRADAS'),
             ('V4', 11.7, 'CH 04', 'FINANZAS EMOCIONALES'), ('V3', 13.0, 'CH 05', 'COMUNIDAD Y PARCHES')]
    for v, a, ch, lb in chans:
        s.append(SpeedClip(v, a, 1.25, osd_txt=ch, low=(0.05, lb), music=0.55))
        s.append(Static(0.12, None))
    s += [KineticCard(2.4, [(0.0, '● REC', VT, 160, (255, 50, 50), 760, 'none'), (0.3, 'GRABA HASTA EL', ANTON, 130, WHITE, 960, 'pop'), (0.6, 'VIERNES 27 DE NOV.', ANTON, 130, YEL, 1120, 'pop')],
                      bg='set', look='vhs', music=0.6),
          EndCard(2.6, extra=(0.9, 'DALE PLAY EN EL LINK'))]
    return s, dict(bpm=118, seed=21)

# ======================= B-ROLL 3: «El ataque de los gastos hormiga» =======================
def ant_march(lbls, y0=1150, speed=420, start=-700, scale=0.6, flip=False, stage_on='front'):
    def f(fr, t, k, r, stage):
        if stage != stage_on: return
        for j, lb in enumerate(lbls):
            x = start + (speed * t) - j * 620 if not flip else W - start - (speed * t) + j * 620 - 400
            spr, sh, M = ant(lb, k + j, scale, flip)
            paste_paper(fr, spr, x, y0 + int(6 * math.sin(k + j)), sh)
    return f

class AntOverClip(SpeedClip):
    """real giant-ant footage with paper ants marching on top"""
    def __init__(self, *a, ants=(), **kw):
        super().__init__(*a, **kw); self.ants = ants
    def frame(self, t, i):
        img = super().frame(t, i); fr = Image.fromarray(img).convert('RGBA'); k = int(t * 12)
        for f in self.ants: f(fr, t, k, np.random.default_rng(k), 'front')
        return np.asarray(fr.convert('RGB'))

def broll3():
    green = (0.85, 1.05, 0.8)
    rob = Puppet('foto4', robot=True)
    pos = (540, 700); eye = (pos[0] - (rob.size[0] + 52) // 2 + 26 + rob.eye[0], pos[1] + rob.eye[1])
    s = [AntOverClip('V4', 0.1, 2.4, look='film', tint=green, top=(0.4, 'SUSCRIPCIONES. DOMICILIOS.'), low=(1.0, 'CUOTAS QUE NO PARAN.'), low_col=(255, 70, 70),
                     ants=[ant_march([ANT_LABELS[0]], 980, 520)], music=0.0),
         AntOverClip('V2', 1.0, 2.2, look='film', tint=green, low=(0.3, 'LOS GASTOS HORMIGA MUTARON.'), low_col=(255, 70, 70),
                     ants=[ant_march([ANT_LABELS[1], ANT_LABELS[2]], 1000, 600, flip=True)], music=0.0),
         KineticCard(1.8, [(0.1, 'EL ATAQUE DE', BEBAS, 110, WHITE, 820, 'none'), (0.5, 'LOS GASTOS HORMIGA', ANTON, 150, (210, 20, 30), 980, 'pop')], music=0.0,
                     sfx=[(0.0, 'thunder', 0.8)]),
         PuppetShot(2.6, 'night', rob, pos=pos, hide_puppet=lambda t: t < 0.5, beep=False,
                    extras=[ant_march([ANT_LABELS[0]], 1250, 300, start=650, scale=0.55, flip=False, stage_on='back'), laser_extra(1.3, eye, (900, 1350))],
                    cards=[dict(t0=0.6, kind='top1', text='ESTE BLACK FRIDAY...', y=330), dict(t0=1.4, kind='top2', text='LA PLATA CONTRAATACA.', col=YEL, glow=PINK, size=140, y=500, sfx='impact')],
                    music=0.5),
    ]
    s[-1].sfx_events = [(0.0, 'thunder', 0.8), (0.45, 'zap', 0.6), (1.3, 'laser', 0.9)]
    arms = [('V6', 9.2, 'ARMA 1', 'CALCULADORAS CON I.A.'), ('V6', 2.2, 'ARMA 2', 'METODOLOGÍA ACTUALIZADA'), ('V4', 4.4, 'ARMA 3', 'INVERSIONES FILTRADAS'),
            ('V4', 11.8, 'ARMA 4', 'PROFES Y FINANZAS EMOCIONALES'), ('V3', 13.0, 'ARMA 5', 'LA COMUNIDAD')]
    for v, a, lb, desc in arms:
        c = SpeedClip(v, a, 1.3, top=(0.0, lb), low=(0.1, desc), flash_in=True, music=0.6)
        s.append(c)
    s += [KineticCard(2.4, [(0.0, '5 AÑOS DE DEFENSA', ANTON, 140, YEL, 820, 'glow'), (0.5, 'NORMALMENTE ES 1.', BEBAS, 90, WHITE, 990, 'none'),
                            (1.0, 'SOLO HASTA EL VIERNES 27', ANTON, 100, (255, 70, 70), 1130, 'pop')], bg='set', setkind='city', music=0.6),
          EndCard(2.6, extra=(0.9, '¡CHAO, PESCAOS!'))]
    return s, dict(bpm=104, notes=(46.25, 46.25, 92.5, 46.25, 55, 46.25, 41.2, 69.3), chord=(185, 220, 277.2), seed=13)

def sfx_static_hook():
    pass

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == 'static':
        for k, fn in ((1, static1), (2, static2), (3, static3)):
            fn().convert('RGB').save(f'{OUT}opcion{k}_estatica.jpg', quality=92); print('OK static', k)
    else:
        k = int(sys.argv[2]); fn = {1: broll1, 2: broll2, 3: broll3}[k]; scenes, mk = fn()
        stills = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[3] == '--stills' else None
        render_reel(f'opcion{k}_broll', scenes, OUT, stills=stills, bpm=mk.get('bpm', 112), notes=mk.get('notes'), chord=mk.get('chord'), music_seed=mk.get('seed', 5))
