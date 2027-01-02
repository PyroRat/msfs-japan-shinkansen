"""Texture atlas of Shin-Osaka station: the one of Shinagawa with other walls and lettering ->  python shinosaka_tex.py TEXDIR [HKT]   (writes SOS_*.png, or HKT_*.png for Hakata)
Same layout, here podium = wall beside the platforms, 25 m x 10 m; arcade = street level below it, 12.5 m x 5 m; roofw = platform roof"""
import sys,numpy as np
from PIL import Image
import shinagawa_tex as X
D=sys.argv[1]; K=(sys.argv+['SOS'])[2]; p=X.painter(D,23); I,R,T=p.I,p.R,X.T
for k in('ALBD','COMP','EMIS'): I[k][:]=np.asarray(Image.open(f'{D}/SGW_{k}.png').convert('RGB')).astype(float)
N0=np.asarray(Image.open(f'{D}/SGW_NORM.png').convert('RGB')); new=['podium','arcade','roofw','sign','signs','plate']
J=(168,170,168)
# light panels, a long band of windows at the concourse, a second one behind the platform
p.facade('podium',(208,207,200),[(k/12+.006,.17,k/12+.078,.34) for k in range(12)]+[(k/8+.006,.62,k/8+.119,.86) for k in range(8)],lines=[(0,0,1,.055,(226,227,226)),(0,.43,1,.455,J),(0,.50,1,.52,J),(0,.93,1,1,(150,150,146))]+[(k/4,.055,k/4+.002,.93,J) for k in range(4)],lit=.7,warm=((240,240,232),(232,238,250)))
p.facade('arcade',(176,174,168),[(.03,.26,.31,.94),(.355,.26,.645,.94),(.69,.26,.97,.94)],glass=(40,46,54),lines=[(0,0,1,.07,(206,206,202)),(0,.12,1,.20,(92,98,104))],lit=.75)
p.ribs('roofw',(222,224,222),12,.9)
p.lettering(*{'SOS':('新大阪駅  Shin-Osaka','新大阪  Shin-Osaka','東海道・山陽新幹線  Shinkansen'),'HKT':('博多駅  Hakata','博多  Hakata','山陽新幹線  Shinkansen')}[K]); p.save(K)
n=np.asarray(Image.open(f'{D}/{K}_NORM.png').convert('RGB')); o=N0.copy()                 # normals: only the new tiles are ours
for t in new: x,y,w,h=T[t]; o[y:y+h,x:x+w]=n[y:y+h,x:x+w]
Image.fromarray(o).save(f'{D}/{K}_NORM.png')
