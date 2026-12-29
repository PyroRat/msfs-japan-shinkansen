"""Tiles that came later (station buildings, names of the Sanyo section). ipaint.py paints them with all the others;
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
    rng=np.random.default_rng(23); R={}; arr=lambda i:np.asarray(i,np.float32)
    grain=lambda h,w,k:1+k*(rng.random((h,w,1),np.float32)-.5)
    # curtain wall, 12.5 m x 4.5 m: five bays, floor band above, transom, lit rooms behind
    im=Image.new('RGB',(512,256),(196,200,202)); d=ImageDraw.Draw(im); e=Image.new('RGB',(512,256)); de=ImageDraw.Draw(e); h=np.zeros((256,512),np.float32)+1.5
    for k in range(5):
        x0,x1=int(k*102.4)+5,int((k+1)*102.4)-4; c=int(rng.integers(-9,10)); d.rectangle((x0,34,x1,246),fill=(62+c,86+c,100+c)); h[34:247,x0:x1+1]=-1.5
        d.polygon([(x0,246),(x0,150),(x0+60,34),(x1,34),(x1,90)],fill=(76+c,102+c,117+c)); d.line((x0,178,x1,178),fill=(176,181,184),width=4)
        if k!=3: de.rectangle((x0+2,40,x1-2,174),fill=(168,150,114)); de.rectangle((x0+2,182,x1-2,244),fill=(128,112,84)); de.rectangle((x0+12,46,x1-12,52),fill=(255,244,218))
    R['glass']=(arr(im)*grain(256,512,.04),70,0,arr(e),h)
    # window rows of offices and hotels, 12.5 m x 3.5 m
    im=Image.new('RGB',(384,128),(206,202,192)); d=ImageDraw.Draw(im); e=Image.new('RGB',(384,128)); de=ImageDraw.Draw(e); h=np.zeros((128,384),np.float32); d.rectangle((0,118,384,128),fill=(180,176,167))
    for k in range(6):
        x=k*64+12; d.rectangle((x,30,x+39,94),fill=(58,70,80)); d.rectangle((x,30,x+39,38),fill=(38,46,54)); d.line((x+20,30,x+20,94),fill=(150,154,156),width=2); h[30:95,x:x+40]=-2
        if k in(0,2,3,5): de.rectangle((x+2,40,x+37,92),fill=((150,126,84),(120,104,74),(166,146,104))[k%3])
    R['office']=(arr(im)*grain(128,384,.05),165,0,arr(e),h)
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
