"""Tiles that came later (names of the Sanyo section). ipaint.py paints them with all the others;
ipaint_add.py TEXDIR... paints only these into existing INFRA_*.png and leaves every other pixel as it is."""
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
import iatlas as at, line_names as ln
FIRST=17                                                                            # signs from this number on
def font(size):
    for f in('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','C:/Windows/Fonts/YuGothB.ttc','C:/Windows/Fonts/meiryob.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f,size,index=0)
    raise SystemExit('no Japanese font found')
def tiles():
    """name -> albedo, roughness, metal, emissive, height"""
    R={}; arr=lambda i:np.asarray(i,np.float32)
    f1,f2=font(62),font(25)
    for k,(en,jp) in enumerate(ln.NAMES):
        if k<FIRST: continue
        im=Image.new('RGB',(512,128),(246,247,248)); d=ImageDraw.Draw(im); d.rectangle((0,106,512,128),fill=(16,62,150)); d.text((256,38),' '.join(jp) if len(jp)<4 else jp,font=f1,fill=(20,22,26),anchor='mm'); d.text((256,88),en,font=f2,fill=(20,22,26),anchor='mm'); R[f'sign{k}']=(arr(im),110,0,arr(im)*.8,None)
    return R
def normal(h):
    gy,gx=np.gradient(h); n=np.stack([-gx*.45,-gy*.45,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return ((n*.5+.5)*255).round().astype(np.uint8)
if __name__=='__main__':
    T=tiles()
    for D in sys.argv[1:]:
        I={t:np.asarray(Image.open(f'{D}/INFRA_{t}.png').convert('RGB')).copy() for t in('ALBD','COMP','EMIS','NORM')}
        for n,(rgb,rough,metal,em,h) in T.items():
            x,y,w,hh=at.TILES[n]; s=np.s_[y:y+hh,x:x+w]; I['ALBD'][s]=rgb.clip(0,255).astype(np.uint8); I['COMP'][s]=(255,rough,metal); I['EMIS'][s]=em.clip(0,255).astype(np.uint8); I['NORM'][s]=normal(np.zeros((hh,w)) if h is None else h)
        for t,a in I.items(): Image.fromarray(a).save(f'{D}/INFRA_{t}.png')
        print(D,'painted',list(T))
