"""Paints INFRA_*.png; usage: ipaint.py OUTDIR"""
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import iatlas as at
O=sys.argv[1]; os.makedirs(O,exist_ok=True); S=at.S; rng=np.random.default_rng(7)
A=np.zeros((S,S,3),np.uint8)+128; C=np.zeros((S,S,3),np.uint8); C[...]=(255,200,0); E=np.zeros((S,S,3),np.uint8); H=np.zeros((S,S),np.float32)
def noise(h,w,sc):
    a=np.zeros((h,w),np.float32)
    for k,g in sc: a+=g*np.asarray(Image.fromarray((rng.random((max(2,h//k),max(2,w//k)))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC),np.float32)/255-g/2
    return a
def put(n,rgb,rough=200,metal=0,h=None,em=None,ao=255):
    x,y,w,hh=at.TILES[n]; A[y:y+hh,x:x+w]=np.clip(rgb,0,255).astype(np.uint8); c=C[y:y+hh,x:x+w]; c[...,0]=ao; c[...,1]=rough; c[...,2]=metal
    if h is not None: H[y:y+hh,x:x+w]=h
    if em is not None: E[y:y+hh,x:x+w]=em
def base(n,col,sc): x,y,w,h=at.TILES[n]; f=noise(h,w,sc); return np.array(col,np.float32)*(1+f[...,None]),f
# ballast with ten sleepers in 6.25 m; u = along the line, v = across (4.3 m)
b,f=base('track',(112,104,97),[(1,.35),(3,.4),(24,.15)]); h=f*2.2; v=(np.arange(512)+.5)/512*4.3-2.15; u=(np.arange(512)+.5)/512*6.25; sl=(abs(v)<1.2)[:,None]&((u%.625>.18)&(u%.625<.44))[None]
b[sl]=np.array((150,147,140))*(1+f[sl][:,None]*.25); h[sl]=2.5
for q in(-.75,.75): r=abs(v-q)<.16; b[r]*=np.array((.86,.72,.62)); c=abs(v-q)<.045; b[c]=(128,118,110)
put('track',b,225,0,h)
b,f=base('conc',(158,155,147),[(2,.06),(16,.08),(90,.12)]); st=noise(1,512,[(6,.22),(40,.15)]); b*=1-np.clip(st,0,1)[...,None]*np.linspace(1,.2,512)[:,None,None]; h=f*1.0; b[::170][:3]*=.86; h[::170]=-1.5; b[:,::256]*=.86; h[:,::256]=-1.5; put('conc',b,205,0,h)
b,f=base('grass',(82,88,54),[(1,.16),(3,.20),(11,.22),(48,.20)]); f2=noise(512,512,[(70,.30)]); b[...,0]*=1+f2; b[...,2]*=1+f2*.6       # joins without a seam: the last eighth fades into the mirrored start
b=b.clip(8,140); put('grass',b,240,0,f*1.6)
# paved bank in towns: weathered concrete slabs
b,f=base('pave',(150,148,141),[(2,.06),(9,.10),(60,.22)]); h=f*1.2; sl=noise(384,512,[(64,.12)]); b*=1+sl[...,None]
for x in range(0,512,64): b[:,x:x+3]*=.66; h[:,x:x+3]=-2
for y in range(0,384,64): b[y:y+3]*=.66; h[y:y+3]=-2
put('pave',b,215,0,h)
# platform: v = 0 at the track edge .. 1 at the far edge
b,f=base('plat',(168,166,160),[(1,.05),(40,.08)]); h=np.zeros((512,512),np.float32); b[::32]*=.93; b[:,::41]*=.93; b[:14]=(232,232,228); y0=70
b[y0:y0+30]=(236,186,20); d=((np.arange(30)%8<4)[:,None]&(np.arange(512)%8<4)[None]); h[y0:y0+30]=d*1.5; b[512-14:]=(232,232,228); b[512-y0-30:512-y0]=(236,186,20); h[512-y0-30:512-y0]=d*1.5; put('plat',b,150,0,h)
# station side: 25 m x 9 m, glazed concourse band above a concrete lower storey
im=Image.new('RGB',(1024,512),(206,204,198)); d=ImageDraw.Draw(im); e=Image.new('RGB',(1024,512)); de=ImageDraw.Draw(e); hm=Image.new('L',(1024,512),128); dh=ImageDraw.Draw(hm)
d.rectangle((0,0,1024,46),fill=(228,228,226)); d.rectangle((0,46,1024,58),fill=(16,62,150))
for k in range(16):
    x=k*64; 
    d.rectangle((x+5,96,x+59,236),fill=(52,70,82)); dh.rectangle((x+5,96,x+59,236),fill=90); d.line((x+32,96,x+32,236),fill=(150,154,156),width=3); d.line((x+5,150,x+59,150),fill=(150,154,156),width=3)
    if rng.random()<.8: de.rectangle((x+7,100,x+30,146),fill=(120,108,84)); de.rectangle((x+35,100,x+57,146),fill=(120,108,84)); de.rectangle((x+7,154,x+57,234),fill=(84,76,60))
for k in range(4):
    x=k*256; d.rectangle((x+20,290,x+236,512),fill=(70,74,78) if k%2 else (120,122,122)); dh.rectangle((x+20,290,x+236,512),fill=80); 
    if k%2:
        for j in range(5): d.line((x+20+j*43,290,x+20+j*43,512),fill=(170,172,172),width=4)
        de.rectangle((x+24,300,x+232,508),fill=(92,82,62))
    else:
        for j in range(290,512,14): d.line((x+20,j,x+236,j),fill=(104,106,106),width=2)
a=np.asarray(im,np.float32)*(1+noise(512,1024,[(3,.05),(80,.1)])[...,None]); put('facade',a,140,0,(np.asarray(hm,np.float32)-128)/40,np.asarray(e))
b,f=base('wall',(176,177,172),[(2,.05),(40,.12)]); h=np.zeros((256,512),np.float32); 
for x in range(0,512,64): b[:,x:x+5]*=.72; h[:,x:x+5]=2
b[::64]*=.85; b[:10]*=1.1; b*=np.linspace(1.02,.86,256)[:,None,None]; put('wall',b,190,0,h)
b,f=base('roof',(190,194,196),[(2,.04),(60,.12)]); h=np.tile(((np.arange(512)%16)<4)*1.5,(256,1)).astype(np.float32); b*=1-.14*(h>0)[...,None]; put('roof',b,120,40,h)
# gate panel 2.5 m x 1.25 m: light frame, blue band, glass field
im=Image.new('RGB',(512,256),(232,234,236)); d=ImageDraw.Draw(im); d.rectangle((0,0,512,14),fill=(200,204,208)); d.rectangle((0,150,512,176),fill=(22,84,184)); 
for x in(0,256): d.rectangle((x+18,28,x+238,138),fill=(120,146,160)); d.rectangle((x+18,28,x+238,36),fill=(80,96,106)); d.line((x+0,0,x+0,256),fill=(150,154,158),width=4); d.rectangle((x+112,192,x+144,224),fill=(240,196,30))
put('gate',np.asarray(im,np.float32),90)
g=np.linspace(1,0,256)**1.6; b,f=base('bore',(120,116,108),[(3,.1),(30,.2)]); put('bore',b*g[None,:,None]+2,240); put('black',np.zeros((64,64,3))+1,255); 
b,f=base('rail',(120,108,100),[(2,.1)]); put('rail',b,90,160); b,f=base('metal',(150,155,158),[(4,.08)]); put('metal',b,200,10); b,f=base('white',(226,228,228),[(8,.03)]); put('white',b,120); b,f=base('blue',(20,74,168),[(8,.05)]); put('blue',b,110)
put('lamp',np.zeros((128,128,3))+240,120,em=np.zeros((128,128,3))+np.array((255,240,210)))
# underside of the canopy with light strips along the line
b,f=base('soffit',(170,174,176),[(30,.06)]); e=np.zeros((256,512,3)); 
for v0 in(60,186): b[v0:v0+12]=245; e[v0:v0+12]=(255,242,214)
b[:,::64]*=.8; put('soffit',b,150,0,None,e)
im=Image.new('RGB',(512,256),(214,216,214)); d=ImageDraw.Draw(im); e=Image.new('RGB',(512,256)); de=ImageDraw.Draw(e); d.rectangle((0,0,512,30),fill=(22,84,184))
d.rectangle((20,60,180,256),fill=(60,66,72)); de.rectangle((24,64,176,250),fill=(110,100,80))
for k,c in enumerate(((200,36,40),(236,238,240),(24,96,190),(40,140,70))): x=210+k*70; d.rectangle((x,70,x+58,250),fill=c); d.rectangle((x+6,80,x+52,160),fill=(222,230,236)); de.rectangle((x+6,80,x+52,160),fill=(190,200,206))
put('kiosk',np.asarray(im,np.float32),130,0,None,np.asarray(e))
import line_names as ln
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'; f1=ImageFont.truetype(F,62,index=0); f2=ImageFont.truetype(F,25,index=0)
for k,(en,jp) in enumerate(ln.NAMES[:17]):
    im=Image.new('RGB',(512,128),(246,247,248)); d=ImageDraw.Draw(im); d.rectangle((0,106,512,128),fill=(16,62,150)); d.text((256,38),' '.join(jp) if len(jp)<4 else jp,font=f1,fill=(20,22,26),anchor='mm'); d.text((256,88),en,font=f2,fill=(20,22,26),anchor='mm'); put(f'sign{k}',np.asarray(im),110,0,None,np.asarray(im)*.8)
import ipaint_add
for n,(rgb,rough,metal,em,h) in ipaint_add.tiles().items(): put(n,rgb,rough,metal,h,em)
gy,gx=np.gradient(H); N=np.stack([-gx*.45,-gy*.45,np.ones_like(H)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True); N=((N*.5+.5)*255).round().astype(np.uint8)   # DirectX: +Y down in the image
ipaint_add.finish(dict(ALBD=A,COMP=C,EMIS=E,NORM=N))
for n,a in(('ALBD',A),('COMP',C),('EMIS',E),('NORM',N)): Image.fromarray(a).save(f'{O}/INFRA_{n}.png')
for n,s in(('ALBD','DECAL0'),('COMP','METAL_ROUGH_AO'),('EMIS','EMISSIVE'),('NORM','NORMAL')):
    open(f'{O}/INFRA_{n}.png.xml','w').write(f'<BitmapConfiguration>\n    <BitmapSlot>MTL_BITMAP_{s}</BitmapSlot>\n    <UserFlags Type="_DEFAULT">+QUALITYHIGH</UserFlags>\n    <ForceNoAlpha>{str(n=="COMP").lower()}</ForceNoAlpha>\n</BitmapConfiguration>\n')
