"""glow.py: light of a neighbouring tile on tiles that should be dark at night, per mip level 0 to 7 (max of the emissive map, 0..1). Levels 0 to 4 have to be 0"""
import numpy as np
from PIL import Image
import iatlas,shinagawa_tex
def mips(p):
    a=np.asarray(Image.open(p).convert('RGB'),float).max(2)/255; L=[a]
    for _ in range(7): a=(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4; L.append(a)
    return L
def samp(M,u,v):
    n=len(M); x,y=u*n-.5,v*n-.5; i,j=np.floor(x).astype(int),np.floor(y).astype(int); f,g=x-i,y-j; q=lambda a,b:M[b%n,a%n]
    return (q(i,j)*(1-f)+q(i+1,j)*f)*(1-g)+(q(i,j+1)*(1-f)+q(i+1,j+1)*f)*g
A,B=np.meshgrid(*[np.linspace(0,1,65)]*2); bad=0
for mod,T,f in((iatlas,iatlas.TILES,'INFRA'),(shinagawa_tex,shinagawa_tex.T,'SGW'),(shinagawa_tex,shinagawa_tex.T,'OMY'),(shinagawa_tex,shinagawa_tex.T,'UEN'),(shinagawa_tex,shinagawa_tex.T,'SOS'),(shinagawa_tex,shinagawa_tex.T,'HKT')):
    L=mips(f'../sdk-project/PackageSources/modelLib/texture/{f}_EMIS.png')
    for n,(x,y,w,h) in T.items():
        if L[0][y:y+h,x:x+w].any(): continue
        m=[samp(M,*mod.tile_uv(n,A,B)).max() for M in L]; b=max(m[:5])>.001; bad+=b; print(f'{f:5} {n:8}',' '.join(f'{q:.3f}' for q in m),'<- glows' if b else '')
raise SystemExit(int(bad>0))
