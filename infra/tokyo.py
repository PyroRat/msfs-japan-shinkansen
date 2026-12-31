"""Tokyo station as in reality: curved platforms of the Tokaido (tracks 14 to 19) and the Tohoku Shinkansen (20 to 23), and the Tohoku tracks up to the city motorway. The models are made for this one place.
Input: data/tokyo.json (tokyo_line.py). f = metres along the centre line of the Tokaido (0 = first node, negative = further north), offsets + = east.
tokyo.py OUTDIR          models TKD_Tokyo_* ; place.py takes placements(), outlines() and END from here"""
import os,sys,json,numpy as np
from scipy.interpolate import CubicSpline
from tokyo_line import loc,geo,ZT,NORTH,SOUTH,STEP
END=697.5                                                                           # from here on the line consists of the usual pieces (keeps their 25 m grid)
D=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data/tokyo.json'))); F=np.array(D['f']); O={int(k):np.array([np.nan if x is None else x for x in v]) for k,v in D['track'].items()}; A=np.array(D['line']); _A=CubicSpline(F,A)
def mid(f): return _A(f)
def lft(f): d=_A(f,1); d/=np.linalg.norm(d,axis=-1,keepdims=True); return np.stack([-d[...,1],d[...,0]],-1)
def _ends(k):
    i=np.flatnonzero(np.isfinite(O[k])); return F[i[0]],F[i[-1]]
def _meet(a,b,d=.35):                                                                 # first place in the south where track a lies on track b
    i=np.flatnonzero((F>300)&(abs(O[a]-O[b])<d)); return F[i[0]] if len(i) else _ends(a)[1]
def _meetn(a,b,d=.35):
    i=np.flatnonzero((F<0)&(abs(O[a]-O[b])<d)); return F[i[-1]] if len(i) else _ends(a)[0]
NOSE=44.5                                                                           # the office block north of platforms 16 to 19 starts here
STUB=float(min(_ends(k)[1] for k in(20,21,22,23)))-4                                  # southern ends of the Tohoku tracks
RANGE={20:(_meetn(20,22),STUB),21:(_meetn(21,22),STUB),22:(NORTH,STUB),23:(NORTH,STUB),14:(max(_ends(14)[0],_ends(15)[0]),_meet(14,16)),15:(max(_ends(14)[0],_ends(15)[0]),_meet(15,14)),16:(NOSE+1,_meet(16,17,.2)),17:(NOSE+1,END),18:(NOSE+1,END),19:(NOSE+1,_meet(19,18))}      # 14 and 15 run on beyond their platform, 16 to 19 end at the office block
ZOFF={17:0,18:0,16:.012,19:.012,14:.024,15:.036,22:0,23:0,21:.012,20:.024}              # where tracks run into each other one lies slightly higher, else they flicker
def off(k,f):
    i=np.flatnonzero(np.isfinite(O[k])); return np.interp(f,F[i],O[k][i])
PLAT=[(20,21,42.,465.,'E'),(22,23,45.,455.,'E'),(14,15,42.,451.,'C'),(16,17,47.5,472.5,'C'),(18,19,47.5,472.5,'C')]       # tracks on both sides, extent, operator
EDGE,PH,GT=1.80,1.25,1.30
def pts(f,o):
    """offsets o(f) -> points"""
    f=np.asarray(f,float); return mid(f)+lft(f)*np.asarray(o)[...,None]
def beside(k,f,d):
    """points d metres beside track k (+ = east), square to the track itself"""
    f=np.asarray(f,float); a,b=pts(f-1,off(k,f-1)),pts(f+1,off(k,f+1)); t=(b-a)/np.linalg.norm(b-a,axis=-1,keepdims=True); return pts(f,off(k,f))+np.stack([-t[...,1],t[...,0]],-1)*np.asarray(d)[...,None]
WM,EM=2.45,2.35
def west(ks,f): return np.min([off(k,f) for k in ks],axis=0)
def east(ks,f): return np.max([off(k,f) for k in ks],axis=0)
half=lambda f:(off(15,f)+off(16,f))/2
# decks: name, from, to, western edge, eastern edge, solid building below (station), parapet east
def live(f): return [k for k in O if RANGE[k][0]-12<=f<=RANGE[k][1]+4]
DECK=[('N',NORTH,26.,lambda f:np.min([np.where(f>=RANGE[k][0],off(k,f),off(22,f)) for k in(20,21,22)],axis=0)-2.6,lambda f:np.where(f>=RANGE[14][0]-1.5,off(15,f)+2.6,off(23,f)+2.9),False,True),
 ('W',26.,480.,lambda f:off(20,f)-WM,lambda f:np.where(off(16,f)-off(15,f)<9,half(f),off(15,f)+2.6),True,False),
 ('E',NOSE,480.,lambda f:np.where(off(16,f)-off(15,f)<9,half(f),off(16,f)-2.6),lambda f:off(19,f)+EM,True,True),
 ('S',480.,STUB+4,lambda f:off(20,f)-WM,lambda f:np.maximum(off(19,f)+EM,5.72),False,True),
 ('T',STUB+4,END,lambda f:np.minimum(np.where(f<RANGE[14][1],off(14,f),-2.15),-2.15)-3.57*np.clip((f-600)/90,0,1)-WM*(1-np.clip((f-600)/90,0,1)),lambda f:np.maximum(np.where(f<RANGE[19][1],off(19,f),2.15)+EM+1.22*np.clip((f-600)/90,0,1),5.72),False,True)]
def cuts():
    e=[NORTH,-390,-340,-290,-240,-190,-140,-90,RANGE[14][0]-1.5,26,75,125,175,225,275,325,375,425,480,STUB+4]; e+=list(np.linspace(STUB+4,END,4)[1:]); return e
def chunks():
    """(name, deck names, f0, f1); west and east half of the station are separate models"""
    R=[]; e=cuts()
    for i,(a,b) in enumerate(zip(e[:-1],e[1:])):
        for d in DECK:
            u,v=max(a,d[1]),min(b,d[2])
            if v-u>1: R.append((f'TKD_Tokyo_{d[0]}{i:02d}',d,u,v))
    return R
def frame(a,b): m=(a+b)/2; c=mid(m); l=lft(m); return c,np.array([l[1],-l[0]]),l          # origin, x (south), y (east)
def outline(d,a,b,grow=.3,n=10):
    f=np.arange(a,b+.01,8.) if b-a>8 else np.array([a,b]); f=np.r_[f[f<b-2],b]; x=RANGE[14][0]-1.5; f=np.sort(np.r_[f,x-.02,x+.02]) if a<x-1 and b>x+1 else f; return np.vstack([pts(f,d[3](f)-grow),pts(f,d[4](f)+grow)[::-1]])
def placements():
    """(model, lon, lat, height, heading)"""
    R=[]
    for n,d,a,b in chunks(): c,x,_=frame(a,b); g=geo(c); R.append((n,float(g[0]),float(g[1]),ZT,float(np.degrees(np.arctan2(x[0],x[1]))%360)))
    import tokyo_west; return R+tokyo_west.placements()
def build(d,f0,f1,lv,im):
    """one chunk; im = module imodels (its helpers), lv 3 = finest"""
    import tokyo_west as tw,shapely
    m=im.M(); rib=im.rib; at=im.at; C,X,Y=frame(f0,f1)
    def L(P,z): P=np.asarray(P)-C; return np.c_[P@X,P@Y,np.broadcast_to(np.asarray(z,float),len(P))]
    def v3(w): return (w@X,w@Y,0.)
    def grid(a,b,step): n=max(1,int(round((b-a)/step))); return np.linspace(a-.02*(a==f0),b+.02*(b==f1),n+1)      # chunks overlap by 4 cm, no light shines through the seams
    ST={3:6.25,2:6.25,1:12.5,0:25.}[lv]; clip=lambda a,b:(max(a,f0),min(b,f1))
    name,D0,D1,WE_,EE_,solid,par=d; WE,EE=[lambda f,g=g:g(np.clip(f,f0+.02,f1-.02)) for g in(WE_,EE_)]      # steps of the edge lie exactly between two chunks
    group={'N':(20,21,22,23),'W':(20,21,22,23,14,15),'E':(16,17,18,19)}.get(name,tuple(O))
    # deck
    f=grid(f0,f1,ST); w,e=pts(f,WE(f)),pts(f,EE(f)); tw.fill(m,at,shapely.Polygon(np.vstack([w,e[::-1]])).buffer(0),-.26,'ballast',C,X,Y,{3:(8.,4.),2:(8.,4.),1:(16.,8.),0:(48.,24.)}[lv])
    Yw,Ye=(0,-1,0),(0,1,0)
    if solid:
        rib(m,L(w,-.26),L(w,-13),'conc',Yw)
        if name=='W': rib(m,L(e,-.26),L(e,-13),'conc',Ye)
        else:
            i=pts(f,EE(f)-.2); rib(m,L(i,2.2),L(i,-.26),'wall',Yw,(0,.9)); rib(m,L(i,2.2),L(e,2.2),'conc',(0,0,1),(0,.05)); rib(m,L(e,2.2),L(e,0),'wall',Ye); 
            g=grid(f0,f1,25.) if lv<2 else grid(f0,f1,12.5); r=pts(g,EE(g)); 
            for k in range(len(g)-1): rib(m,L(r[k:k+2],0),L(r[k:k+2],-9),'facade',Ye,ur=(k%2*.5,k%2*.5+.5) if lv>=2 else (0,1))
            rib(m,L(e,-9),L(e,-13),'conc',Ye)
    else:
        for p,s,h in((w,-1,Yw),(e,1,Ye)):
            hs=par and s>0 or name=='T'; f_=WE(f) if s<0 else EE(f)
            if hs: i=pts(f,f_-s*.22); rib(m,L(i,1.0),L(i,-.26),'wall',(0,-s,0),(0,.5)); rib(m,L(i,1.0),L(p,1.0),'conc',(0,0,1),(0,.05))
            rib(m,L(p,1.0 if hs else -.26),L(p,-1.2),'wall',h); i=pts(f,f_-s*1.2)
            if lv>=1: rib(m,L(p,-1.2),L(i,-2.4),'conc',(0,s*.5,-1),(.3,.6))
        rib(m,L(pts(f,WE(f)+(1.2 if lv>=1 else 0)),-2.4 if lv>=1 else -1.2),L(pts(f,EE(f)-(1.2 if lv>=1 else 0)),-2.4 if lv>=1 else -1.2),'conc',(0,0,-1),(.2,.8))
        for x in np.arange(np.ceil(f0/12.5)*12.5+6.25-12.5,f1,12.5):
            if x<f0+.3 or x>f1-.3: continue
            a,b=WE(np.array([x]))[0]+1.8,EE(np.array([x]))[0]-1.8; n=max(2,int(round((b-a)/(6.5 if lv>=2 else 13)))+1)
            for o in np.linspace(a,b,n): c=L(pts([x],[o]),0)[0]; s=.5 if lv>=2 else .45; m.box((c[0]-s,c[1]-s,-13),(c[0]+s,c[1]+s,-2.3 if lv>=1 else -1.2),'conc',skip='+z-z')
    for x,s in((f0,-1),(f1,1)):                                                        # open ends of the decks
        if (abs(x-D0)<.1 or abs(x-D1)<.1) and not abs(x-END)<.1:
            a,b=pts([x],WE(np.array([x])))[0],pts([x],EE(np.array([x])))[0]; r=np.linspace(0,1,5)[:,None]; r=a+(b-a)*r; rib(m,L(r,-.26),L(r,-13 if solid else -2.4),'conc',(s,0,0))
    if name=='N' and abs(f0-RANGE[14][0]+1.5)<.1:                                         # northern end of the siding tracks 14 and 15
        o=np.array([float(off(23,f0-.1))+2.7,float(EE(np.array([f0]))[0])]); r=pts([f0,f0],o); rib(m,L(r,1.0),L(r,-1.2),'wall',(-1,0,0)); rib(m,L(pts([f0+.22]*2,o),1.0),L(pts([f0+.22]*2,o),-.26),'wall',(1,0,0)); rib(m,L(r,1.0),L(pts([f0+.22]*2,o),1.0),'conc',(0,0,1),(0,.05)); rib(m,L(r,-1.2),L(r,-2.4),'conc',(-1,0,0))
    # tracks
    for k in group:
        a,b=clip(*RANGE[k])
        if b-a<1: continue
        if name in'WE' or name in'ST' or name=='N':
            f=grid(a,b,ST if lv>=2 else 12.5 if lv==1 else 25.); z=-.20+ZOFF[k]; rib(m,L(beside(k,f,-2.15),z),L(beside(k,f,2.15),z),'track',(0,0,1))
            if lv>=3:
                for r in(-.7525,.7525):
                    zr=ZOFF[k]*.5; l_,r_=beside(k,f,r-.035),beside(k,f,r+.035); rib(m,L(l_,zr),L(r_,zr),'rail',(0,0,1)); rib(m,L(l_,zr),L(l_,z),'rail',(0,-1,0)); rib(m,L(r_,zr),L(r_,z),'rail',(0,1,0))
                g=grid(a,b,6.25); per=25.; t=(g%per)/per*2-1; zm=6.0+.55*t*t
                for s in(1,-1): rib(m,L(beside(k,g,0),5.02),L(beside(k,g,0),5.05),'black',(0,s,0)); rib(m,L(beside(k,g,0),zm),L(beside(k,g,0),zm+.03),'black',(0,s,0))
        for x,s in((RANGE[k][0],1),(RANGE[k][1],-1)):                                   # buffer stops
            if not f0<=x<f1 or lv<1 or not((k in(14,15,16,17,18,19) and s>0) or (k in(20,21,22,23) and s<0)): continue
            c=L(beside(k,[x+s*.6],[0]),0)[0]; m.box((c[0]-.35,c[1]-1.3,-.2),(c[0]+.35,c[1]+1.3,.75),'conc',skip='-z'); m.box((c[0]-.4,c[1]-1.1,.75),(c[0]+.4,c[1]+1.1,1.15),'red',skip='-z')
    # masts and beams outside the platforms
    if lv>=2:
        for x in np.arange(np.ceil(f0/25)*25,f1-.01,25):
            if any(p[2]-8<x<p[3]+8 for p in PLAT if p[0] in group) and name!='N': continue
            on=[k for k in group if RANGE[k][0]<=x<=RANGE[k][1]]
            if not on: continue
            xa=np.array([x]); a,b=max(west(on,xa)[0]-2.9,WE(xa)[0]+.1),min(east(on,xa)[0]+2.9,EE(xa)[0]-.1); P=L(pts([x,x],[a,b]),0); u=P[1]-P[0]; n=np.linalg.norm(u); u/=n; nrm=np.array([-u[1],u[0],0])
            for c in P: m.box((c[0]-.15,c[1]-.15,-.3),(c[0]+.15,c[1]+.15,7.3),'metal',skip='-z')
            for s in(1,-1): m.quad([P[0]+nrm*s*.12+[0,0,6.75],P[1]+nrm*s*.12+[0,0,6.75],P[1]+nrm*s*.12+[0,0,7.1],P[0]+nrm*s*.12+[0,0,7.1]],'metal',nrm*s)
            for z,s in((6.75,-1),(7.1,1)): m.quad([P[0]-nrm*.12+[0,0,z],P[1]-nrm*.12+[0,0,z],P[1]+nrm*.12+[0,0,z],P[0]+nrm*.12+[0,0,z]],'metal',(0,0,s))
            for k in on: c=L(beside(k,[x],[0]),0)[0]; m.box((c[0]-.05,c[1]-.05,5.1),(c[0]+.05,c[1]+.05,6.75),'metal',skip='+z-z')
    # platforms
    for ka,kb,p0,p1,op in PLAT:
        if ka not in group: continue
        a,b=clip(p0,p1)
        if b-a<1: continue
        f=grid(a,b,ST); W=lambda f,d:beside(ka,f,EDGE+d); E=lambda f,d:beside(kb,f,-EDGE-d); N=lambda f:(W(f,0)+E(f,0))/2; wa,ea=W(f,0),E(f,0); rib(m,L(wa,PH),L(ea,PH),'plat',(0,0,1))
        rib(m,L(wa,PH),L(wa,-.26),'conc',Yw,(0,.15)); rib(m,L(ea,PH),L(ea,-.26),'conc',Ye,(0,.15))
        zr,tile=5.55,'roof' if op=='C' else 'roofe'; hm,he=(zr+.05,zr+.30) if op=='C' else (zr+.75,zr+.18); l,r=W(f,.15),E(f,.15); c=(l+r)/2
        rib(m,L(l,he),L(c,hm),tile,(0,0,1),(0,.5)); rib(m,L(c,hm),L(r,he),tile,(0,0,1),(.5,1)); rib(m,L(l,zr-.1),L(r,zr-.1),'soffit',(0,0,-1)); rib(m,L(l,he),L(l,zr-.1),'white',Yw); rib(m,L(r,he),L(r,zr-.1),'white',Ye)
        for x,s in((p0,-1),(p1,1)):                                                    # end faces, roof and platform
            if f0-.01<=x<=f1+.01 and abs((a if s<0 else b)-x)<.01: g=[x]; rib(m,[*L(W(g,0),PH),*L(E(g,0),PH)],[*L(W(g,0),-.26),*L(E(g,0),-.26)],'conc',(s,0,0),ur=(0,.5)); y=[*L(W(g,.15),he),*L((W(g,.15)+E(g,.15))/2,hm),*L(E(g,.15),he)]; rib(m,y,[(q[0],q[1],zr-.1) for q in y],'white',(s,0,0))
        gates=[(k,s) for k,s in((ka,1),(kb,-1)) if op=='C' and k not in(17,18)]             # the gates at tracks 17 and 18 open, they are pieces of their own (TKD_Gate_*)
        for k,s in gates:
            g=grid(a,b,2.5 if lv>=2 else 12.5 if lv==1 else 25.); u,v=beside(k,g,s*(EDGE+.15)),beside(k,g,s*(EDGE+.33)); rib(m,L(u,PH+GT),L(u,PH),'gate',(0,-s,0)); rib(m,L(v,PH+GT),L(v,PH),'gate',(0,s,0)); lv>=1 and rib(m,L(u,PH+GT),L(v,PH+GT),'white',(0,0,1))
        def local(x): c=L(N([x]),0)[0]; t=L(N([x+2]),0)[0]-L(N([x-2]),0)[0]; t/=np.linalg.norm(t); return c,t,np.array([-t[1],t[0],0])
        def obox(x,hx,hy,z0,z1,tile,top=None,faces='tn'):
            c,t,n=local(x); Q=lambda i,j,z:c+t*hx*i+n*hy*j+[0,0,z]
            for s in(1,-1): m.quad([Q(-1,s,z1),Q(1,s,z1),Q(1,s,z0),Q(-1,s,z0)],tile,n*s); m.quad([Q(s,-1,z1),Q(s,1,z1),Q(s,1,z0),Q(s,-1,z0)],tile,t*s)
            if top: m.quad([Q(-1,-1,z1),Q(1,-1,z1),Q(1,1,z1),Q(-1,1,z1)],top,(0,0,1))
        if lv>=1:
            for x in np.arange(np.ceil((a-6.25)/12.5)*12.5+6.25,b-.01,12.5): obox(x,.18,.18,PH,zr-.1,'white')
            for x in np.arange(np.ceil(a/50)*50,b-12,50):
                if x<a+3: continue
                c,t,n=local(x+3.); sg='sign0' if op=='C' else 'signe'
                for s in(1,-1):
                    o=c+t*s*.06; Q=[o+n*s*1.8*j+[0,0,z] for j,z in((1,3.55),(-1,3.55),(-1,4.45),(1,4.45))]; q=np.array(Q); nn=np.cross(q[1]-q[0],q[3]-q[0]); nn/=np.linalg.norm(nn); uv=((0,1),(1,1),(1,0),(0,0)) if nn@(t*s)>0 else ((1,1),(0,1),(0,0),(1,0)); m.add(q,[t*s]*4,[at.tile_uv(sg,*y) for y in uv],[[0,1,2],[0,2,3]])
                if x+13<b: obox(x+10,4.,1.2,PH,PH+2.6,'kiosk'); obox(x+10,4.2,1.4,PH+2.6,PH+2.75,'white','white')
    if name=='E' and f1-f0>40:                                                         # station name on the outer wall
        x=(f0+f1)/2; q=np.vstack([L(pts([x-5.2,x+5.2],EE(np.array([x-5.2,x+5.2]))+.12),z) for z in(-3.6,-1.)]); m.add(q,[Ye]*4,[at.tile_uv('sign0',*y) for y in((1,1),(0,1),(1,0),(0,0))],[[0,1,3],[0,3,2]])
    return m
def lamps():
    """lines of n700s_bahnhof.txt: pieces of the type Near have their lamps about 9 m on both sides. All 25 m between tracks 17 and 18, every 50 m between 23 and 14 (platforms 22/23 and 14/15) and beside platform 20/21"""
    def one(f,o): f=np.array([f]); c=pts(f,[o])[0]; t=pts(f+2,[o])[0]-pts(f-2,[o])[0]; g=geo(c); return f"Tokyo Near {g[1]:.7f} {g[0]:.7f} {ZT:.2f} {np.degrees(np.arctan2(*t))%360:.2f}"
    R=[one(260-200+25*i,0.) for i in range(17)]
    for f in range(75,451,50): R.append(one(f,float(off(23,f)+off(14,f))/2)); R.append(one(f+25,float(off(20,f+25)+off(21,f+25))/2-9))
    return R
def models(im):
    for n,d,a,b in chunks(): im.export(n,lambda lv,d=d,a=a,b=b:build(d,a,b,lv,im),[70,26,9,.5])
    import tokyo_west; tokyo_west.models(im)
if __name__=='__main__':
    import imodels as im
    models(im)
    for r in im.REP: print(*r)
