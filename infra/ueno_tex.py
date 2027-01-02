"""Texture atlas of Ueno station: the one of Omiya with other facades, roofs and lettering ->  python ueno_tex.py TEXDIR   (writes UEN_*.png)
Same layout, so some tiles mean something else here: podium = station building of 1932, 25 m x 15 m; ribbon = long low buildings, 25 m x 10 m; north = car park, 40 m x 15 m; taka = entrance storey, 25 m x 5 m; arcade = green court on the roof; terra = slabs of Panda bridge; roofb = light blue roofs"""
import sys,numpy as np
from PIL import Image
import shinagawa_tex as X
D=sys.argv[1]; p=X.painter(D,17); I,R,T=p.I,p.R,X.T
for k in('ALBD','COMP','EMIS'): I[k][:]=np.asarray(Image.open(f'{D}/OMY_{k}.png').convert('RGB')).astype(float)
N0=np.asarray(Image.open(f'{D}/OMY_NORM.png').convert('RGB')); new=['podium','ribbon','taka','terra','roofb','sign','signs','plate']
B=(150,134,110); dk=(40,40,40)
# 1932: smooth beige tiles, tall windows through two storeys, small square ones below the cornice
p.facade('podium',(190,174,148),[(k/6+.045,v0,k/6+.122,v1) for k in range(6) for v0,v1 in((.10,.20),(.29,.45),(.475,.66))]+[(k/6+.03,.77,k/6+.137,.96) for k in range(6)],glass=(50,58,62),
 lines=[(0,0,1,.035,(206,192,168)),(0,.035,1,.05,B),(0,.235,1,.25,(206,192,168)),(0,.70,1,.735,(206,192,168)),(0,.735,1,.745,B)]+[(k/6+.038,.28,k/6+.044,.67,B) for k in range(6)]+[(k/6+.123,.28,k/6+.129,.67,B) for k in range(6)],lit=.5,mull=3)
p.facade('ribbon',(198,198,192),[(k/10+.012,.20,k/10+.09,.42) for k in range(10)]+[(k/5+.02,.62,k/5+.18,.95) for k in range(5)],lines=[(0,0,1,.05,(150,152,152)),(0,.50,1,.57,(120,126,130))]+[(k/5-.004,0,k/5+.004,1,(176,176,170)) for k in range(6)],lit=.45)
p.facade('taka',(176,160,136),[(k/5+.02,.14,k/5+.18,.96) for k in range(5)],glass=(66,74,76),lines=[(0,0,1,.07,(206,192,168))],lit=.9,mull=4)
x,y,w,h=T['taka']; I['EMIS'][y+h-40:y+h,x:x+w]=0; I['EMIS'][y:y+h,x+w-40:x+w]=0             # dark tiles beside it, see glow.py
a=p.base('terra',(196,180,156),4); yy,xx=np.mgrid[0:192,0:256]; a[(yy%16==0)|(xx%16==0)]*=.93; a[88:104,10:112]=(112,106,98); a[88:104,138:246]=(112,106,98); p.put('terra',a,225,0,0.)
p.ribs('roofb',(172,198,206),12,.9,140,10); x,y,w,h=T['roofb']; I['EMIS'][y:y+h,x:x+w]=0
p.lettering('上野駅  Ueno Station','上野  Ueno','パンダ橋口  Panda Bridge')
p.save('UEN')                                                                           # normals: only the new tiles are ours
n=np.asarray(Image.open(f'{D}/UEN_NORM.png').convert('RGB')); o=N0.copy()
for t in new: x,y,w,h=T[t]; o[y:y+h,x:x+w]=n[y:y+h,x:x+w]
Image.fromarray(o).save(f'{D}/UEN_NORM.png')
