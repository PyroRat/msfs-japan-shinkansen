"""Second atlas INFRB_* (1024 x 1024): station signs from Okayama to Hakata, kiosk and plain colours copied from the first atlas.
ipaint_b.py TEXDIR...   reads INFRA_*.png there and writes INFRB_*.png with their .xml files. SIGNFONT: Japanese font file, if none is found"""
import sys,os,types,numpy as np
import iatlas as A1
from line_names import NAMES,SECOND
S=1024; TILES={'kiosk':(0,704,512,256),'metal':(528,704,128,128),'white':(672,704,128,128)}
for k in range(SECOND,len(NAMES)): j=k-SECOND; TILES[f'sign{k}']=(j%2*512,16+j//2*96,512,96)
def tile_uv(n,a,b):
    x,y,w,h=TILES[n]; l,t,r,o=(3,14,3,3) if n=='kiosk' else (w/2-2,)*4 if n in('metal','white') else (3,)*4; return (x+l+a*(w-l-r))/S,(y+t+b*(h-t-o))/S
atlas_b=lambda:types.SimpleNamespace(TILES=TILES,tile_uv=tile_uv)
if __name__=='__main__':
    from PIL import Image,ImageDraw,ImageFont
    import ipaint_add as pa
    def font(size):
        f=os.environ.get('SIGNFONT')
        if not f: return pa.font(size)
        t=ImageFont.truetype(f,size)
        try: t.set_variation_by_axes([700])
        except OSError: pass
        return t
    for D in sys.argv[1:]:
        I=dict(ALBD=np.full((S,S,3),128,np.uint8),COMP=np.full((S,S,3),(255,200,0),np.uint8),EMIS=np.zeros((S,S,3),np.uint8),NORM=np.full((S,S,3),(128,128,255),np.uint8))
        for t,a in I.items():
            src=np.asarray(Image.open(f'{D}/INFRA_{t}.png').convert('RGB'))
            for n in('kiosk','metal','white'): x,y,w,h=TILES[n]; u,v,_,_=A1.TILES[n]; a[y:y+h,x:x+w]=src[v:v+h,u:u+w]
        f1,f2=font(62),font(25)
        for k in range(SECOND,len(NAMES)):
            en,jp=NAMES[k]; im=Image.new('RGB',(512,128),(246,247,248)); d=ImageDraw.Draw(im); d.rectangle((0,106,512,128),fill=(16,62,150)); d.text((256,38),' '.join(jp) if len(jp)<4 else jp,font=f1,fill=(20,22,26),anchor='mm'); d.text((256,88),en,font=f2,fill=(20,22,26),anchor='mm')
            x,y,w,h=TILES[f'sign{k}']; a=np.asarray(im.resize((w,h),Image.LANCZOS),np.float32); s=np.s_[y:y+h,x:x+w]; I['ALBD'][s]=a; I['COMP'][s]=(255,110,0); I['EMIS'][s]=a*.8
        for t,a in I.items(): Image.fromarray(a).save(f'{D}/INFRB_{t}.png'); open(f'{D}/INFRB_{t}.png.xml','w').write(open(f'{D}/INFRA_{t}.png.xml').read())
        print(D,'painted',len(NAMES)-SECOND,'signs')
