import cv2, numpy as np, sys
src, out = sys.argv[1], sys.argv[2]
img = cv2.imread(src); img = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
h, w = img.shape[:2]
# background = near-white connected to borders
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
bgcand = ((hsv[...,2] > 200) & (hsv[...,1] < 40)).astype(np.uint8)
n, lab = cv2.connectedComponents(bgcand)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:,0], lab[:,-1]]))) - {0}
bg = np.isin(lab, list(border))
fg = (~bg).astype(np.uint8)*255
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5,5),np.uint8))
# keep largest component
n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); fg = (lab==k).astype(np.uint8)*255
fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((9,9),np.uint8))
# fill holes
ff = cv2.copyMakeBorder(fg,1,1,1,1,cv2.BORDER_CONSTANT,value=0); m = np.zeros((h+4,w+4),np.uint8); cv2.floodFill(ff, m, (0,0), 255); fg = fg | cv2.bitwise_not(ff[1:-1,1:-1])
fg = cv2.GaussianBlur(fg, (3,3), 0)
rgba = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA); rgba[...,3] = fg
cv2.imwrite(out, rgba)
print(w,h)
