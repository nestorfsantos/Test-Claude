"""Gráficos del spot Barichara: placas de madera, títulos y cierre (PNG con alfa).

Todos los PNG son 1080x1350 (4:5) a pantalla completa y transparentes,
así se superponen en ffmpeg sin calcular posiciones.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
W, H = 1080, 1350

CREAM = (250, 238, 218)
GOLD = (222, 176, 108)
SHADOW = (20, 10, 4)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


SERIF = lambda s: font("DMSerifDisplay-Regular.ttf", s)
SANS_SB = lambda s: font("Inter-SemiBold.otf", s)
SANS_M = lambda s: font("Inter-Medium.otf", s)
SANS_B = lambda s: font("Inter-Bold.otf", s)


# --------------------------------------------------------------- madera
def wood_texture(w, h, seed=7, dark=False):
    """Veta de madera procedural cálida (nogal/cedro)."""
    rng = np.random.default_rng(seed)
    y = np.arange(h)[:, None].astype(np.float32)
    x = np.arange(w)[None, :].astype(np.float32)

    def smooth_noise(n, scale):
        pts = rng.standard_normal(n // scale + 3)
        xs = np.arange(n) / scale
        i = xs.astype(int)
        f = xs - i
        f = f * f * (3 - 2 * f)
        return pts[i] * (1 - f) + pts[i + 1] * f

    warp_y = smooth_noise(h, 23)[:, None] * 6.0
    warp_x = smooth_noise(w, 140)[None, :] * 9.0
    fine = smooth_noise(h, 3)[:, None] * 0.6
    rings = np.sin((y + warp_x + warp_y * 0.4) * 0.16 + warp_y + fine)
    rings2 = np.sin((y * 0.61 + warp_x * 1.7) * 0.05 + warp_y * 0.5)
    t = 0.5 + 0.30 * rings + 0.20 * rings2
    t = np.clip(t, 0, 1)
    # poros
    pores = rng.random((h, w)) < 0.012
    t = t - pores * 0.18
    # degradé de luz arriba-izquierda
    light = 1.0 - 0.18 * (y / h) - 0.10 * (x / w)

    if dark:
        c_lo = np.array([52, 30, 16], np.float32)
        c_hi = np.array([104, 64, 36], np.float32)
    else:
        c_lo = np.array([92, 54, 28], np.float32)
        c_hi = np.array([156, 100, 56], np.float32)
    rgb = c_lo + (c_hi - c_lo) * t[..., None]
    rgb *= light[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    return m


def text_w(draw, txt, f, tracking=0):
    if tracking:
        return sum(draw.textlength(c, font=f) for c in txt) + tracking * (len(txt) - 1)
    return draw.textlength(txt, font=f)


def draw_tracked(draw, xy, txt, f, fill, tracking):
    x, y = xy
    for c in txt:
        draw.text((x, y), c, font=f, fill=fill)
        x += draw.textlength(c, font=f) + tracking


def wood_plaque(kicker, title, sub=None, number=None, seed=1, max_w=900):
    """Placa de madera con texto. Devuelve RGBA del tamaño de la placa (con sombra)."""
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fk, ft, fs = SANS_SB(26), SERIF(62), SANS_M(30)
    pad_x, pad_top, pad_bot = 56, 34, 38
    tw = max(text_w(tmp, kicker, fk, 6) + (90 if number else 0),
             text_w(tmp, title, ft),
             text_w(tmp, sub, fs) if sub else 0)
    # si el título no cabe, reducir
    while tw + 2 * pad_x > max_w and ft.size > 40:
        ft = SERIF(ft.size - 2)
        tw = max(text_w(tmp, kicker, fk, 6) + (90 if number else 0), text_w(tmp, title, ft),
                 text_w(tmp, sub, fs) if sub else 0)
    pw = int(min(max_w, tw + 2 * pad_x))
    ph = pad_top + 30 + 18 + ft.size + 8 + (fs.size + 14 if sub else 0) + pad_bot

    wood = wood_texture(pw, ph, seed=seed).convert("RGBA")
    d = ImageDraw.Draw(wood)
    # biselado: luz arriba, sombra abajo
    d.line([(14, 2), (pw - 14, 2)], fill=(255, 220, 170, 90), width=2)
    d.line([(14, ph - 3), (pw - 14, ph - 3)], fill=(0, 0, 0, 120), width=3)
    # barra dorada a la izquierda
    d.rectangle([0, 0, 9, ph], fill=GOLD + (255,))

    y = pad_top
    x = pad_x
    if number:
        d.text((x, y - 4), number, font=SANS_B(30), fill=GOLD)
        x += 62
        d.line([(x, y + 4), (x, y + 30)], fill=GOLD + (200,), width=2)
        x += 26
    draw_tracked(d, (x, y), kicker, fk, GOLD, 6)
    y += 30 + 18
    # sombra suave del texto (efecto grabado)
    d.text((pad_x + 2, y + 3), title, font=ft, fill=(30, 15, 5, 160))
    d.text((pad_x, y), title, font=ft, fill=CREAM)
    y += ft.size + 8
    if sub:
        d.text((pad_x, y + 6), sub, font=fs, fill=(240, 222, 196))

    wood.putalpha(rounded_mask(pw, ph, 14))
    # sombra proyectada
    m = 40
    out = Image.new("RGBA", (pw + 2 * m, ph + 2 * m), (0, 0, 0, 0))
    sh = Image.new("RGBA", (pw, ph), SHADOW + (170,))
    sh.putalpha(rounded_mask(pw, ph, 14).point(lambda v: v * 170 // 255))
    out.alpha_composite(sh, (m + 6, m + 14))
    out = out.filter(ImageFilter.GaussianBlur(14))
    out.alpha_composite(wood, (m, m))
    return out, m


def place(img, xy):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(img, xy)
    return canvas


def label_png(path, kicker, title, sub=None, number=None, seed=1, y=930):
    plaque, m = wood_plaque(kicker, title, sub, number, seed)
    place(plaque, (72 - m, y - m)).save(path)
    return plaque.size


# --------------------------------------------------------------- títulos
def shadow_text(base, xy, txt, f, fill, blur=10, alpha=170, anchor="la", tracking=0):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if tracking:
        draw_tracked(d, (xy[0] + 2, xy[1] + 4), txt, f, SHADOW + (alpha,), tracking)
    else:
        d.text((xy[0] + 2, xy[1] + 4), txt, font=f, fill=SHADOW + (alpha,), anchor=anchor)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)
    d = ImageDraw.Draw(base)
    if tracking:
        draw_tracked(d, xy, txt, f, fill, tracking)
    else:
        d.text(xy, txt, font=f, fill=fill, anchor=anchor)


def centered_tracked_x(txt, f, tracking):
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    return (W - text_w(tmp, txt, f, tracking)) / 2


def intro_pngs(out):
    # capa 1: sombra cálida detrás del bloque de títulos + kicker
    yy, xx = np.mgrid[0:H, 0:W]
    r = ((xx - W / 2) / 620) ** 2 + ((yy - 990) / 300) ** 2
    sc = np.zeros((H, W, 4), np.uint8)
    sc[..., 0], sc[..., 1], sc[..., 2] = 30, 16, 8
    sc[..., 3] = np.clip(225 * np.exp(-r * 1.1), 0, 255).astype(np.uint8)
    a = Image.fromarray(sc, "RGBA")
    f = SANS_SB(34)
    t = "CASA EN ARRIENDO"
    x = centered_tracked_x(t, f, 12)
    shadow_text(a, (x, 850), t, f, GOLD, tracking=12)
    ImageDraw.Draw(a).line([(W / 2 - 60, 910), (W / 2 + 60, 910)], fill=GOLD, width=3)
    a.save(f"{out}/intro_1.png")
    # capa 2: Barichara
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_text(b, (W / 2, 1020), "Barichara", SERIF(150), CREAM, blur=16, anchor="mm")
    b.save(f"{out}/intro_2.png")
    # capa 3: Santander
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = SANS_M(34)
    t = "SANTANDER  ·  COLOMBIA"
    shadow_text(c, (centered_tracked_x(t, f, 8), 1115), t, f, CREAM, tracking=8)
    c.save(f"{out}/intro_3.png")


def pin_png(path, address):
    """Pin de ubicación + dirección (llegada al sitio)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, 560
    # pin
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - 30, cy + 70, cx + 30, cy + 84], fill=(0, 0, 0, 140))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d.ellipse([cx - 44, cy - 104, cx + 44, cy - 16], fill=(214, 112, 52))
    d.polygon([(cx - 38, cy - 44), (cx + 38, cy - 44), (cx, cy + 76)], fill=(214, 112, 52))
    d.ellipse([cx - 17, cy - 77, cx + 17, cy - 43], fill=CREAM)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))   # Google ya muestra el pin: solo la placa
    plaque, m = wood_plaque("UBICACIÓN", address, "Barichara, Santander", seed=3)
    img.alpha_composite(plaque, (72 - m, 930 - m))
    img.save(path)


def price_png(path, price):
    plaque, m = wood_plaque("EN ARRIENDO", price + " / mes", "Uso exclusivo para vivienda", seed=5)
    place(plaque, ((W - plaque.width) // 2, 930 - m)).save(path)


def whatsapp_icon(size):
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    g = (37, 211, 102)
    d.ellipse([0, 0, s - 1, s - 1], fill=g)
    # globo de diálogo blanco con cola
    r = s * 0.30
    c = s / 2
    d.ellipse([c - r, c - r, c + r, c + r], outline="white", width=int(s * 0.055))
    d.polygon([(c - r * 0.95, c + r * 0.55), (c - r * 1.15, c + r * 1.15), (c - r * 0.35, c + r * 0.95)],
              fill="white")
    # auricular simplificado
    d.rounded_rectangle([c - r * 0.42, c - r * 0.45, c + r * 0.42, c + r * 0.45], int(r * 0.2), fill="white")
    d.rounded_rectangle([c - r * 0.25, c - r * 0.25, c + r * 0.25, c + r * 0.25], int(r * 0.1), fill=g)
    return img.resize((size, size), Image.LANCZOS)


def closing_pngs(out, price, phones):
    """Cierre en capas para animar en secuencia."""
    # capa 0: velo cálido degradado (se pone sobre el fondo desenfocado)
    y = np.linspace(0, 1, H)[:, None]
    alpha = (110 + 120 * y) * np.ones((1, W))
    veil = np.zeros((H, W, 4), np.uint8)
    veil[..., 0], veil[..., 1], veil[..., 2] = 46, 24, 12
    veil[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    Image.fromarray(veil, "RGBA").save(f"{out}/close_0.png")

    # capa 1: título
    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = SANS_SB(32)
    t = "CASA EN ARRIENDO"
    shadow_text(a, (centered_tracked_x(t, f, 12), 250), t, f, GOLD, tracking=12)
    shadow_text(a, (W / 2, 360), "Barichara", SERIF(130), CREAM, anchor="mm")
    f = SANS_M(30)
    t = "ESTILO COLONIAL  ·  SANTANDER"
    shadow_text(a, (centered_tracked_x(t, f, 6), 430), t, f, CREAM, tracking=6)
    a.save(f"{out}/close_1.png")

    # capa 2: precio en placa de madera grande
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fp = SERIF(96)
    pw = int(text_w(tmp, price, fp)) + 140
    ph = 250
    wood = wood_texture(pw, ph, seed=11).convert("RGBA")
    d = ImageDraw.Draw(wood)
    d.rectangle([0, 0, pw, 8], fill=GOLD + (255,))
    t = "CANON MENSUAL"
    fk = SANS_SB(26)
    draw_tracked(d, ((pw - text_w(d, t, fk, 6)) / 2, 34), t, fk, GOLD, 6)
    d.text((pw / 2 + 2, 140 + 3), price, font=fp, fill=(30, 15, 5, 160), anchor="mm")
    d.text((pw / 2, 140), price, font=fp, fill=CREAM, anchor="mm")
    t = "por mes"
    d.text((pw / 2, 214), t, font=SANS_M(28), fill=(240, 222, 196), anchor="mm")
    wood.putalpha(rounded_mask(pw, ph, 16))
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shl).rounded_rectangle([(W - pw) / 2 + 6, 520 + 16, (W + pw) / 2 + 6, 520 + ph + 16], 16,
                                          fill=SHADOW + (170,))
    b.alpha_composite(shl.filter(ImageFilter.GaussianBlur(16)))
    b.alpha_composite(wood, ((W - pw) // 2, 520))
    b.save(f"{out}/close_2.png")

    # capa 3: uso exclusivo
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = SANS_SB(30)
    t = "USO EXCLUSIVO PARA VIVIENDA"
    x = centered_tracked_x(t, f, 5)
    d = ImageDraw.Draw(c)
    tw = text_w(d, t, f, 5)
    d.rounded_rectangle([x - 30, 820, x + tw + 30, 880], 30, outline=GOLD, width=2)
    shadow_text(c, (x, 833), t, f, CREAM, tracking=5)
    c.save(f"{out}/close_3.png")

    # capa 4: WhatsApp
    e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    icon = whatsapp_icon(78)
    shadow_text(e, (W / 2, 950), "Escríbenos por WhatsApp", SANS_M(32), CREAM, anchor="mm")
    y0 = 1000
    for i, ph_ in enumerate(phones):
        txt = f"{ph_[:3]} {ph_[3:6]} {ph_[6:]}"
        f = SANS_B(58)
        tw = ImageDraw.Draw(e).textlength(txt, font=f)
        x = (W - (tw + 78 + 24)) / 2
        yy = y0 + i * 100
        e.alpha_composite(icon, (int(x), yy))
        shadow_text(e, (x + 78 + 24, yy + 6), txt, f, CREAM)
    e.save(f"{out}/close_4.png")


if __name__ == "__main__":
    import sys
    import json
    out = sys.argv[1]
    cfg = json.load(open(sys.argv[2]))
    os.makedirs(out, exist_ok=True)
    intro_pngs(out)
    pin_png(f"{out}/pin.png", cfg["address"])
    price_png(f"{out}/price.png", cfg["price"])
    closing_pngs(out, cfg["price"], cfg["phones"])
    for i, s in enumerate(cfg["details"]):
        label_png(f"{out}/label_{i:02d}.png", s["kicker"], s["title"], s.get("sub"),
                  number=f"{i + 1:02d}", seed=20 + i)
    print("gfx ok")
