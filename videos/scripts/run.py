import sys; sys.path.insert(0, sys.argv[1])
from make_video import build
S = sys.argv[1]
W_ = [('whoosh', 0.0)]
A = [
 dict(kind='intro', dur=3.0),
 dict(kind='title', box=(0,0,711,515), dur=2.2, sfx=[('pop',0.05)]),
 dict(kind='pan', box=(0,0,2043,515), dur=6.0, sfx=W_),
 dict(kind='panel', box=(0,527,1027,1011), dur=5.0, sfx=W_),
 dict(kind='panel', box=(1044,527,2043,1011), dur=5.5, sfx=W_),
 dict(kind='pan', box=(0,1027,2043,1493), dur=6.0, shake=(3.6,4.4), sfx=W_+[('spray',0.4)]),
 dict(kind='panel', box=(0,1507,1133,1978), dur=6.5, sfx=W_),
 dict(kind='panel', box=(1149,1507,2043,1978), dur=5.5, sfx=W_),
 dict(kind='pan', box=(0,1993,2043,2404), dur=6.5, sfx=W_),
 dict(kind='end', box=(0,2418,2043,2901), dur=6.5, sfx=W_+[('ding',1.4)]),
]
B = [
 dict(kind='intro', dur=3.0),
 dict(kind='title', box=(0,0,1084,262), dur=2.2, sfx=[('pop',0.05)]),
 dict(kind='panel', box=(0,0,1084,827), dur=5.5, sfx=W_),
 dict(kind='panel', box=(1100,0,2067,827), dur=5.5, sfx=W_),
 dict(kind='panel', box=(0,840,993,1422), dur=4.5, shake=(0.5,1.6), sfx=W_+[('spray',0.35)]),
 dict(kind='panel', box=(1007,840,2067,1422), dur=5.5, sfx=W_),
 dict(kind='panel', box=(0,1436,873,1938), dur=5.5, sfx=W_),
 dict(kind='panel', box=(889,1436,2067,1938), dur=6.5, sfx=W_),
 dict(kind='pan', box=(0,1951,2067,2440), dur=6.5, sfx=W_),
 dict(kind='end', box=(0,2444,2067,2901), dur=6.5, sfx=W_+[('ding',1.4)]),
]
which = sys.argv[2]
build(f'{S}/pages/{which}.png', A if which=='A' else B, f'{S}/out/{"No_estaba_viejo" if which=="A" else "Yo_puedo_hacerlo"}.mp4')
