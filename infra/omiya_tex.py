"""Texture atlas of Omiya station: the one of Shinagawa with other facades, roofs and lettering ->  python omiya_tex.py TEXDIR   (writes OMY_*.png)
Same layout, so some tiles mean something else here: podium = long building, 25 m x 10 m; ribbon = its lower storeys, 25 m x 11 m; north = car park on the roof, 40 m x 15 m; taka = department store; arcade = sports court; terra = roof garden"""
import sys,numpy as np
from PIL import Image
import shinagawa_tex as X
D=sys.argv[1]; p=X.painter(D,11); I,R,T=p.I,p.R,X.T
for k,c in(('ALBD',3),('COMP',3),('EMIS',3)): I[k][:]=np.asarray(Image.open(f'{D}/SGW_{k}.png').convert('RGB')).astype(float)
N0=np.asarray(Image.open(f'{D}/SGW_NORM.png').convert('RGB')); new=[]
def put(n,a,r): new.append(n); p.put(n,a,r,0,0.)                                        # dark at night
G=(150,155,160); dk=(34,38,43)
# long building: light metal panels, a band of windows at platform height, white eaves; the lamps inside shine through the band
p.facade('podium',(190,194,197),[(k/10+.008,.44,k/10+.092,.64) for k in range(10)],lines=[(0,0,1,.07,(222,224,226)),(0,.33,1,.35,G),(0,.74,1,.76,G),(0,.94,1,1,(160,163,166))]+[(k/10,.07,k/10+.0015,1,(166,170,174)) for k in range(10)],lit=.8,warm=((232,238,250),(240,240,236))); new.append('podium')
p.facade('ribbon',(176,175,170),[(k/8+.012,.10,k/8+.113,.36) for k in range(8)]+[(k/8+.015,.60,k/8+.11,.93) for k in range(8)],lines=[(0,.44,1,.54,(206,208,208)),(0,0,1,.04,(150,150,148))]+[(k/4-.006,.0,k/4+.006,1,(198,198,194)) for k in range(5)],lit=.6); new.append('ribbon')
p.facade('taka',(214,210,202),[(k/4+.02,v,k/4+.23,v+.09) for k in range(4) for v in(.06,.24,.42,.60)]+[(k/4+.02,.80,k/4+.23,.97) for k in range(4)],lines=[(0,.72,1,.775,(150,44,52))]+[(0,v,1,v+.01,(178,174,166)) for v in(.19,.37,.55)],lit=.5); new.append('taka')
# car park: two rows of bays with a lane between them
x,y,w,h=T['north']; a=p.base('north',(112,116,120),4); r=np.full((h,w),215.); m=w/40; PAINT=np.array([(224,226,228),(206,208,210),(38,40,44),(60,66,74),(150,154,158),(40,58,92),(128,30,32),(96,92,86)],float)
for v0 in(.15,9.85):
    for k in range(16):
        u=int((k*2.5)*m); q0,q1=int(v0*m),int((v0+5)*m); a[q0:q1,u:u+3]=200
        if R.random()<.62:
            c=PAINT[R.choice(8,p=(.26,.16,.18,.12,.12,.07,.04,.05))]; i0,i1,j0,j1=q0+int(.3*m),q0+int(4.7*m),u+int(.38*m),u+int(2.15*m); a[i0:i1+3,j0:j1+5]*=.62; a[i0:i1,j0:j1]=c; L=i1-i0; a[i0+int(L*.24):i0+int(L*.36),j0+3:j1-3]=dk; a[i0+int(L*.76):i0+int(L*.85),j0+4:j1-4]=dk; a[i0+int(L*.36):i0+int(L*.76),j0+1:j0+4]=dk; a[i0+int(L*.36):i0+int(L*.76),j1-4:j1-1]=dk; r[i0:i1,j0:j1]=70
for k in(8,28): a[int(7.4*m):int(7.6*m),int(k*m):int((k+3.4)*m)]=205
a[:3]=170; a[-3:]=170; put('north',a,r)
# sports court with white lines
x,y,w,h=T['arcade']; a=p.base('arcade',(86,126,100),5); a[:14]=(120,122,118); a[-14:]=(120,122,118); a[:,:14]=(120,122,118); a[:,-14:]=(120,122,118)
for q in(np.s_[28:31,30:-30],np.s_[-31:-28,30:-30],np.s_[28:-28,30:33],np.s_[28:-28,-33:-30],np.s_[28:-28,254:257]): a[q]=226
yy,xx=np.mgrid[0:h,0:w]; a[abs(np.hypot(yy-h/2,xx-255.5)-34)<1.5]=226; put('arcade',a,225)
# roof garden: slabs, beds, small trees
a=p.base('terra',(158,132,118),5); yy,xx=np.mgrid[0:192,0:256]; a[(yy%12==0)|(xx%12==0)]*=.9
for u,v,o,q in((8,8,110,60),(140,10,104,46),(10,92,70,88),(100,110,146,70)): a[v:v+q,u:u+o]=p.base('terra',(92,112,62),10,3)[v:v+q,u:u+o]
for _ in range(34):
    u,v,s=R.integers(14,242),R.integers(14,178),R.integers(5,11); k=np.hypot(yy-v,xx-u)<s; a[np.roll(k,(3,3),(0,1))]*=.72; a[k]=np.array((62,92,48))*R.uniform(.8,1.25)
put('terra',a,230)
x,y,w,h=T['glass']; I['EMIS'][y:y+h,x:x+72]=0; I['EMIS'][y:y+h,x+w-72:x+w]=0; x,y,w,h=T['taka']; I['EMIS'][y+h-40:y+h,x:x+w]=0; I['EMIS'][y:y+h,x+w-40:x+w]=0      # dark tiles beside them, see glow.py
p.lettering('大宮駅  Omiya Station','大宮  Omiya','東北新幹線  Tohoku Shinkansen'); new+=['sign','signs','plate']
p.save('OMY')                                                                           # normals: only the new tiles are ours, the others stay those of Shinagawa
n=np.asarray(Image.open(f'{D}/OMY_NORM.png').convert('RGB')); o=N0.copy()
for t in new: x,y,w,h=T[t]; o[y:y+h,x:x+w]=n[y:y+h,x:x+w]
Image.fromarray(o).save(f'{D}/OMY_NORM.png')
