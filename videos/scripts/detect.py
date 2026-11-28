import sys, json, numpy as np, cv2
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
name, ymax = sys.argv[1], int(sys.argv[2])
im = np.asarray(Image.open(f'{name}.png').convert('RGB')).astype(int)
H, W, _ = im.shape
mn, mx = im.min(2), im.max(2)
white = (mn > 215) & (mx - mn < 30)
white[ymax:] = False
lab, n = ndi.label(white)
objs = ndi.find_objects(lab)
out = []
for i, sl in enumerate(objs, 1):
    reg = lab[sl] == i
    area = reg.sum()
    if area < 6000: continue
    filled = ndi.binary_fill_holes(reg)
    fa = filled.sum(); holes = fa - area
    hr = holes / fa
    h, w = reg.shape
    if not (0.03 < hr < 0.45): continue
    if fa / (h*w) < 0.5: continue
    if w > 1200 or h > 700: continue
    ys, xs = sl
    out.append(dict(id=len(out), box=[xs.start, ys.start, xs.stop, ys.stop], area=int(fa), text=int(holes)))
json.dump(out, open(f'{name}_bubbles.json', 'w'))
img = Image.open(f'{name}.png').convert('RGB'); d = ImageDraw.Draw(img)
f = ImageFont.load_default(size=60)
for b in out:
    d.rectangle(b['box'], outline=(255, 0, 255), width=8)
    d.text((b['box'][0], b['box'][1]-5), str(b['id']), fill=(255, 0, 255), font=f, stroke_width=4, stroke_fill='white')
img.resize((W*45//100, H*45//100)).save(f'{name}_det.jpg', quality=85)
print(len(out))
