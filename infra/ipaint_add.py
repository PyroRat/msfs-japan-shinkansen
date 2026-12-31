"""Tiles that came later (names of the Sanyo section). ipaint.py paints them with all the others;
ipaint_add.py TEXDIR... paints only these into existing INFRA_*.png and leaves every other pixel as it is."""
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
import iatlas as at, line_names as ln
FIRST=17                                                                            # signs from this number on
def font(size):
    for f in(os.environ.get('CJKFONT',''),'/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','C:/Windows/Fonts/YuGothB.ttc','C:/Windows/Fonts/meiryob.ttc'):
        if os.path.exists(f):
            t=ImageFont.truetype(f,size,index=0)
            try: t.set_variation_by_axes([700])                                         # variable fonts start with their thinnest weight
            except OSError: pass
            return t
    raise SystemExit('no Japanese font found')
def tiles():
    """name -> albedo, roughness, metal, emissive, height"""
    R={}; arr=lambda i:np.asarray(i,np.float32)
    f1,f2=font(62),font(25)
    for k,(en,jp) in enumerate(ln.NAMES):
        if k<FIRST or k>=ln.SECOND: continue
        im=Image.new('RGB',(512,128),(246,247,248)); d=ImageDraw.Draw(im); d.rectangle((0,106,512,128),fill=(16,62,150)); d.text((256,38),' '.join(jp) if len(jp)<4 else jp,font=f1,fill=(20,22,26),anchor='mm'); d.text((256,88),en,font=f2,fill=(20,22,26),anchor='mm'); im=im.resize(at.TILES[f'sign{k}'][2:],Image.LANCZOS); R[f'sign{k}']=(arr(im),110,0,arr(im)*.8,None)
    im=Image.new('RGB',(512,192),(246,247,248)); d=ImageDraw.Draw(im); d.rectangle((0,158,512,192),fill=(0,128,60)); d.text((256,58),'東 京',font=font(80),fill=(20,22,26),anchor='mm'); d.text((256,128),'Tokyo',font=font(36),fill=(20,22,26),anchor='mm'); R['signe']=(arr(im.resize((256,96),Image.LANCZOS)),110,0,arr(im.resize((256,96),Image.LANCZOS))*.8,None)
    x=np.arange(128); rng=np.random.default_rng(5); g=np.repeat((np.where(x%8<2,-14,0)+4*np.sin(x*.7))[None],128,0)+rng.normal(0,3,(128,128)); R['roofe']=(np.array([134,176,170],np.float32)+g[...,None],150,0,np.zeros((128,128,3),np.float32),np.repeat(np.where(x%8<2,2.,0)[None],128,0)); R['red']=(np.full((32,64,3),(178,32,28),np.float32),130,0,np.zeros((32,64,3),np.float32),None)
    rng=np.random.default_rng(8); g=rng.normal(0,1,(64,128)); g=(g+np.roll(g,1,0)*.5+np.roll(g,1,1)*.5)*13; R['ballast']=(np.array([119,111,103],np.float32)+g[...,None],235,0,np.zeros((64,128,3),np.float32),g/9)      # colour of the ballast in the tile track
    return R
def finish(I):
    """I: dict of the four maps. Lower edge of the atlas = continuation of track and conc above it; no lit window at the two ends of the facade"""
    for a in I.values(): a[1920:2048,0:1024]=a[384:512,0:1024]
    I['EMIS'][1920:2048,0:1024]=0; I['EMIS'][512:1024,0:64]=0; I['EMIS'][512:1024,960:1024]=0; I['EMIS'][1984:2048]=0
def normal(h):
    gy,gx=np.gradient(h); n=np.stack([-gx*.45,-gy*.45,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return ((n*.5+.5)*255).round().astype(np.uint8)
if __name__=='__main__':
    T=tiles(); T={k:v for k,v in T.items() if not os.environ.get('ONLY') or k in os.environ['ONLY'].split(',')}      # ONLY=roofe,signe,red: just these
    for D in sys.argv[1:]:
        I={t:np.asarray(Image.open(f'{D}/INFRA_{t}.png').convert('RGB')).copy() for t in('ALBD','COMP','EMIS','NORM')}
        for n,(rgb,rough,metal,em,h) in T.items():
            x,y,w,hh=at.TILES[n]; s=np.s_[y:y+hh,x:x+w]; I['ALBD'][s]=rgb.clip(0,255).astype(np.uint8); I['COMP'][s]=(255,rough,metal); I['EMIS'][s]=em.clip(0,255).astype(np.uint8); I['NORM'][s]=normal(np.zeros((hh,w)) if h is None else h)
        finish(I)
        for t,a in I.items(): Image.fromarray(a).save(f'{D}/INFRA_{t}.png')
        print(D,'painted',list(T))
