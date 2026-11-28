"""Extract bubbles (RGBA crops) and produce a bubble-free (inpainted) comic."""
import sys, json, numpy as np, cv2
from scipy import ndimage as ndi
from PIL import Image
name = sys.argv[1]
spec = json.load(open(f'{name}_spec.json'))   # {"bubbles": {key: {"box":[...], "rect":bool}}}
img = np.asarray(Image.open(f'{name}.png').convert('RGB'))
H, W, _ = img.shape
full_mask = np.zeros((H, W), np.uint8)
meta = {}
for key, b in spec['bubbles'].items():
    x0, y0, x1, y1 = b['box']; pad = b.get('pad', 22)
    x0, y0, x1, y1 = max(0, x0-pad), max(0, y0-pad), min(W, x1+pad), min(H, y1+pad)
    crop = img[y0:y1, x0:x1].astype(int)
    if b.get('rect'):
        m = np.ones(crop.shape[:2], bool)
    else:
        white = (crop.min(2) > 200) & (crop.max(2) - crop.min(2) < 40)
        lab, n = ndi.label(white)
        # component with most pixels inside the inner (unpadded) box
        inner = np.zeros_like(white); inner[pad:-pad or None, pad:-pad or None] = True
        counts = np.bincount(lab[inner].ravel(), minlength=n+1); counts[0] = 0
        m = lab == counts.argmax()
        m = ndi.binary_fill_holes(m)
        m = ndi.binary_dilation(m, iterations=b.get('outline', 9))
        m = ndi.binary_fill_holes(m)
    if 'clip' in b:
        c = b['clip']; keep = np.zeros_like(m)
        keep[max(0, pad-c):m.shape[0]-max(0, pad-c), max(0, pad-c):m.shape[1]-max(0, pad-c)] = True
        m &= keep
    ys, xs = np.where(m)
    by0, by1, bx0, bx1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    alpha = (m[by0:by1, bx0:bx1]*255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    rgba = np.dstack([img[y0+by0:y0+by1, x0+bx0:x0+bx1], alpha])
    Image.fromarray(rgba, 'RGBA').save(f'bub_{name}_{key}.png')
    full_mask[y0+by0:y0+by1, x0+bx0:x0+bx1] |= m[by0:by1, bx0:bx1].astype(np.uint8)
    t = int(((crop.min(2) < 120) & m).sum())
    meta[key] = dict(box=[int(x0+bx0), int(y0+by0), int(x0+bx1), int(y0+by1)], ink=t)
full_mask = cv2.dilate(full_mask, np.ones((7, 7), np.uint8))
def pushpull(im, w):
    h, ww = w.shape
    if min(h, ww) < 4:
        m = (im*w[..., None]).sum((0, 1)) / max(w.sum(), 1e-6)
        return np.broadcast_to(m, im.shape).copy()
    sz = (max(1, ww//2), max(1, h//2))
    si = cv2.resize(im*w[..., None], sz, interpolation=cv2.INTER_AREA)
    sw = cv2.resize(w, sz, interpolation=cv2.INTER_AREA)
    sm = si / np.maximum(sw, 1e-6)[..., None]
    fs = pushpull(sm, np.clip(sw*1.0, 0, 1))
    up = cv2.resize(fs, (ww, h), interpolation=cv2.INTER_LINEAR)
    return im*w[..., None] + up*(1-w[..., None])
valid = 1.0 - full_mask.astype(np.float32)
f = pushpull(img.astype(np.float32), valid)
soft = cv2.GaussianBlur(full_mask.astype(np.float32), (0, 0), 6)
soft = np.clip(soft*1.5, 0, 1)[..., None]
f2 = cv2.GaussianBlur(f, (0, 0), 4)
clean = img*(1-soft) + f2*soft
rng = np.random.default_rng(0)
clean = clean + rng.normal(0, 3, clean.shape)*soft
Image.fromarray(np.clip(clean, 0, 255).astype(np.uint8)).save(f'{name}_clean.png')
json.dump(meta, open(f'{name}_bubmeta.json', 'w'), indent=0)
print('ok', len(meta))
