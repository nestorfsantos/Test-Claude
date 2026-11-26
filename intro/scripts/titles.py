"""Render neon 80s title overlays (1080x1920 transparent PNGs)."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import os, sys

F = sys.argv[1]           # fonts dir
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
MONO = f"{F}/Monoton-Regular.ttf"; VT = f"{F}/VT323-Regular.ttf"
AW = f"{F}/Audiowide-Regular.ttf"; PAC = f"{F}/Pacifico-Regular.ttf"
PINK = (255, 60, 200); CYAN = (40, 240, 255); YEL = (255, 225, 90); WHITE = (255, 255, 255)

def canvas(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def fit(text, path, max_w, size):
    while size > 10:
        f = ImageFont.truetype(path, size)
        if f.getbbox(text)[2] - f.getbbox(text)[0] <= max_w: return f
        size -= 2
    return f

def neon(img, text, path, size, y, color, core=WHITE, glow=3, max_w=960, x=None, stroke=0):
    f = fit(text, path, max_w, size)
    bb = f.getbbox(text); tw = bb[2] - bb[0]
    xx = (W - tw) // 2 - bb[0] if x is None else x
    for radius, alpha in ((28, 200), (12, 230), (4, 255))[:glow]:
        layer = canvas(); d = ImageDraw.Draw(layer)
        d.text((xx, y), text, font=f, fill=color + (alpha,), stroke_width=stroke + 4, stroke_fill=color + (alpha,))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(radius)))
    d = ImageDraw.Draw(img)
    d.text((xx, y), text, font=f, fill=color + (255,), stroke_width=stroke + 2, stroke_fill=color + (255,))
    d.text((xx, y), text, font=f, fill=core + (255,))
    return f.getbbox(text)

def save(img, name): img.save(f"{OUT}/{name}.png")

# 1) VHS "PLAY" tag (top-left), camcorder date stamp (bottom-left)
img = canvas(); d = ImageDraw.Draw(img); f = ImageFont.truetype(VT, 84)
d.polygon([(70, 130), (70, 190), (118, 160)], fill=WHITE + (235,))
d.text((135, 112), "PLAY", font=f, fill=WHITE + (235,))
save(img, "play")
img = canvas(); d = ImageDraw.Draw(img)
d.text((70, 1530), "NOV. 26 2026", font=f, fill=WHITE + (225,))
d.text((70, 1605), "SP  4:24 PM", font=f, fill=WHITE + (225,))
save(img, "date")

# 2) location tag
img = canvas()
neon(img, "UNIVERSIDAD DE LA FRONTERA", VT, 92, 300, CYAN, glow=2)
neon(img, "TEMUCO  •  CHILE", VT, 80, 395, CYAN, glow=2)
save(img, "lugar")

# 3) show name
img = canvas()
neon(img, "Género en Sintonía", PAC, 130, 250, PINK)
save(img, "show")

# 4) lower third: name
img = canvas(); d = ImageDraw.Draw(img)
bar = canvas(); bd = ImageDraw.Draw(bar)
bd.rectangle([60, 1250, 1020, 1460], fill=(15, 0, 40, 170))
bd.rectangle([60, 1250, 72, 1460], fill=PINK + (255,))
img.alpha_composite(bar)
neon(img, "Dra. Martha Liliana Torres", AW, 64, 1272, PINK, glow=2, max_w=900, x=100)
neon(img, "INVITADA • GÉNERO EN SINTONÍA", VT, 60, 1375, CYAN, glow=1, max_w=900, x=102)
save(img, "nombre")

# 5) final card: retro grid + sun stripes behind titles are drawn per-layer
grid = canvas(); g = ImageDraw.Draw(grid)
hor = 1600
for i in range(14):
    y = hor + int((i / 13) ** 2 * (H - hor))
    g.line([(0, y), (W, y)], fill=PINK + (200,), width=3)
for k in range(-12, 13):
    g.line([(W / 2 + k * 30, hor), (W / 2 + k * 260, H)], fill=PINK + (200,), width=3)
glow = grid.filter(ImageFilter.GaussianBlur(6)); glow.alpha_composite(grid)
save(glow, "grid")

img = canvas()
neon(img, "ONBOARDING", MONO, 150, 150, CYAN, max_w=1000)
save(img, "final_top")
img = canvas(); gd = ImageDraw.Draw(img)
for y in range(1180, H):
    a = int(min(1.0, (y - 1180) / 220) * 205)
    gd.line([(0, y), (W, y)], fill=(10, 0, 30, a))
neon(img, "con la", PAC, 90, 1290, YEL, glow=2)
neon(img, "Dra. Martha Liliana Torres", AW, 70, 1420, PINK, max_w=980)
neon(img, "GÉNERO EN SINTONÍA  •  UFRO TEMUCO", VT, 56, 1525, CYAN, glow=1)
save(img, "final_bottom")

# scanlines overlay (static)
sl = canvas(); s = ImageDraw.Draw(sl)
for y in range(0, H, 4):
    s.line([(0, y), (W, y)], fill=(0, 0, 0, 55), width=2)
save(sl, "scanlines")
print("ok")
