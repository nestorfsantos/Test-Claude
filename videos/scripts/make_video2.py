"""v2: bubbles separated from the art, shown big one at a time with reading pauses."""
import math, random, subprocess, wave, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from make_video import (W, H, FPS, SR, BORDER, ease, ease_out_back, make_bg, framed,
                        paste_with_shadow, sfx, Shot)

BOTTOM_SAFE = 250      # leave room for platform UI
TOP_SAFE = 170
ART_MAX_H = 1000
ZOOM = 2.35
READ_CPS = 13.0        # characters per second
PX_PER_CHAR = 190.0

def ease_t(t, a, d):
    return ease((t-a)/d)

class Bubble:
    def __init__(self, path, box, focus=None, hold=None):
        self.img = Image.open(path).convert('RGBA')
        self.box = box
        self.focus = focus if focus is not None else (box[0]+box[2])/2
        a = np.asarray(self.img)
        inner = ndi.binary_erosion(a[..., 3] > 128, iterations=14)
        ink = int(((a[..., :3].min(2) < 120) & inner).sum())
        chars = ink / PX_PER_CHAR
        self.hold = hold if hold is not None else max(1.4, 0.9 + chars/READ_CPS)

class DialogShot:
    """Panel art (bubble-free) with camera following speakers; bubbles shown above the art."""
    IN, POP, OUT, MOVE = 0.45, 0.28, 0.22, 0.5

    def __init__(self, clean, orig, box, bubbles, fit=False, lead=0.6, tail=0.5,
                 shake=None, extra_sfx=None, min_dur=0):
        self.box, self.bubbles, self.fit, self.shake = box, bubbles, fit, shake
        x0, y0, x1, y1 = box
        self.panel = clean.crop(box)
        self.bg = make_bg(self.panel)
        pw, ph = self.panel.size
        if fit:
            self.s = W / pw
            self.win_w = pw
        else:
            self.s = min(ART_MAX_H, ph*ZOOM) / ph
            self.win_w = min(pw, W/self.s)
            if self.win_w == pw:
                self.s = W/pw
        self.disp_h = round(ph*self.s)
        self.art_top = H - BOTTOM_SAFE - self.disp_h
        self.zone = (TOP_SAFE, self.art_top - 40)
        # timeline
        t = self.IN + lead
        self.events = []
        for b in bubbles:
            self.events.append((t, b))
            t += self.MOVE*0.5 + self.POP + b.hold + self.OUT
        self.dur = max(t + tail, min_dur)
        self.sfx = [('whoosh', 0.0)] + [('pop', e[0] + self.MOVE*0.5) for e in self.events] + (extra_sfx or [])

    def cam_x(self, t):
        x0 = self.box[0]
        pw = self.panel.width
        def clampx(fx):
            return min(max(fx - x0 - self.win_w/2, 0), pw - self.win_w)
        if self.fit or not self.bubbles:
            return 0.0
        cur = clampx(self.bubbles[0].focus)
        for ts, b in self.events:
            nx = clampx(b.focus)
            cur = cur + (nx - cur)*ease_t(t, ts - 0.1, self.MOVE)
        return cur

    def frame(self, t, page):
        canvas = self.bg.copy()
        cx = self.cam_x(t)
        ph = self.panel.height
        z = 1 + 0.05*(t/self.dur) if self.fit else 1.0
        ww, wh = self.win_w/z, ph/z
        cx2 = cx + (self.win_w-ww)/2
        crop = self.panel.crop((int(cx2), int((ph-wh)/2), int(cx2+ww), int((ph+wh)/2)))
        e = ease(t/self.IN)
        dx = int((1-e)*W)
        art = crop.resize((W, self.disp_h), Image.LANCZOS)
        y = self.art_top
        if self.shake and self.shake[0] <= t <= self.shake[1]:
            amp = 20*(1-(t-self.shake[0])/(self.shake[1]-self.shake[0]))
            dx += int(random.uniform(-amp, amp)); y += int(random.uniform(-amp, amp))
        canvas.paste(art, (dx, y))
        # thin white frame lines top/bottom
        canvas.paste((255, 255, 255), (dx, y-BORDER, dx+W, y))
        canvas.paste((255, 255, 255), (dx, y+self.disp_h, dx+W, y+self.disp_h+BORDER))
        # bubble
        for ts, b in self.events:
            t_in = ts + self.MOVE*0.5
            t_out = t_in + self.POP + b.hold
            if not (t_in <= t <= t_out + self.OUT):
                continue
            if t < t_in + self.POP:
                sc = 0.2 + 0.8*ease_out_back((t-t_in)/self.POP); al = 1
            elif t > t_out:
                q = (t-t_out)/self.OUT; sc = 1 + 0.08*q; al = 1-q
            else:
                sc = 1 + 0.012*math.sin((t-t_in)*3); al = 1
            zt, zb = self.zone
            zh = zb - zt
            bw, bh = b.img.size
            base = min(960/bw, zh*0.92/bh, 3.0)
            rw, rh = max(2, round(bw*base*sc)), max(2, round(bh*base*sc))
            im = b.img.resize((rw, rh), Image.LANCZOS)
            if al < 1:
                a = np.asarray(im).copy(); a[..., 3] = (a[..., 3]*al).astype(np.uint8)
                im = Image.fromarray(a, 'RGBA')
            bx = (W-rw)//2 + dx
            by = zt + (zh-rh)//2
            canvas.paste(im, (bx, by), im)
        arr = np.asarray(canvas).astype(np.float32)
        if t < 0.15:
            a = 0.5*(1-t/0.15); arr = arr*(1-a) + 255*a
        return arr.astype(np.uint8)

class EndShot(Shot):
    def __init__(self, src, box, dur, cuts):
        super().__init__('end', src, box, dur, sfx=[('whoosh', 0), ('ding', 1.4)])
        self.cuts = cuts

    def end_frame(self, t, page):
        canvas = self.bg.copy()
        fw, fh = self.img.size
        c1, c2 = self.cuts
        p1 = self.img.crop((0, 0, c1, fh)); p2 = self.img.crop((c1, 0, c2, fh)); p3 = self.img.crop((c2, 0, fw, fh))
        w3, w2, w1 = 470, 960, 960
        h3, h2, h1 = [round(w*fh/p.width) for w, p in ((w3, p3), (w2, p2), (w1, p1))]
        tot = h3+h2+h1+6*BORDER
        if tot > H - 120:
            k = (H-120-6*BORDER)/(h3+h2+h1)
            w3, w2, w1, h3, h2, h1 = [round(v*k) for v in (w3, w2, w1, h3, h2, h1)]
            tot = h3+h2+h1+6*BORDER
        gap = (H - tot)/4
        ys = [gap, gap*2+h3+2*BORDER, gap*3+h3+h2+4*BORDER]
        for (im, w, h, y, delay) in [(p3, w3, h3, ys[0], 0), (p2, w2, h2, ys[1], .25), (p1, w1, h1, ys[2], .5)]:
            if t < delay: continue
            s = max(0.05, ease_out_back((t-delay)/0.5))
            if im is p2 and t > 1.4: s *= 1 + 0.035*math.sin((t-1.4)*5)
            fg = framed(im.resize((round(w*s), round(h*s)), Image.LANCZOS))
            paste_with_shadow(canvas, fg, (W-fg.width)//2, int(y + (h-round(h*s))/2))
        arr = np.asarray(canvas).astype(np.float32)
        if t < 0.18: a = 0.55*(1-t/0.18); arr = arr*(1-a)+255*a
        if t > self.dur-0.6: arr *= max(0, (self.dur-t)/0.6)
        return arr.astype(np.uint8)

def render(shots, page, out):
    total = sum(s.dur for s in shots)
    rng = np.random.default_rng(1)
    audio = np.zeros(int((total+2)*SR))
    t0 = 0
    for s in shots:
        for name, at in (s.sfx or []):
            clip = sfx(name, rng)
            if name == 'pop' and isinstance(s, DialogShot): clip = clip*0.45
            i = int((t0+at)*SR); audio[i:i+len(clip)] += clip[:max(0, len(audio)-i)]
        t0 += s.dur
    wav = out + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(audio, -1, 1)*32767).astype(np.int16).tobytes())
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
