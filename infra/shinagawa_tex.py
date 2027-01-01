"""Texture atlas of Shinagawa station: tile layout, and painter ->  python shinagawa_tex.py TEXDIR   (writes SGW_*.png)"""
import sys,os,types,numpy as np
S=2048
T={'track':(0,0,512,512),'conc':(512,0,512,512),'plat':(1024,0,512,512),'office':(1536,0,512,512),
 'podium':(0,512,1024,512),'ribbon':(1024,512,1024,384),'north':(0,1024,1024,384),'glass':(1024,896,512,512),'taka':(1536,896,512,256),'arcade':(1536,1152,512,256),
 'roofw':(0,1408,512,256),'roofb':(512,1408,512,256),'roofg':(1024,1408,512,256),'tube':(1536,1408,512,256),
 'soffit':(0,1664,512,192),'green':(512,1664,256,192),'hvac':(768,1664,256,192),'ballast':(1024,1664,256,192),'terra':(1280,1664,256,192),'louver':(1536,1664,512,128),
 'sign':(1536,1792,512,64),'white':(1024,1856,64,64),'metal':(1088,1856,64,64),'black':(1152,1856,64,64),'blue':(1216,1856,64,64),'brown':(1280,1856,64,64),'yellow':(1344,1856,64,64),'rail':(1408,1856,64,64),'grey':(1472,1856,64,64),
 'plate':(0,1856,512,64),'signs':(512,1856,512,64)}                                     # below y = 1920 nothing: the texture repeats, see AGENTS.md
FLAT=('white','metal','black','blue','brown','yellow','rail','grey')
EDGE=dict(green=(16,3,3,16),hvac=(3,3,3,16),ballast=(3,3,3,16),louver=(3,3,16,16),roofg=(3,16,3,3),tube=(3,16,3,3))      # left, top, right, bottom: tiles beside shining ones, see iatlas.py
def tile_uv(n,a,b):
    x,y,w,h=T[n]; l,t,r,o=EDGE.get(n,(w/2-2 if n in FLAT else 3,)*4); return (x+l+a*(w-l-r))/S,(y+t+b*(h-t-o))/S
def painter(D,seed=7):
    """tools to paint an atlas in this layout: put, base, facade, ribs, text, lettering, save, and the arrays I"""
    from PIL import Image,ImageDraw,ImageFont
    from scipy.ndimage import gaussian_filter
    import iatlas as ia
    R=np.random.default_rng(seed); I=dict(ALBD=np.full((S,S,3),128.),COMP=np.zeros((S,S,3)),EMIS=np.zeros((S,S,3)),H=np.zeros((S,S))); I['COMP'][:]=(255,200,0)
    old=np.asarray(Image.open(f'{D}/INFRA_ALBD.png').convert('RGB')).astype(float); on=np.asarray(Image.open(f'{D}/INFRA_EMIS.png').convert('RGB')).astype(float)
    def noise(h,w,s,a): n=gaussian_filter(R.standard_normal((h,w)),s,mode='wrap'); return a*n/max(n.std(),1e-9)
    def put(n,rgb,rough=200,metal=0,em=None,h=None):
        x,y,w,hh=T[n]; q=np.s_[y:y+hh,x:x+w]; I['ALBD'][q]=rgb; I['COMP'][q]=(255,rough,metal) if np.isscalar(rough) else np.stack([np.full((hh,w),255.),rough,np.broadcast_to(metal,(hh,w))],-1)
        if em is not None: I['EMIS'][q]=em
        if h is not None: I['H'][q]=h
    def base(n,c,a=4,s=6): x,y,w,h=T[n]; return np.asarray(c,float)+(noise(h,w,s,a)+noise(h,w,.7,a*.5))[...,None]
    def cut(n): x,y,w,h=ia.TILES[n]; return old[y:y+h,x:x+w]
    def facade(n,wall,cells,glass=(52,68,80),lit=.45,rough=170,lines=(),mull=0,warm=((255,226,178),(236,240,255))):
        x,y,w,h=T[n]; a=base(n,wall,3); r=np.full((h,w),float(rough)); e=np.zeros((h,w,3)); H=np.zeros((h,w))
        for (u0,v0,u1,v1,c) in lines: a[int(v0*h):max(int(v0*h)+1,int(v1*h)),int(u0*w):max(int(u0*w)+1,int(u1*w))]=c
        for u0,v0,u1,v1 in cells:
            q=np.s_[int(v0*h):int(v1*h),int(u0*w):int(u1*w)]; hh=q[0].stop-q[0].start; g=np.linspace(1.25,.8,hh)[:,None,None]; a[q]=np.asarray(glass)*g*R.uniform(.85,1.2); r[q]=45; H[q]=-2
            if R.random()<lit: e[q]=np.asarray(warm[int(R.random()<.35)])*R.uniform(.25,.75)*np.linspace(1,.6,hh)[:,None,None]
            if mull: a[q[0],int(u0*w):int(u0*w)+mull]=170; e[q[0],int(u0*w):int(u0*w)+mull]=0
        e[:,:8]=0; e[:,-8:]=0; e[:8]=0; e[-8:]=0; put(n,a,r,0,e,H)
    def ribs(n,c,step,dark,rough=120,metal=40,a=3): x,y,w,h=T[n]; q=base(n,c,a,9); s=(np.arange(w)%step)<2; q[:,s]*=dark; put(n,q,rough,metal,None,np.broadcast_to(np.where((np.arange(w)%step)<step//2,1.,0.),(h,w))); return q
    F=next((f for f in('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','C:/Windows/Fonts/YuGothB.ttc','C:/Windows/Fonts/meiryob.ttc','/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf') if os.path.exists(f)),None)
    if not F: raise SystemExit('no Japanese font found')
    def text(n,t,size,bg,fg,em,stroke=1):
        w,h=T[n][2:]; i=Image.new('RGB',(w*2,h*2),bg); ImageDraw.Draw(i).text((w,h),t,font=ImageFont.truetype(F,size*2),fill=fg,anchor='mm',stroke_width=stroke*2,stroke_fill=fg); q=np.asarray(i.resize((w,h),Image.LANCZOS)).astype(float); put(n,q,140,0,q*em)
    def lettering(station,name,line):
        """plain type, no company logos"""
        text('sign',station,36,(196,199,203),(28,34,44),0); x,y,w,h=T['sign']; l=I['ALBD'][y:y+h,x:x+w].mean(-1); I['EMIS'][y:y+h,x:x+w]=((l<110)[...,None]*np.array([235,240,250]))
        text('signs',name,38,(246,247,248),(20,22,26),.7); text('plate',line,26,(18,60,140),(246,247,250),.6,0)
    def save(atlas):
        I['EMIS'][1912:]=0
        gy,gx=np.gradient(gaussian_filter(I['H'],.6)); N=np.stack([-gx*.8,-gy*.8,np.ones_like(gx)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
        for t,a in(('ALBD',I['ALBD']),('COMP',I['COMP']),('EMIS',I['EMIS']),('NORM',(N*.5+.5)*255)):
            Image.fromarray(a.clip(0,255).round().astype(np.uint8)).save(f'{D}/{atlas}_{t}.png'); open(f'{D}/{atlas}_{t}.png.xml','w').write(open(f'{D}/INFRA_{t}.png.xml').read())
    return types.SimpleNamespace(I=I,R=R,put=put,base=base,cut=cut,noise=noise,facade=facade,ribs=ribs,lettering=lettering,save=save)
if __name__=='__main__':
    p_=painter(sys.argv[1]); I,R,put,base,cut,noise,facade,ribs=p_.I,p_.R,p_.put,p_.base,p_.cut,p_.noise,p_.facade,p_.ribs
    put('track',cut('track'),220); put('conc',cut('conc'),215)
    p=cut('plat')*.82; put('plat',p,200)
    # ---- facades: windows are cells (x0,y0,x1,y1) in shares of the tile; warm light in some of them
    G=(150,155,160)
    # podium of the Shinkansen building, 25 m x 14 m: light panels, long dark openings on both levels
    dk=(30,33,37); L=[(0,.0,1,.035,(214,217,220))]
    for k in range(4): L+=[(k/4+.012,.46,k/4+.238,.60,dk),(k/4+.012,.12,k/4+.238,.20,(74,80,86))]
    L+=[(0,.36,1,.375,G),(0,.70,1,.715,G)]+[(k/8,0,k/8+.002,1,G) for k in range(8)]+[(k/4+.02,.505,k/4+.23,.515,(120,124,128)) for k in range(4)]
    facade('podium',(196,199,203),[(k/8+.012,.80,k/8+.113,.93) for k in range(8)],lines=L,lit=.3)
    facade('ribbon',(226,228,230),[(k/16+.003,v,k/16+.0595,v+.125) for v in(.20,.47,.74) for k in range(16)],lines=[(0,v,1,v+.012,G) for v in(.12,.40,.67,.94)],lit=.5)
    facade('north',(214,210,200),[(k/10+.018,v,k/10+.082,v+.15) for v in(.08,.32,.56,.79) for k in range(10)],lines=[(0,v,1,v+.012,(176,172,164)) for v in(.02,.265,.505,.745)],lit=.35)
    facade('glass',(172,178,184),[(i/8+.008,j/8+.008,(i+1)/8-.008,(j+1)/8-.008) for i in range(8) for j in range(8)],glass=(70,96,104),lit=.85)
    facade('office',(206,208,208),[(i/6+.045,j/7+.045,i/6+.125,j/7+.10) for i in range(6) for j in range(7)],lines=[(0,j/7,1,j/7+.004,(168,170,170)) for j in range(7)],lit=.35)
    facade('taka',(205,200,184),[(k/4+.03,.30,k/4+.22,.47) for k in range(4)],lines=[(0,.54,1,.62,(22,92,116)),(0,.62,1,1,(66,64,62)),(0,.0,1,.03,(170,166,152))]+[(k/4,.62,k/4+.03,1,(188,184,172)) for k in range(4)],lit=.6)
    # arcade below the Keikyu platforms towards the street: round arches
    n='arcade'; x,y,w,h=T[n]; a=base(n,(150,144,134),4); yy,xx=np.mgrid[0:h,0:w]; u=(xx%128-64)/54.; ar=(abs(u)<1)&((yy>.55*h)|(((yy-.55*h)/(h*.42))**2+u**2<1)); a[ar]=(44,46,50); e=np.zeros((h,w,3)); e[ar&(yy>.45*h)&(yy<.93*h)]=(150,128,92); ri=(abs(u)<1.09)&((((yy-.55*h)/(h*.46))**2+(u/1.09)**2<1))&~ar&(yy<=.55*h); a[ri]=(92,90,86); e[:,:8]=0; e[:,-8:]=0; e[-8:]=0; put(n,a,190,0,e)
    # ---- roofs
    ribs('roofw',(208,213,216),16,.86); ribs('roofb',(192,184,170),12,.88,170,0); q=ribs('roofg',(158,158,148),16,.88,170,0); q=q.copy(); q[88:104,20:492]=(98,102,98); q[90:102,24:488]=(170,186,180); q[176:182]=(196,198,196); put('roofg',q,170); q=ribs('tube',(176,172,164),21,.86,110,60); q=q.copy(); q[:14]=(120,120,118); put('tube',q,110,60)
    q=base('soffit',(150,153,155),3); e=np.zeros((192,512,3))
    for v in(46,140): q[v:v+7]=(250,250,246); e[v:v+7]=(250,246,232)
    put('soffit',q,190,0,e)
    q=base('green',(118,114,82),9,4); q[:,:]+=noise(192,256,14,6)[...,None]; q[:5]=G;q[:,:5]=G; put('green',q,235)
    q=base('hvac',(158,160,160),4)
    for k in range(26): u,v,p,o=R.integers(4,205),R.integers(4,150),R.integers(16,44),R.integers(14,34); c=R.uniform(120,215); q[v+4:v+o+6,u+4:u+p+6]=84; q[v:v+o,u:u+p]=c; q[v+3:v+o-3:4,u+3:u+p-3]=c*.7
    put('hvac',q,200); b=cut('track')[6:104,8:264]; put('ballast',np.concatenate([b,b[::-1]])[:192],235)
    q=base('terra',(140,128,116),5); yy,xx=np.mgrid[0:192,0:256]; q[(yy%16==0)|(xx%16==0)]*=.86; put('terra',q,225)
    q=base('louver',(188,191,194),3); q[np.arange(128)%9<3]*=.62; put('louver',q,170,20)
    for n,c,r,m in(('white',(226,228,230),150,0),('metal',(150,154,158),110,120),('black',(18,19,21),220,0),('blue',(70,108,136),160,0),('brown',(112,62,56),190,0),('yellow',(226,180,30),190,0),('rail',(134,118,106),120,120),('grey',(118,122,126),200,0)): put(n,np.asarray(c,float),r,m)
    p_.lettering('品川駅  Shinagawa Station','品川  Shinagawa','東海道新幹線  Tokaido Shinkansen'); p_.save('SGW')
