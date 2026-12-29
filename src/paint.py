"""Paints the shared PBR atlas from the parametric body: ALBD (sRGB), COMP (AO/Rough/Metal), NORM (DirectX), EMIS."""
import numpy as np, sys
from PIL import Image, ImageDraw
from scipy.ndimage import zoom, gaussian_filter, map_coordinates
import shape as sh, atlas as at
OUT=sys.argv[1]; S=at.S; rng=np.random.default_rng(7); PX=.0062
alb=np.full((S,S,3),110,np.uint8); comp=np.zeros((S,S,3),np.uint8); comp[...]=(255,140,0)
norm=np.zeros((S,S,3),np.uint8); norm[...]=(128,128,255); emis=np.zeros((S,S,3),np.uint8)
ss=lambda d,w=PX: np.clip(.5-d/w,0,1)                       # signed distance -> coverage
def rr(x,z,cx,cz,w,h,r):                                     # rounded rectangle sdf
    a=np.abs(x-cx)-w/2+r; b=np.abs(z-cz)-h/2+r
    return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
def noise(h,w,sx,sy,amp):
    n=gaussian_filter(rng.standard_normal((h//4+2,w//4+2)).astype(np.float32),(sy/4,sx/4)); n/=n.std()+1e-6
    return map_coordinates(n,np.mgrid[0:h,0:w].astype(np.float32)/4,order=1)*amp
WHITE=np.array([.905,.915,.925],np.float32); BLUE=np.array([.08,.145,.36],np.float32); SKIRT=np.array([.37,.385,.40],np.float32)
GLASS=np.array([.035,.042,.05],np.float32)

def windows(kind):
    if kind=='std':   return [(10.17-i*1.0376,.53) for i in range(18)],[(11.72,.74),(-8.84,.74)],[(9.92,.36),(-7.45,.74)]
    if kind=='green': return [(8.47-i*1.160,.64) for i in range(17)],[(-11.73,.74)],[(-10.0,.74)]
    d=sh.TIP_X; return [(d-10.6-i*1.0165,.53) for i in range(13)],[(d-9.08,.74),(d-24.15,.74)],[(d-10.6,.36),(d-22.8,.74)]

def strip(kind):
    sk='lead' if kind=='lead' else 'mid'; H,W=at.STRIP+16,S; H0=8
    U=np.clip((np.arange(W)-3.5)/(S-8),0,1); T=np.clip((np.arange(H)-H0+.5)/at.STRIP,0,1)
    ug=np.linspace(0,1,1200); tg=np.linspace(0,1,343); Yg,Zg=sh.section(sk,sh.u_to_x(sk,ug),tg)
    X=np.repeat(sh.u_to_x(sk,U)[None].astype(np.float32),H,0)
    co=np.meshgrid(T*342,U*1199,indexing='ij')
    Y,Z=[map_coordinates(g.T.astype(np.float32),co,order=1).astype(np.float32) for g in(Yg,Zg)]
    TT=np.repeat(T[:,None],W,1)
    c=np.empty((H,W,3),np.float32); c[:]=WHITE; R=np.full((H,W),.26,np.float32); Mt=np.zeros((H,W),np.float32); AO=np.ones((H,W),np.float32); ht=np.zeros((H,W),np.float32); E=np.zeros((H,W,3),np.float32)
    def put(m,col,r=None,mt=None):
        nonlocal R,Mt
        c[:]=c*(1-m[...,None])+np.asarray(col,np.float32)*m[...,None]
        if r is not None: R=R*(1-m)+r*m
        if mt is not None: Mt=Mt*(1-m)+mt*m
    D=sh.TIP_X-X if sk=='lead' else np.full_like(X,50)
    # roof: slightly greyer, matt walkway area
    roof=ss(Y-1.12,.12)*(TT<sh.TU)*(ss(8.6-D,1.2)); put(roof,[.74,.74,.735],.55)
    c*=(1+(noise(H,W,260,5,.012)*np.clip((D-2)/4,0,1))[...,None]*(1+1.8*roof[...,None]))
    # skirt with soft transition line
    zl=np.where(D<4,.93+.09*np.clip(D/4,0,1),1.02); low=ss(Z-zl)*(TT>.4); put(low,SKIRT,.5,.15); ht-=low*.006
    AO*=1-.35*np.clip((.75-Z)/.45,0,1)*(TT>sh.TU)
    # blue bands
    side=(TT>.25)
    if sk=='lead':
        k=np.clip((D-4.6)/3.9,0,1); k=k*k*(3-2*k); hi=2.10+.06*k; lo=2.09-.16*k
        put(ss(np.maximum(Z-hi,lo-Z))*ss(4.6-D)*side,BLUE); put(ss(np.abs(Z-1.80)-.05)*ss(8.55-D)*side,BLUE)
    else: put(ss(np.abs(Z-2.045)-.115)*side,BLUE); put(ss(np.abs(Z-1.80)-.05)*side,BLUE)
    win,doors,signs=windows(kind)
    line=lambda sd,w=.010: ss(np.abs(sd)-w/2)
    def seam(m,dep=.006,dark=.45):
        nonlocal ht,AO; c[:]=c*(1-m[...,None]*(1-dark)); ht-=m*dep; AO=AO*(1-.4*m)
    for x,w in doors:
        sd=rr(X,Z,x,2.335,w,1.87,.09)*1.0; ok=(abs(X-x)<1)*side
        ht-=ss(sd)*ok*.004; seam(line(sd,.016)*ok)
        seam(ss(np.maximum(np.abs(X-x)-w/2-.02,np.abs(Z-3.39)-.012))*ok*.7)       # rain gutter
        g=rr(X,Z,x+.02,2.83,.35,.56,.13); m=ss(g)*ok; put(ss(g-.018)*ok,[.45,.46,.47],.4); put(m,GLASS,.06,0); E+=m[...,None]*np.array([.75,.62,.42])*.55
        put(ss(rr(X,Z,x-w/2+.10,2.15,.05,.16,.02))*ok,[.2,.2,.22],.4)
        c[...]=c
    if sk=='lead':                                                               # crew door + hand rails
        x=sh.TIP_X-8.16; ok=(abs(X-x)<.6)*side; sd=rr(X,Z,x,2.30,.44,1.55,.08); seam(line(sd,.014)*ok)
        g=rr(X,Z,x,2.70,.22,.52,.09); put(ss(g)*ok,GLASS,.06)
        for q in(-.38,.38): m=ss(rr(X,Z,x+q,2.2,.035,1.05,.017))*ok; put(m,[.35,.36,.38],.35,.6); ht+=m*.01
    for i,(x,w) in enumerate(win):
        ok=(abs(X-x)<.6)*side; g=rr(X,Z,x,2.475,w,.555,.15); f=ss(g-.022)*ok; m=ss(g)*ok
        put(f,[.30,.31,.33],.45); ht-=m*.003
        b=[0,0,0,.35,0,.6,0,0,1][int(rng.integers(9))]                             # partly drawn blinds
        blind=ss(-(Z-(2.475+.28-.555*b)))*m; put(m,GLASS*(.8+.5*rng.random()),.05,0); put(blind*.55,[.30,.36,.36],.12)
        E+=(m*(1-.7*blind))[...,None]*np.array([.95,.80,.56],np.float32)*(.55+.25*rng.random())
    for x,w in signs:
        m=ss(rr(X,Z,x,3.15,w,.19,.02))*(abs(X-x)<.6)*side; put(m,[.03,.03,.035],.12)
        if w>.5:
            led=m*ss(rr(X,Z,x,3.15,w*.72,.085,.01))*(np.sin(X*2*np.pi/.021)>-.2)*(noise(H,W,7,60,1)>-.35); E+=led[...,None]*np.array([1,.55,.12],np.float32)*.8
    # body panel joints
    for x in np.arange(-11.2,12,3.2):
        if all(abs(x-q)>.7 for q,_ in doors): seam(line(X-x,.006)*side*(Z>1.02)*(D>9.6)*.25,.001,.7)
    # skirt: panels, vents, latches
    zc=.70
    for x in np.arange(-12.0,14,1.06): seam(line(X-x,.012)*low*(D>1.9)*.8,.005,.45)
    seam(line(Z-.985,.012)*(D>1.2)*side*.8,.004,.5)
    base=-4.28,2.35,3.12
    for x in(base if sk!='lead' else (3.2,-3.35,-4.1)):
        w=1.12 if abs(x)>4.2 or x==3.2 else .7; ok=(abs(X-x)<1)*low; g=rr(X,Z,x,.72,w,.40,.02); m=ss(g)*ok
        sl=.5+.5*np.sin(Z*2*np.pi/.055); put(m,[.05,.05,.055],.6); c*=1+(m*sl*1.6)[...,None]; ht+=m*(sl*.012-.012)
    for x in(-9.6,-7.2,-.9,.5,5.6,7.6,10.3):
        ok=(abs(X-x)<.4)*low; seam(line(rr(X,Z,x,.74,.34,.26,.03),.010)*ok*.8,.003,.5); put(ss(np.hypot(X-x-.1,Z-.74)-.018)*ok,[.12,.12,.12])
    for b in(sh.BOGIE_X,-sh.BOGIE_X):                                              # jack covers and painted bogies (far LODs)
        g=rr(X,Z,b,1.02,.50,.14,.04)*1.; ok=(abs(X-b)<.5)*side; put(ss(g)*ok,[.55,.565,.58],.4); ht+=ss(g,.03)*ok*.018
        zcut=1.8+(.35-1.8)*sh.QCUT; q=(TT-sh.TU)/(1-sh.TU); reg=ss(np.maximum(abs(X-b)-sh.CUT,(sh.QCUT-q)*1.4))*(TT>sh.TU)
        put(reg,[.03,.03,.035],.85,0)
        for dx in(1.25,-1.25): put(reg*ss(np.hypot(X-b-dx,(Z-.43))-.42),[.13,.125,.12],.6,.5)
        put(reg*ss(rr(X,Z,b,.68,3.1,.14,.05)),[.50,.51,.52],.5)
    if sk=='lead':
        # windscreen: dark visor wrapped round the canopy
        ay=np.abs(Y); up=TT<sh.TU
        front=4.12+.55*(ay/.85)**2.6; rear=5.72+.62*np.clip(ay/1.0,0,1.4)**1.5
        sd=np.maximum(np.maximum(front-D,D-rear)*.8,ay-1.16-.02*(D-5)); g=sd+.0
        # round the corners
        a=np.maximum(front-D,0); m=ss(gaussian_filter(sd,3),.012)*up
        put(ss(gaussian_filter(sd,3)-.03,.012)*up,[.10,.105,.11],.35); put(m,GLASS*.8,.04); ht-=m*.004
        put(ss(np.abs(ay-.0)-.008)*m*0,[0,0,0])
        # head light housings
        e=(D-1.17)/.44; f=(ay-(.95+.17*e))/(.125*(1-.35*np.clip(e,-1,1))); r=np.hypot(e,f)
        ll=ss((r-1.0)*.15)*(D<2.2)*up; put(ss((r-1.16)*.15)*(D<2.2)*up,[.42,.43,.45],.35); put(ll,[.06,.06,.07],.1); seam(line((r-1.16)*.15,.010)*(D<2.2)*up,.003)
        # nose cover (coupler hatch) seams
        seam(line(D-(.62+.55*(ay/1.2)**2),.012)*(ay<1.25)*(Z>.9)*.75,.004,.55)
        seam(line(Z-1.30,.008)*(D>.45)*(D<4.5)*side*.25,.001,.75)
    c=np.clip(c,0,1.05)*(.93+.07*AO[...,None])
    put_strip(kind,H0,c,R,Mt,AO,ht,E)

def nmap(ht,ppm=151.,k=1.):
    h=gaussian_filter(ht,.8)*ppm*k; gy,gx=np.gradient(h); n=np.stack([-gx,-gy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)
u8=lambda a: np.clip(a*255+.5,0,255).astype(np.uint8)
def put_strip(kind,H0,c,R,Mt,AO,ht,E):
    y=at.STRIPS[kind]-H0; s=slice(y,y+c.shape[0]); alb[s]=u8(c); emis[s]=u8(E); comp[s]=u8(np.stack([AO,R,Mt],-1)); norm[s]=u8(nmap(ht)*.5+.5)
for k in at.STRIPS: strip(k)

def tile(n,col,rough,metal,var=.05,ht=None,mul=None,em=None,ao=None):
    x,y,w,h=at.TILES[n]; s=(slice(y,y+h),slice(x,x+w)); c=np.empty((h,w,3),np.float32); c[:]=col
    c*=1+noise(h,w,14,14,var)[...,None]; 
    if mul is not None: c*=mul[...,None]
    alb[s]=u8(c); r=np.clip(rough+noise(h,w,20,20,min(.04,var)),0,1); comp[s]=u8(np.stack([np.ones((h,w)) if ao is None else ao,r,np.full((h,w),metal)],-1))
    if ht is not None: norm[s]=u8(nmap(ht,200)*.5+.5)
    if em is not None: emis[s]=u8(em)
g=lambda w,h: np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
a,b=g(512,256)
tile('dark',[.085,.085,.09],.7,.35,.14); tile('metal',[.42,.415,.41],.42,.85,.08); tile('frame',[.50,.51,.52],.5,.2,.07,mul=1-.25*b)
tile('black',[.02,.02,.022],.9,0); tile('white',[.86,.86,.85],.35,0,.02); tile('copper',[.30,.24,.20],.5,.6,.1); tile('roof',[.76,.76,.755],.5,0,.008)
rib=.5+.5*np.cos(b*2*np.pi*34); tile('rib',[.58,.59,.60],.6,0,.03,ht=rib*.006,mul=.72+.28*rib,ao=.7+.3*rib)
a,b=g(1024,256); pl=1-.2*sum(np.exp(-((a-q)/.0015)**2) for q in np.linspace(.12,.88,7)); tile('cover',[.70,.71,.735],.38,0,.006,mul=pl*(1-.08*b))
a,b=g(256,256); r=np.hypot(a-.5,b-.5)*2; tile('wheel',[.30,.29,.28],.5,.75,.08,mul=np.where(r>.86,1.5,np.where(r>.80,.45,np.where(r<.3,.8,1.0)))*(1-.35*(np.abs(r-.55)<.02)))
a,b=g(192,192); r=np.hypot(a-.5,b-.5)*2
def lens(n,col):
    led=np.zeros_like(a)
    for i in range(4): led+=np.exp(-(((a-(.24+.17*i))/.055)**2+((b-.5)/.12)**2))
    led=np.clip(led,0,1); tile(n,[.16,.165,.175],.08,0,.0,mul=np.where(r>.96,.5,1)+led*3.6); 
    x,y,w,h=at.TILES[n]; s=(slice(y,y+h),slice(x,x+w)); emis[s]=u8(np.clip(led*1.4+.12*(r<.95),0,1)[...,None]*np.array(col))
    if n=='lens_r': alb[s]=u8(np.clip(alb[s]/255.*np.array([1.2,.22,.2])+led[...,None]*np.array([.3,0,0]),0,1))
lens('lens_w',[1,.97,.90]); lens('lens_r',[1,.05,.03])
Image.fromarray(alb).save(OUT+'/N700S_ALBD.png')
Image.fromarray(norm).resize((2048,2048),Image.BOX).save(OUT+'/N700S_NORM.png')
Image.fromarray(comp).resize((2048,2048),Image.BOX).save(OUT+'/N700S_COMP.png')
Image.fromarray(emis).resize((1024,1024),Image.BOX).save(OUT+'/N700S_EMIS.png')
