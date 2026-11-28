"""Builds a vertical (1080x1920) motion-comic video from a comic page + panel list."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance

W, H, FPS = 1080, 1920, 30
FG_W, FG_HMAX = 1000, 1150
BORDER = 10
SR = 44100

def ease(x):  # easeInOutCubic
    x = min(max(x, 0.0), 1.0)
    return 4*x*x*x if x < .5 else 1 - (-2*x + 2)**3 / 2

def ease_out_back(x):
    x = min(max(x, 0.0), 1.0); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3*(x-1)**3 + c1*(x-1)**2

def cover(img, w, h):
    s = max(w/img.width, h/img.height)
    r = img.resize((max(w, round(img.width*s)), max(h, round(img.height*s))), Image.BILINEAR)
    l, t = (r.width-w)//2, (r.height-h)//2
    return r.crop((l, t, l+w, t+h))

def make_bg(img):
    small = cover(img, W//4, H//4).filter(ImageFilter.GaussianBlur(10))
    bg = small.resize((W, H), Image.BILINEAR)
    return ImageEnhance.Brightness(bg).enhance(0.45)

def framed(fg):
    c = Image.new('RGB', (fg.width+2*BORDER, fg.height+2*BORDER), 'white')
    c.paste(fg, (BORDER, BORDER))
    return c

SHADOW_CACHE = {}
def paste_with_shadow(canvas, im, x, y):
    key = im.size
    if key not in SHADOW_CACHE:
        pad = 40
        sh = Image.new('L', (im.width+2*pad, im.height+2*pad), 0)
        ImageDraw.Draw(sh).rectangle((pad, pad, pad+im.width, pad+im.height), fill=170)
        SHADOW_CACHE[key] = (sh.filter(ImageFilter.GaussianBlur(18)), pad)
    sh, pad = SHADOW_CACHE[key]
    canvas.paste((0, 0, 0), (x-pad+8, y-pad+14), sh)
    canvas.paste(im, (x, y))

class Shot:
    """kind: intro | title | panel | pan | end"""
    def __init__(self, kind, src, box, dur, shake=None, sfx=None):
        self.kind, self.box, self.dur, self.shake, self.sfx = kind, box, dur, shake, sfx
        self.img = src.crop(box) if box else src
        self.bg = make_bg(self.img)

    def frame(self, t, page):
        k = self.kind
        canvas = self.bg.copy()
        p = t / self.dur
        if k == 'end':
            return self.end_frame(t, page)
        if k == 'pan':
            # window with aspect ~1.25, panning left -> right
            iw, ih = self.img.size
            ww = min(iw, int(ih*1.25))
            hold = 0.7
            q = ease((t-hold)/(self.dur-2*hold))
            x0 = q*(iw-ww)
            crop = self.img.crop((int(x0), 0, int(x0)+ww, ih))
            fw = FG_W; fh = round(fw*ih/ww)
        else:
            iw, ih = self.img.size
            z = 1 + 0.07*ease(p) if k != 'title' else 1.0
            cw, ch = iw/z, ih/z
            l, tp = (iw-cw)/2, (ih-ch)/2
            crop = self.img.crop((int(l), int(tp), int(l+cw), int(tp+ch)))
            if k == 'intro':
                s = min(FG_W/iw, 1700/ih)
            else:
                s = min(FG_W/iw, FG_HMAX/ih)
            fw, fh = round(iw*s), round(ih*s)
        # entrance animation
        scale = 1.0; dx = 0
        if k == 'title':
            scale = 0.35 + 0.65*ease_out_back(t/0.55)
            scale *= 1 + 0.02*math.sin(t*6)
        elif k in ('panel', 'pan'):
            e = ease(t/0.38)
            dx = int((1-e)*W*0.9)
            scale = 0.9 + 0.1*e
        rw, rh = max(2, round(fw*scale)), max(2, round(fh*scale))
        fg = framed(crop.resize((rw, rh), Image.LANCZOS if scale >= 1 else Image.BILINEAR))
        x = (W-fg.width)//2 + dx
        y = (H-fg.height)//2
        if self.shake and self.shake[0] <= t <= self.shake[1]:
            amp = 18*(1-(t-self.shake[0])/(self.shake[1]-self.shake[0]))
            x += int(random.uniform(-amp, amp)); y += int(random.uniform(-amp, amp))
        paste_with_shadow(canvas, fg, x, y)
        arr = np.asarray(canvas).astype(np.float32)
        # flash at shot start, fade from black in intro
        if k in ('panel', 'pan', 'title') and t < 0.18:
            a = 0.55*(1-t/0.18); arr = arr*(1-a) + 255*a
        if k == 'intro' and t < 0.5:
            arr *= t/0.5
        return arr.astype(np.uint8)

    def end_frame(self, t, page):
        canvas = self.bg.copy()
        fw = self.img.width; fh = self.img.height
        cut1, cut2 = int(fw*925/2043), int(fw*1597/2043)
        p1 = self.img.crop((0, 0, cut1, fh))          # QR + characters
        p2 = self.img.crop((cut1, 0, cut2, fh))       # message + phone
        p3 = self.img.crop((cut2, 0, fw, fh))         # logo
        w3, w2, w1 = 470, 940, 940
        h3, h2, h1 = round(w3*fh/p3.width), round(w2*fh/p2.width), round(w1*fh/p1.width)
        gap = (H - (h3+h2+h1+6*BORDER)) / 4
        ys = [gap, gap*2+h3+2*BORDER, gap*3+h3+h2+4*BORDER]
        items = [(p3, w3, h3, ys[0], 0.0), (p2, w2, h2, ys[1], 0.25), (p1, w1, h1, ys[2], 0.5)]
        for im, w, h, y, delay in items:
            e = ease_out_back((t-delay)/0.5)
            if t < delay: continue
            s = max(0.05, e)
            if im is p2 and t > 1.4:
                s *= 1 + 0.035*math.sin((t-1.4)*5)
            rw, rh = round(w*s), round(h*s)
            fg = framed(im.resize((rw, rh), Image.LANCZOS))
            paste_with_shadow(canvas, fg, (W-fg.width)//2, int(y + (h - rh)/2))
        arr = np.asarray(canvas).astype(np.float32)
        if t < 0.18:
            a = 0.55*(1-t/0.18); arr = arr*(1-a) + 255*a
        if t > self.dur-0.6:
            arr *= max(0, (self.dur-t)/0.6)
        return arr.astype(np.uint8)

# ---------- audio ----------
def bandnoise(n, lo, hi, rng):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1/SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n); return y/np.max(np.abs(y)+1e-9)

def sfx(kind, rng):
    if kind == 'whoosh':
        n = int(0.45*SR); tt = np.arange(n)/SR
        env = np.sin(np.pi*np.clip(tt/0.45, 0, 1))**2
        return 0.22*bandnoise(n, 500, 3500, rng)*env
    if kind == 'pop':
        n = int(0.35*SR); tt = np.arange(n)/SR
        f = 900*np.exp(-tt*9)+180
        return 0.35*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*10)
    if kind == 'spray':
        n = int(1.6*SR); tt = np.arange(n)/SR
        env = np.clip(tt/0.08, 0, 1)*np.clip((1.6-tt)/0.5, 0, 1)
        return 0.18*bandnoise(n, 2500, 9000, rng)*env*(1+0.15*np.sin(2*np.pi*13*tt))
    if kind == 'ding':
        n = int(1.2*SR); tt = np.arange(n)/SR
        return 0.25*(np.sin(2*np.pi*1318*tt)+0.5*np.sin(2*np.pi*1975*tt))*np.exp(-tt*4)
    return np.zeros(1)

def build(src_path, panels, out):
    page = Image.open(src_path).convert('RGB')
    shots = []
    for spec in panels:
        shots.append(Shot(spec['kind'], page, spec.get('box'), spec['dur'], spec.get('shake'), spec.get('sfx')))
    total = sum(s.dur for s in shots)
    rng = np.random.default_rng(1)
    audio = np.zeros(int((total+1)*SR))
    t0 = 0.0
    for s in shots:
        for name, at in (s.sfx or []):
            clip = sfx(name, rng); i = int((t0+at)*SR)
            audio[i:i+len(clip)] += clip[:len(audio)-i]
        t0 += s.dur
    audio = np.clip(audio, -1, 1)
    wav = out + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((audio*32767).astype(np.int16).tobytes())
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
           '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    random.seed(3)
    for s in shots:
        for i in range(int(round(s.dur*FPS))):
            pr.stdin.write(s.frame(i/FPS, page).tobytes())
    pr.stdin.close(); pr.wait()
    print('done', out, f'{total:.1f}s')
