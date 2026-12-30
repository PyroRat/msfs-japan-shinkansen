"""Paints the shared PBR atlas: ALBD (sRGB), COMP (AO / roughness / metal), NORM (DirectX), EMIS.
Body skins are painted by sampling the same parametric surface the meshes are built from, so every
line sits where the geometry is.  Colours and positions follow photographs of JR Central J sets."""
import numpy as np, sys, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
import shape as sh, atlas as at, layout as lay
OUT=sys.argv[1]; S=at.S; rng=np.random.default_rng(11); PXM=1/300.
alb=np.full((S,S,3),120,np.uint8); comp=np.zeros((S,S,3),np.uint8); comp[...]=(255,140,0)
norm=np.zeros((S,S,3),np.uint8); norm[...]=(128,128,255); emis=np.zeros((S,S,3),np.uint8)
WHITE=np.array([.905,.912,.92],np.float32); BLUE=np.array([.045,.115,.40],np.float32); GREY=np.array([.50,.51,.525],np.float32); SILVER=np.array([.62,.63,.65],np.float32)
ROOF=np.array([.70,.705,.71],np.float32); GLASS=np.array([.04,.05,.055],np.float32); RUB=np.array([.035,.035,.04],np.float32)
sm=lambda a:(lambda c:c*c*(3-2*c))(np.clip(a,0,1))
def rr(x,z,cx,cz,w,h,r):
    a=np.abs(x-cx)-w/2+r; b=np.abs(z-cz)-h/2+r
    return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
def noise(h,w,sx,sy,amp):
    n=gaussian_filter(rng.standard_normal((h//4+2,w//4+2)).astype(np.float32),(sy/4,sx/4)); n/=n.std()+1e-6
    return map_coordinates(n,np.mgrid[0:h,0:w].astype(np.float32)/4,order=1)*amp
u8=lambda a:np.clip(a*255+.5,0,255).astype(np.uint8)
def nmap(ht,ppm):
    h=gaussian_filter(ht,.7)*ppm; gy,gx=np.gradient(h); n=np.stack([-gx,-gy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)

class Lay:
    def __init__(s,H,W,px):
        s.c=np.empty((H,W,3),np.float32); s.c[:]=WHITE; s.R=np.full((H,W),.16,np.float32); s.M=np.zeros((H,W),np.float32)
        s.AO=np.ones((H,W),np.float32); s.h=np.zeros((H,W),np.float32); s.E=np.zeros((H,W,3),np.float32); s.px=px
    def ss(s,d,w=None): return np.clip(.5-d/(w or s.px),0,1)
    def line(s,sd,w=.008): return s.ss(np.abs(sd)-w/2)
    def put(s,m,col,r=None,mt=None):
        s.c[:]=s.c*(1-m[...,None])+np.asarray(col,np.float32)*m[...,None]
        if r is not None: s.R=s.R*(1-m)+r*m
        if mt is not None: s.M=s.M*(1-m)+mt*m
    def seam(s,m,dep=.004,dark=.45):
        s.c*=1-m[...,None]*(1-dark); s.h-=m*dep; s.AO*=1-.4*m
    def store(s,x0,y0,ppm):
        H,W=s.R.shape; c=np.clip(s.c,0,1.03)*(.94+.06*s.AO[...,None]); nm=nmap(s.h,ppm)*.5+.5
        cx,cy=max(0,-x0),max(0,-y0); W2=min(W,S-x0); H2=min(H,S-y0); sl=(slice(y0+cy,y0+H2),slice(x0+cx,x0+W2)); cr=(slice(cy,H2),slice(cx,W2))
        alb[sl]=u8(c[cr]); emis[sl]=u8(s.E[cr]); comp[sl]=u8(np.stack([s.AO,s.R,s.M],-1)[cr]); norm[sl]=u8(nm[cr])

def body(sk,X,T,wins=(),doors=(),crew=None,px=PXM,hs=at.STRIP,joint=None,full=True,ww=.50):
    """X: along-car coordinate per column (end car: world x), T: section parameter per row"""
    H,W=len(T),len(X); lead=sk=='lead'
    if lead:
        k=min(W,1000); xi=np.interp(np.linspace(0,W-1,k),np.arange(W),X); tg=np.linspace(0,1,420); Yg,Zg=sh.section('lead',xi,tg)
        co=np.meshgrid(T*419,np.linspace(0,k-1,W),indexing='ij')
        Y,Z=[map_coordinates(g.T.astype(np.float32),co,order=1).astype(np.float32) for g in(Yg,Zg)]
    else:
        tg=np.linspace(0,1,3000); Yg,Zg=sh.section('mid',[0.],tg)
        Y,Z=[np.repeat(np.interp(T,tg,g[0]).astype(np.float32)[:,None],W,1) for g in(Yg,Zg)]
    XX=np.repeat(np.asarray(X,np.float32)[None],H,0); TT=np.repeat(np.asarray(T,np.float32)[:,None],W,1)
    D=(sh.TIP_X-XX) if lead else np.full_like(XX,50.)
    L=Lay(H,W,px); ss=L.ss; line=L.line; TK=sh.T_KEYS
    tcov=lambda t0: np.clip((TT-t0)*hs+.5,0,1)              # coverage of "below parameter t0"
    side=tcov(TK[4]-.012); wall=side*(1-tcov(sh.TS))
    # roof: light grey non-slip centre, white shoulders
    rf=ss(np.abs(Y)-1.13,.10)*(1-tcov(TK[3]))
    if lead: rf*=sm((D-8.4)/1.4)
    L.put(rf,ROOF,.55); L.seam(line(np.abs(Y)-1.18,.006)*(1-tcov(TK[3]))*(sm((D-8.8)/1.0) if lead else 1)*.35,.001,.75)
    # underfloor covers / nose skirt: glossy grey, set back a little
    cov=tcov(sh.TS); L.put(cov,SILVER,.30,.65); L.h-=cov*.004
    L.seam(np.clip(1-np.abs(TT-sh.TS)*hs/1.6,0,1)*.9,.003,.5)
    L.AO*=1-.38*np.clip((TT-.935)/.065,0,1); L.c*=(1-.10*np.clip((TT-.90)/.10,0,1))[...,None]
    L.c*=(1-.035*sm((1.25-Z)/.5)*(1-cov)*side)[...,None]                     # slight road dirt on the lower white
    # blue bands
    if lead:
        ip=lambda xs,zs: np.interp(D,xs,zs).astype(np.float32)
        bt=ip([4.5,5.63,6.99,7.83,8.39,8.70],[1.89,2.03,2.15,2.16,2.11,2.07]); bb=ip([4.5,5.63,6.99,7.83,8.39,8.70],[1.89,1.905,1.97,1.99,2.04,2.07])
        b=ss(np.maximum(np.maximum(Z-bt,bb-Z),np.maximum(4.5-D,D-8.70)*.2))                      # long leaf above the band, pointed at both ends
        b=np.maximum(b,ss(np.maximum(Z-ip([7.61,8.5],[1.94,2.00]),ip([7.61,8.5],[1.94,1.78])-Z))*(D>7.61))
        b=np.maximum(b,ss(np.maximum(Z-1.72,ip([8.79,8.97],[1.72,1.63])-Z))*(D>8.79))
    else: b=np.maximum(ss(np.maximum(Z-2.00,1.78-Z)),ss(np.maximum(Z-1.72,1.63-Z)))
    L.put(b*wall,BLUE,.18)
    # doors
    def door(x,zc,w,h,wz,ww_,wh):
        ok=(np.abs(XX-x)<w/2+.3)*side; sd=rr(XX,Z,x,zc,w,h,.07); L.seam(line(sd,.012)*ok,.005,.38); L.h-=ss(sd)*ok*.0015
        g=rr(XX,Z,x,wz,ww_,wh,.095); L.put(ss(g-.020)*ok,RUB,.6); L.put(ss(g)*ok,GLASS,.05,0); L.h-=ss(g)*ok*.003
        L.E+=(ss(g+.01)*ok)[...,None]*np.array([.80,.68,.48],np.float32)*.5
        return ok
    for x in doors:
        ok=door(x,(lay.DOOR_Z0+lay.DOOR_Z1)/2,lay.DOOR_W,lay.DOOR_Z1-lay.DOOR_Z0,2.69,.39,.58)
        L.seam(ss(np.maximum(np.abs(XX-x)-.50,np.abs(Z-3.195)-.009))*ok*.8,.003,.5)                    # rain strip
        L.put(ss(rr(XX,Z,x,lay.DOOR_Z0-.022,.84,.036,.008))*ok,[.36,.365,.37],.35,.7)                 # sill
        L.put(ss(rr(XX,Z,x+.31,2.18,.040,.15,.015))*ok,[.10,.10,.11],.4); L.h-=ss(rr(XX,Z,x+.31,2.18,.040,.15,.015))*ok*.006
    if crew is not None:
        x=crew; ok=door(x,2.12,.52,1.66,2.51,.27,.60)
        for q in(-.33,.51):
            g=rr(XX,Z,x+q,1.98,.040,1.08,.018); m=ss(g)*ok; L.put(m,[.20,.205,.21],.4,.3); L.h-=m*.012; L.put(ss(g+.012)*ok,[.62,.63,.64],.3,.8)
        L.put(ss(rr(XX,Z,x,lay.DOOR_Z0-.022,.54,.036,.008))*ok,[.36,.365,.37],.35,.7)
    # side windows: flush panes in a black gasket, a seat back and head rest cover showing through
    for x in wins:
        ok=(np.abs(XX-x)<ww/2+.2)*side; g=rr(XX,Z,x,lay.WIN_Z,ww,lay.WIN_H,.115); m=ss(g)*ok
        L.seam(line(g-.004,.007)*ok,.003,.5); L.put(ss(g-.0)*ok,RUB,.55); mg=ss(g+.016)*ok
        L.put(mg,GLASS,.045,0); L.h-=m*.0025
        if full:
            sb=ss(rr(XX,Z,x-.07,2.14,.38,.56,.09),.02)*mg; L.put(sb*.40,[.06,.09,.20]); hr=ss(rr(XX,Z,x-.07,2.33,.27,.15,.05),.025)*mg; L.put(hr*.30,[.55,.55,.52])
            L.c*=(1-.25*mg*sm((Z-2.30)/.3))[...,None]
        L.E+=mg[...,None]*np.array([.95,.82,.60],np.float32)*.55
    k=(D>8.6) if lead else 1.; m=ss(np.abs(Z-.905)-.011)*wall*k; L.put(m,[.05,.05,.055],.6); L.h-=m*.004     # slot row above the covers
    if full: L.put(m*(np.abs(((XX+.03)%.115)-.0575)>.043),[.62,.63,.64],.3)
    # panel joints of the covers, latches
    if joint:
        jx=np.abs(((XX+joint/2)%joint)-joint/2); L.seam(line(jx,.010)*cov*.8,.004,.5)
        lx=np.abs(((XX+joint/4)%(joint/2))-joint/4); L.put(ss(np.hypot(lx,Z-.805)-.014)*cov,[.16,.16,.17],.5); L.h-=ss(np.hypot(lx,Z-.805)-.014)*cov*.003
        L.seam(line(jx,.006)*(1-tcov(TK[1]))*.25,.001,.8)
    if lead:
        ay=np.abs(Y); blur=lambda a,r: gaussian_filter(a,r/px) if full else a
        # cab glazing: windscreen on top of the bubble, quarter-round side panes on its flanks, grey frame and pillars
        zc=np.clip((Z-2.40)/.50,0,1); yp=.45-.03*zc; tb=(TT-TK[4])*17.; top=(TT-TK[3])*9.
        wb=2.40-.02*(ay/.45)**2; wt=2.93-.06*(ay/.45)**2
        ws=np.maximum(np.maximum(wb-Z,Z-wt),np.maximum(ay-yp,top))
        zlo=2.40+.137*(D-4.0); cap=np.where(D>5.75,np.hypot(D-5.75,(Z-2.82)*.9)-.17,-1.)               # side pane: long drop with a round rear end
        sp=np.maximum(np.maximum(np.maximum(zlo-Z,(TK[1]-TT)*12.),np.maximum((yp+.11-ay)*.8,cap)),np.maximum(tb,Z-3.0))
        hull=np.minimum(np.maximum(np.maximum(wb-Z,Z-wt),np.maximum(ay-yp-.11,top)),sp)
        ws=blur(ws,.03); sp=blur(sp,.035); hull=blur(hull,.04); near=(D>3.2)&(D<6.8)
        fr=ss(hull-.032)*near; gl=np.maximum(ss(ws),ss(sp))*near
        L.put(fr,[.62,.63,.65],.32,.2); L.h+=fr*.004; L.put(gl,GLASS*.85,.03,0); L.h-=gl*.006
        L.seam(line(hull-.032,.006)*near*.6,.002,.6)
        if full: L.c*=(1-.35*gl*sm((2.60-Z)/.12)*(ay<yp))[...,None]              # instrument desk behind the screen
        # lamp: black gasket round the opening, dark lens where far LODs have no opening
        s=(TT-TK[6])/(sh.TU-TK[6]); su,sl=sh.lamp_s(sh.TIP_X-np.asarray(X,float)); su=su[None].astype(np.float32); sl=sl[None].astype(np.float32)
        d0,d1=sh.LAMP['d0'],sh.LAMP['d1']; gs=np.maximum(su-s,s-sl)*.55; gd=np.maximum(d0-D,D-d1); g=np.maximum(gs,gd)
        g=np.where((sl-su)<1e-4,np.maximum(gd,np.abs(s-su)*.55),g)
        L.put(ss(g-.020)*(D<2),RUB,.5); inn=ss(g)*(D<2); L.put(inn,[.05,.052,.06],.06,.2)
        if full:
            # nose cover: seam over the top, down in front of the lamps, second seam across the face
            s1=.45+.10*np.clip(ay/.93,0,1)**2+.45*sm((1.33-Z)/.22)*(ay>.6); L.seam(line(D-s1,.007)*(Z>1.33-.6*(ay>.6))*(1-inn)*.6,.003,.6)
            L.seam(line(Z-(1.19-.25*ay**2-.12*ay**6),.006)*(D<s1)*(1-cov)*.5,.002,.65)
            L.seam(line(D-3.25,.006)*side*.35,.002,.7)                            # joint of the nose section
            m=ss(rr(ay,Z,.46,.50,.11,.07,.02))*(D<1.2)*cov; L.put(m,[.03,.03,.035],.8,0); L.h-=m*.01   # slots in the skirt
            # rain gutter above the crew door, hatch below the first door
            gx=np.clip((D-7.55)/1.15,0,1); gz=2.98+.34*gx; lim=np.maximum(7.55-D,D-8.7)
            m=ss(np.maximum(np.abs(Z-gz)-.012,lim))*side; L.put(m,[.78,.79,.80],.3); L.h+=m*.012
            L.AO*=1-.35*ss(np.maximum(np.abs(Z-gz+.03)-.02,lim))*side
            L.seam(line(rr(D,Z,9.33,.85,1.66,.50,.03),.006)*side*.6,.002,.6)
            n=noise(H,W,220,30,.008); L.c*=(1+n*sm((at.D_FRONT-.3-D)/.6)*(1-gl))[...,None]
    return L

# ------------------------------------------------------------------ body skins
P8=8
def rows(h=at.STRIP,pad=P8): return np.clip((np.arange(h+2*pad)-pad+.5)/h,0,1)
x0,y0,w=at.FRONT; a=(np.arange(w+2*P8)-P8+.5)/w; arcF=sh.arc_of_d(at.D_FRONT)
d=np.where(a<=1,sh.d_of_arc(np.clip(a,0,1)*arcF),at.D_FRONT+(a-1)*arcF)
body('lead',sh.TIP_X-d,rows(),crew=sh.TIP_X-lay.L_CREW,doors=[sh.TIP_X-lay.L_DOOR1]).store(x0-P8,y0-P8,at.PPM)
for name,(wins,doors,joint,ww) in {'door':((),[-.52],1.04,.5),'blank':((),(),1.04,.5),'win_std':([-.52,-1.56],(),1.04,.50),'win_green':([-.58,-1.74],(),1.16,.64)}.items():
    x0,y0=at.MODPOS[name]; n=int(round(at.MODLEN[name]*at.PPM)); c=(np.arange(n+2*P8)-P8+.5)/at.PPM
    body('mid',-c,rows(),wins,doors,joint=joint,ww=ww).store(x0-P8,y0-P8,at.PPM)
for k in('lead','std','green'):
    x0,y0,w,h=at.TILES['far_'+k]; u=np.clip((np.arange(w)-4+.5)/at.FARW,0,1); t=np.clip((np.arange(h)-4+.5)/at.FARH,0,1); sk='lead' if k=='lead' else 'mid'
    L=body(sk,sh.u_to_x(sk,u),t,lay.windows(k),lay.doors(k),crew=sh.TIP_X-lay.L_CREW if k=='lead' else None,px=27/at.FARW,hs=at.FARH,full=False,ww=lay.WIN_W[k])
    L.store(x0,y0,40)

# ------------------------------------------------------------------ part tiles
def grid(n): x,y,w,h=at.TILES[n]; return np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
def tile(n,col,rough,metal,var=.04,ht=None,mul=None,em=None,ao=None,ppm=300):
    x,y,w,h=at.TILES[n]; s=(slice(y,y+h),slice(x,x+w)); c=np.empty((h,w,3),np.float32); c[:]=np.asarray(col,np.float32) if np.ndim(col)==1 else col
    c*=1+noise(h,w,14,14,var)[...,None]
    if mul is not None: c*=mul[...,None]
    alb[s]=u8(c); r=np.clip(rough+noise(h,w,20,20,min(.04,var)),0,1); m=metal if np.ndim(metal) else np.full((h,w),metal)
    comp[s]=u8(np.stack([np.ones((h,w)) if ao is None else ao,r,m],-1))
    if ht is not None: norm[s]=u8(nmap(ht,ppm)*.5+.5)
    if em is not None: emis[s]=u8(em)
tile('dark',[.085,.085,.09],.7,.35,.12); tile('metal',[.44,.44,.43],.38,.9,.07); tile('black',[.02,.02,.022],.9,0); tile('white',WHITE,.24,0,.006)
tile('rubber',RUB,.7,0,.05); tile('copper',[.20,.17,.15],.45,.5,.1); tile('grey',GREY,.28,0,.01); tile('roofgrey',ROOF,.55,0,.01); tile('walk',[.34,.28,.23],.9,0,.10)
a,b=grid('frame'); tile('frame',[.50,.51,.52],.5,.2,.06,mul=1-.22*b)
a,b=grid('tread'); tile('tread',[.52,.52,.51],.25,.95,.05,mul=1-.25*np.abs(b-.5))
a,b=grid('spring'); rib=.5+.5*np.cos(b*2*np.pi*7); tile('spring',[.045,.045,.05],.6,0,.05,ht=rib*.012,mul=.55+.6*rib,ao=.6+.4*rib)
a,b=grid('damper'); tile('damper',np.where((b<.42)[...,None],[.62,.62,.60],[.11,.11,.12]).astype(np.float32),np.where(b<.42,.18,.5),np.where(b<.42,.95,.3),.03)
a,b=grid('hood'); jt=np.minimum(1,np.abs(((b*14)%1)-.5)*14); tile('hood',[.80,.775,.67],.62,0,.035,ht=jt*.006,mul=(.55+.45*jt)*(.72+.28*np.clip(a*3,0,1)),ao=.6+.4*jt)
a,b=grid('insul'); rib=.5+.5*np.cos(b*2*np.pi*9); tile('insul',[.78,.76,.72],.35,0,.03,ht=rib*.02,mul=.55+.5*rib,ao=.55+.45*rib)
a,b=grid('horn'); st=((b*7)%1)<.5; tile('horn',np.where(st[...,None],[.92,.74,.06],[.04,.04,.04]).astype(np.float32),.45,0,.03)
a,b=grid('wall'); pl=1-.22*sum(np.exp(-((a-q)/.0012)**2) for q in np.linspace(.08,.92,8))-.2*np.exp(-((b-.88)/.01)**2)
tile('wall',[.80,.805,.815],.36,0,.006,mul=pl*(1-.07*b)*(1-.05*np.clip(noise(256,1024,3,60,1),0,1)))
a,b=grid('cover'); top=b<.40; pl=1-.25*sum(np.exp(-((a-q)/.002)**2) for q in np.linspace(.1,.9,6))
tile('cover',np.where(top[...,None],[.36,.30,.25],[.84,.845,.85]).astype(np.float32),np.where(top,.9,.34),0,.03,mul=pl)
a,b=grid('louvre'); fr=np.minimum(np.minimum(a,1-a)*4,np.minimum(b,1-b))<.10; sl=(a*9)%1; bar=np.abs(sl-.5)>.40
tile('louvre',np.where((fr|bar)[...,None],SILVER*.80,[.03,.03,.035]).astype(np.float32),np.where(fr|bar,.3,.7),np.where(fr|bar,.6,0.),.02,
     ht=np.where(fr|bar,.01,0.),mul=np.where(fr|bar,1,.6+.8*((b*14)%1)),ao=np.where(fr|bar,1,.4))
# wheel face: tyre, web, bolted brake disc, hub
a,b=grid('wheel'); r=np.hypot(a-.5,b-.5)*2; th=np.arctan2(b-.5,a-.5)
bolt=lambda rad,n,sz: np.clip(sum(np.exp(-(((r*np.cos(th)-rad*np.cos(q))**2+(r*np.sin(th)-rad*np.sin(q))**2)/sz**2)) for q in np.arange(n)*2*np.pi/n),0,1)
disc=(r>.30)&(r<.77); col=np.where(disc[...,None],[.40,.40,.41],[.20,.195,.19]).astype(np.float32)
col=np.where((r>.90)[...,None],[.52,.52,.51],col); col=np.where((r<.26)[...,None],[.16,.16,.17],col).astype(np.float32)
mul=1+.10*np.sin(r*260)*disc-.45*bolt(.36,12,.022)-.45*bolt(.71,12,.02)-.5*bolt(.14,6,.02)-.35*(np.abs(r-.285)<.012)-.35*(np.abs(r-.785)<.012)-.25*(np.abs(r-.89)<.008)
tile('wheel',col,np.where(disc,.30,.55),np.where(r>.26,.85,.5),.05,mul=mul,ht=-.004*bolt(.36,12,.022)-.004*bolt(.71,12,.02)+.006*disc)
a,b=grid('axlebox'); r=np.hypot(a-.5,b-.5)*2; th=np.arctan2(b-.5,a-.5)
tile('axlebox',[.47,.48,.49],.45,.3,.04,mul=1-.45*bolt(.62,4,.07)-.3*(np.abs(r-.36)<.03)-.2*(np.abs(r-.86)<.03))
# lamp interior: dark bezel with two bright reflector bowls and a light strip along the lower edge
a,b=grid('lampin'); bowl=np.maximum(np.exp(-(((a-.50)/.10)**2+((b-.5)/.36)**2)),np.exp(-(((a-.74)/.09)**2+((b-.5)/.34)**2)))
strip=np.exp(-((b-.80)/.05)**2)*(a>.12)*(a<.92); ribs=.5+.5*np.cos(a*2*np.pi*40)
col=np.clip(np.array([.06,.062,.07],np.float32)+(.55*bowl**.6+.5*strip)[...,None],0,1)
tile('lampin',col,np.clip(.35-.25*bowl,0.05,1),np.clip(.4+.6*bowl,0,1),.03,mul=1-.12*ribs*(1-bowl),ht=bowl*.01+ribs*.002)
def led(n,colr):
    """projector unit: six emitters in a ring round a dark centre, chrome bezel"""
    a,b=grid(n); x=(a-.5)*2; y=(b-.5)*2; r=np.hypot(x,y); colr=np.array(colr,np.float32)
    lob=np.clip(sum(np.exp(-((x-.44*np.cos(q))**2+(y-.44*np.sin(q))**2)/.21**2) for q in np.arange(6)*np.pi/3+.3),0,1)*(r<.80)
    bez=(r>.80)&(r<.98); glow=np.clip(lob*1.3,0,1)
    col=np.where(bez[...,None],[.78,.79,.80],np.clip(.05+colr*glow[...,None],0,1)).astype(np.float32)
    tile(n,col,np.where(bez,.14,.10),np.where(bez,1.,0.),.0,mul=1-.25*(np.abs(r-.89)<.02),em=np.clip(glow+.10*(r<.8),0,1)[...,None]*colr,ht=np.where(bez,.004,0.))
led('led_w',[1,.97,.90]); led('led_r',[1,.06,.04])

# ------------------------------------------------------------------ lettering
F='C:/Windows/Fonts/'
def font(name,size): return ImageFont.truetype(F+name,size)
def put_img(n,im,rough=.24,metal=None,em=None):
    x,y,w,h=at.TILES[n]; im=im.resize((w,h),Image.LANCZOS); a=np.asarray(im.convert('RGB'),np.float32)/255; s=(slice(y,y+h),slice(x,x+w))
    alb[s]=u8(a); comp[s]=u8(np.stack([np.ones((h,w)),np.full((h,w),rough) if np.ndim(rough)==0 else rough,np.zeros((h,w)) if metal is None else metal],-1)); norm[s]=(128,128,255)
    if em is not None: emis[s]=u8(np.asarray(em.resize((w,h),Image.LANCZOS).convert('RGB'),np.float32)/255)
W8=tuple(int(v*255) for v in WHITE)
def canvas(n,k=4,bg=W8): x,y,w,h=at.TILES[n]; im=Image.new('RGB',(w*k,h*k),bg); return im,ImageDraw.Draw(im),w*k,h*k
def ctext(dr,xy,txt,f,fill,anchor='mm'): dr.text(xy,txt,font=f,fill=fill,anchor=anchor)
for num in[str(q) for q in range(1,17)]:                       # car number plates
    im,dr,w,h=canvas('num_'+num); dr.rounded_rectangle([w*.03,h*.03,w*.97,h*.97],radius=w*.07,fill=(30,52,108))
    ctext(dr,(w/2,h*.52),num,font('arialbd.ttf',int(h*(.74 if len(num)==1 else .62))),(255,255,255)); put_img('num_'+num,im)
for num,txt in(('1','743-1'),('16','744-1'),('3','746-501'),('5','745-301'),('9','736-1')):
    im,dr,w,h=canvas('typ_'+num); ctext(dr,(w/2,h/2),txt,font('arial.ttf',int(h*.78)) if os.path.exists(F+'arial.ttf') else font('arialbd.ttf',int(h*.7)),(105,108,112)); put_img('typ_'+num,im)
im,dr,w,h=canvas('jr'); ctext(dr,(w/2,h/2),'JR',font('arialbi.ttf',int(h*.95)),(232,96,24)); put_img('jr',im)
im,dr,w,h=canvas('nosmoke'); dr.ellipse([w*.05,h*.05,w*.95,h*.95],fill=(255,255,255),outline=(206,32,36),width=int(w*.085))
dr.rectangle([w*.26,h*.46,w*.66,h*.56],fill=(40,40,40)); dr.rectangle([w*.68,h*.46,w*.74,h*.56],fill=(40,40,40)); dr.line([w*.22,h*.22,w*.78,h*.78],fill=(206,32,36),width=int(w*.085)); put_img('nosmoke',im)
im,dr,w,h=canvas('green_mark')                           # green car emblem: four leaves
for q in range(4):
    lf=Image.new('L',(w,h),0); d2=ImageDraw.Draw(lf); d2.ellipse([w*.50,h*.12,w*.86,h*.50],fill=255); lf=lf.rotate(q*90+0,center=(w/2,h/2)); im.paste((38,150,74),mask=lf)
dr.ellipse([w*.44,h*.44,w*.56,h*.56],fill=W8); put_img('green_mark',im)
# N700 Supreme lettering, gold with a darker edge
im,dr,w,h=canvas('logo',3); mask=Image.new('L',(w,h),0); dm=ImageDraw.Draw(mask)
dm.text((w*.045,h*.30),'N700',font=font('arialbi.ttf',int(h*.36)),fill=255,anchor='lm')
dm.text((w*.60,h*.655),'upreme',font=font('georgiaz.ttf',int(h*.20)),fill=255,anchor='lm')
tt=np.linspace(0,1,700); P0=np.array([[.965,.10],[.93,-.06],[.80,.04],[.62,.36],[.42,.66],[.16,.52],[.03,.74],[.10,1.02],[.42,.93],[.585,.70]])
def bez(P,t):
    P=[p for p in P]
    while len(P)>1: P=[(1-t)[:,None]*a+t[:,None]*b for a,b in zip(P[:-1],P[1:])]
    return P[0]
C=bez([np.repeat(p[None],len(tt),0) for p in P0],tt); wd=.010+.034*np.sin(np.pi*np.clip((tt-.08)/.75,0,1))**1.2+.012*np.exp(-((tt-.04)/.04)**2)
for (cx,cy),r in zip(C,wd): dm.ellipse([cx*w-r*h,cy*h-r*h*.9,cx*w+r*h,cy*h+r*h*.9],fill=255)
mk=np.asarray(mask,np.float32)/255; yy=np.linspace(0,1,h)[:,None]; sh_=np.asarray(mask.filter(__import__('PIL.ImageFilter',fromlist=['x']).GaussianBlur(h*.012)),np.float32)/255
gold=np.array([.80,.66,.30])*(1-.38*yy)[...,None]+.16*np.exp(-((yy-.33)/.07)**2)[...,None]+.10*np.exp(-((yy-.66)/.05)**2)[...,None]
edge=np.clip(sh_-mk,0,1)[...,None]; img=np.array(WHITE)[None,None]*(1-mk[...,None])*(1-.55*edge)+np.clip(gold,0,1)*mk[...,None]
x,y,tw,th_=at.TILES['logo']; mks=np.asarray(mask.resize((tw,th_),Image.LANCZOS),np.float32)/255
put_img('logo',Image.fromarray(u8(img)),rough=.22+.10*mks,metal=.85*mks)
# LED displays
def leds(n,draw):
    im,dr,w,h=canvas(n,4,(6,6,8)); draw(dr,w,h); a=np.asarray(im,np.float32)/255
    yy,xx=np.mgrid[0:h,0:w]; dot=(.35+.65*(np.cos(xx*2*np.pi/8.)*.5+.5)*(np.cos(yy*2*np.pi/8.)*.5+.5)); e=Image.fromarray(u8(a*dot[...,None]*1.15)); b=Image.fromarray(u8(np.clip(a*.5*dot[...,None]+.02,0,1)))
    put_img(n,b,rough=.12,em=e)
def dest(dr,w,h):
    dr.rectangle([w*.03,h*.10,w*.33,h*.90],fill=(250,200,20)); jf=font('YuGothB.ttc',int(h*.42)); ctext(dr,(w*.18,h*.30),'のぞみ',font('YuGothB.ttc',int(h*.34)),(10,10,10)); ctext(dr,(w*.18,h*.68),'1',font('arialbd.ttf',int(h*.42)),(10,10,10))
    ctext(dr,(w*.66,h*.33),'博 多',font('YuGothB.ttc',int(h*.50)),(255,255,255)); ctext(dr,(w*.66,h*.76),'次は 品川',font('YuGothB.ttc',int(h*.26)),(255,150,30))
leds('dest',dest)
leds('seat',lambda dr,w,h: ctext(dr,(w/2,h/2),'指定席',font('YuGothB.ttc',int(h*.66)),(60,230,90)))
im,dr,w,h=canvas('setno',4,tuple(int(v*255) for v in GLASS)); ctext(dr,(w/2,h/2),'J1',font('arialbd.ttf',int(h*.8)),(215,220,215)); put_img('setno',im,rough=.05)

Image.fromarray(alb).save(OUT+'/N700S_ALBD.png')
Image.fromarray(norm).save(OUT+'/N700S_NORM.png')
Image.fromarray(comp).resize((2048,2048),Image.BOX).save(OUT+'/N700S_COMP.png')
Image.fromarray(emis).resize((2048,2048),Image.BOX).save(OUT+'/N700S_EMIS.png')
