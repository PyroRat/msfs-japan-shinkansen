"""Tohoku Shinkansen Tokyo - Ueno - Omiya: centre line, rail height and the two running tracks -> tohoku_line.pkl   (SECTION=tohoku python tohoku_line.py)
Tracks: data/tohoku.json (OpenStreetMap, tohoku_osm.py). The line starts at the northern end of the deck of Tokyo station (tokyo.py, f = -440) and ends at the southern end of the deck of Omiya (omiya.py, s = -850).
The trains run further at both ends, on the tracks of these stations: down (to Omiya) from track 21 to track 17, up from track 14 to track 22. With these tracks every platform is on the left, where the doors of the E5 are.
Heights: the survey has no viaducts, so the rails lie a usual height above the ground, with the slope and curvature of a high-speed line. Fixed are Tokyo (10.8 m), Omiya (25.5 m) and the tunnels."""
import json,heapq,pickle,collections,numpy as np
from scipy.optimize import linprog
from scipy import sparse as sp
from scipy.ndimage import gaussian_filter1d as gf,maximum_filter1d as mx,minimum_filter1d as mn
import section as sec,tokyo as T,omiya as O
from tokyo_line import geo as tgeo
assert sec.NAME=='tohoku'; STEP=10.; HALF=2.15; GRADE=.018; RAMP=.024; NCAR=10
arc=lambda p:np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
def res(p,d=2.): s=arc(p); u=np.linspace(0,s[-1],max(2,int(round(s[-1]/d))+1)); return np.c_[np.interp(u,s,p[:,0]),np.interp(u,s,p[:,1])]
def nrm(p): t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; return t,np.c_[-t[:,1],t[:,0]]
D=json.load(open('data/tohoku.json',encoding='utf-8')); G=collections.defaultdict(list); POS={}
for w in D['tracks']:
    P=sec.loc(np.array(w['p']))
    for n,x in zip(w['n'],P): POS[n]=x
    for a,b,x,y in zip(w['n'][:-1],w['n'][1:],P[:-1],P[1:]): c=np.hypot(*(y-x)); k=c*(4 if w['side'] else 1); G[a].append((b,k,w['flag'])); G[b].append((a,k,w['flag']))
def near(x): return min(POS,key=lambda n:((POS[n]-x)**2).sum())
def path(a,b):
    d={a:0.}; pv={}; Q=[(0.,a)]
    while Q:
        c,k=heapq.heappop(Q)
        if k==b: break
        if c>d[k]: continue
        for j,w,f in G[k]:
            if c+w<d.get(j,1e18): d[j]=c+w; pv[j]=(k,f); heapq.heappush(Q,(c+w,j))
    r=[b]; F=[]
    while r[-1]!=a: k,f=pv[r[-1]]; r.append(k); F.append(f)
    return np.array([POS[n] for n in r[::-1]]),np.array(F[::-1])
om=lambda s,y:sec.loc(O.T2G(O.W([s],[y])))[0]; ty=lambda k,f:sec.loc(tgeo(T.pts(np.atleast_1d(np.asarray(f,float)),T.off(k,np.atleast_1d(np.asarray(f,float))))))
yl=lambda s,y0:min((p.y for a in O.SHIN for p in O.G(a.intersection(O.shapely.LineString([(s,-200),(s,60)]))) if p.geom_type=='Point'),key=lambda v:abs(v-y0))
def follow(y0):
    """the drawn track of Omiya that lies at y0 for s = 14, over its whole length: always the nearest one a few metres further"""
    R={14.:yl(14,y0)}
    for d in(4.,-4.):
        s,y,k=14.,R[14.],0.
        while -200<s+d<336: s+=d; v=yl(s,y+k); k=np.clip(v-y,-.6,.6); y=v; R[s]=y
    a=sorted(R); return lambda s:float(np.interp(s,a,[R[k] for k in a]))
Y17,Y14=follow(17.6),follow(-6.7)                                                     # tracks 17 and 14
# main tracks from Tokyo to the platforms of Omiya
Wd,Fd=path(near(ty(22,-400)[0]),near(om(14,yl(14,17.6)))); We,Fe=path(near(ty(23,-400)[0]),near(om(13,yl(13,-6.7))))
def clean(p): p=res(p); return np.c_[gf(p[:,0],15,mode='nearest'),gf(p[:,1],15,mode='nearest')]
A,B_=clean(Wd),clean(We)
def proj(p,c):
    """places of the points p along the line c and side offsets, + = left"""
    from scipy.spatial import cKDTree
    i=np.clip(cKDTree(c).query(p)[1],1,len(c)-2); s=arc(c); o=[np.full(len(p),1e9),np.zeros(len(p)),np.zeros(len(p))]
    for j in(i-1,i): b=c[j+1]-c[j]; x=np.clip(((p-c[j])*b).sum(1)/(b*b).sum(1),0,1); v=p-c[j]-b*x[:,None]; d=np.hypot(*v.T); m=d<o[0]; L=np.hypot(*b.T); o[0]=np.where(m,d,o[0]); o[1]=np.where(m,s[j]+x*L,o[1]); o[2]=np.where(m,(v[:,1]*b[:,0]-v[:,0]*b[:,1])/L,o[2])
    return o[1],o[2]
tA,lA=nrm(A); sb,ob=proj(A,B_); C=A-lA*(ob/2)[:,None]                                       # middle between both tracks
gap=abs(ob); print('track distance pct 1 50 99',np.percentile(gap,[1,50,99]).round(2))
# start and end of the line
c0=(ty(22,-440)+ty(23,-440))[0]/2; c1=(ty(22,-430)+ty(23,-430))[0]/2; sd,sup=[om(O.S2,y) for y in(yl(O.S2+.5,60),yl(O.S2+.5,-200))]
e0=(sd+sup)/2; print('Omiya deck starts at tracks',sd.round(1),sup.round(1),'distance',np.hypot(*(sd-sup)).round(2))
s0=proj(c0[None],C)[0][0]; s1=proj(e0[None],C)[0][0]; q0=np.arange(s0,s1+.01,2.); s=arc(C); M=np.c_[np.interp(q0,s,C[:,0]),np.interp(q0,s,C[:,1])]
for P,e in((c0,0),(e0,-1)):                                                                 # both ends meet the stations exactly
    d=P-M[e]; r=(q0-q0[0]) if e==0 else (q0[-1]-q0); w=np.clip(1-r/300,0,1); M+=d*(w*w*(3-2*w))[:,None]; print('end moved',np.hypot(*d).round(2))
s=arc(M); n=int(round(s[-1]/STEP)); q=np.arange(n+1)*(s[-1]/n); print('length',s[-1].round(1),'node distance',(s[-1]/n).round(4)); p=np.c_[np.interp(q,s,M[:,0]),np.interp(q,s,M[:,1])]; q=np.arange(n+1)*STEP*1.; t,left=nrm(p); g=sec.geo(p); n+=1
# tunnel and bridge flags of the map
fs=proj(Wd[:-1]+np.diff(Wd,axis=0)/2,p)[0]; fl=Fd[np.abs(fs[None]-q[:,None]).argmin(1)]
fs0=proj(Wd,p)[0]; fl=Fd[np.clip(np.searchsorted(fs0,q,'right')-1,0,len(Fd)-1)]; tun=(fl&1)>0; br=((fl&2)>0)&~tun
def runs(m): e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); return list(zip(e[::2],e[1::2]))
print('tunnels',[(a*10,b*10) for a,b in runs(tun)],'open without bridge',[(a*10,b*10) for a,b in runs(~tun&~br)])
# ground
src=open('line.py',encoding='utf-8').read(); nt={}; import os; os.makedirs('gsi',exist_ok=True)
exec("import os,io,urllib.request,urllib.error,concurrent.futures as cf,numpy as np\nfrom PIL import Image\nSRC='gsi'\n"+src[src.index('# ---- terrain'):src.index('z0=ground(g)')],nt); ground=nt['ground']
z0=ground(g); zl,zr=ground(sec.geo(p+left*25)),ground(sec.geo(p-left*25)); zc=np.maximum(ground(sec.geo(p+left*5)),ground(sec.geo(p-left*5))); zg=np.maximum(z0,zc-.5); gl=np.minimum(np.minimum(zl,zr),zg)

# ---- rail height: linear programme on a grid of 50 m. cost = distance from the usual height above the ground
I=np.arange(0,n,5); m=len(I); H=50.; w5=lambda a,f:np.array([f(a[max(0,i-2):i+3]) for i in I]); gz=w5(np.median([zl,z0,zr],axis=0),np.median); gx=w5(zg,np.max); R=runs(tun); (a1,b1),(a2,b2)=[(a*STEP,b*STEP) for a,b in R]; x=q[I]
intun=(x>a1)&(x<b1)|(x>a2)&(x<b2); free=(x>a1-60)&(x<b1+900)|(x>a2-250)&(x<b2+250); tgt=gz+11.; lo=np.where(free,-1e3,gx+7.)                                     # 11 m: Kanda 10.8 m above sea level at Tokyo, 12 m above the ground at Omiya
# north of Nippori the real tracks climb on a bank that the survey does show (sm. 5240 to 5720): rails 0.7 m above it. Too low, and the photogrammetry of the real tracks covers ours
bx=np.r_[5120.,5140.,np.arange(5240.,5721.,20.)]; bi=(bx/STEP).astype(int); bh=np.array([np.median(ground(sec.geo(p[i]+left[i]*np.array([[-1.5],[0],[1.5]])))) for i in bi])+.7; bank=(x>=5100)&(x<=5720); tgt[bank]=np.interp(x[bank],np.r_[5100.,bx],np.r_[bh[0]-.4,bh])      # between 5140 and 5240 a building and a road bridge hide the ground
fix={0:T.ZT,m-1:O.Z}; pin=[(a1,gz[np.abs(x-a1).argmin()]+6.5),(b1,tgt[np.abs(x-b1).argmin()])]                                                        # the ramp at Akihabara starts as a closed box above the street; at Nippori the line leaves the tunnel in a cutting
E=sp.identity(m,dtype=float,format='csr'); D1=sp.diags([-1.,1.],[0,1],(m-1,m)).tocsr(); D2=sp.diags([1.,-2.,1.],[0,1,2],(m-2,m)).tocsr(); xm=(x[1:]+x[:-1])/2; gr=np.where((xm>a1)&(xm<5750),RAMP,GRADE)*H; cv=np.where((x[1:-1]>4500)&(x[1:-1]<5400),H*H/4000,H*H/9000)
O_=lambda r:sp.csr_matrix((r,m)); ue=(x>2850)&(x<3300); hide=np.where(ue,gz-14.,np.where((x>a1+750)&(x<b1-200),gz-7.5,1e3)); c2=(a2+b2)/2; hide[np.abs(x-c2)<120]=gz[np.abs(x-c2)<120]-7.5    # Ueno really lies 30 m down. Nobody sees it: deep enough to be hidden
A_=sp.vstack([sp.hstack([D1,O_(m-1),O_(m-1),O_(m-1)]),sp.hstack([-D1]+[O_(m-1)]*3),sp.hstack([D2]+[O_(m-2)]*3),sp.hstack([-D2]+[O_(m-2)]*3),sp.hstack([-E,O_(m),O_(m),-E]),sp.hstack([E,O_(m),O_(m),-E])]).tocsr(); b_=np.r_[gr,gr,cv,cv,-lo,hide]
cost=np.where(bank,20.,np.where(intun,.02,np.where(free,.1,1.))); r=linprog(np.r_[np.zeros(m)+1e-6,cost,cost*1.4,np.full(m,30.)],A_ub=A_,b_ub=b_,A_eq=sp.hstack([E,-E,E,O_(m)]).tocsr(),b_eq=tgt,bounds=[((fix[i],)*2 if i in fix else (None,None)) for i in range(m)]+[(0,None)]*(3*m),method='highs'); assert r.status==0,r.message
# a second run keeps the two portals near the wanted heights
k=[int(np.abs(x-u).argmin()) for u,_ in pin]; cost2=np.r_[r.c if hasattr(r,'c') else np.r_[np.zeros(m)+1e-6,cost,cost*1.4,np.full(m,30.)]]; tg2=tgt.copy()
for i,(u,v) in zip(k,pin): tg2[i]=v; cost2[m+i]=cost2[2*m+i]=40.
r=linprog(cost2,A_ub=A_,b_ub=b_,A_eq=sp.hstack([E,-E,E,O_(m)]).tocsr(),b_eq=tg2,bounds=[((fix[i],)*2 if i in fix else (None,None)) for i in range(m)]+[(0,None)]*(3*m),method='highs'); assert r.status==0,r.message
z=np.interp(q,x,r.x[:m]); e=np.r_[2*z[0]-z[30:0:-1],z,2*z[-1]-z[-2:-32:-1]]; z=gf(e,4)[30:-30]; short=r.x[3*m:]
print('limits broken by more than 0.3 m at',[(int(a),round(float(b),1)) for a,b in zip(x,short) if b>.3]); h=(z-zg)[br]; print('viaduct above ground pct 1 5 50 95 99',np.percentile(h,[1,5,50,95,99]).round(1),'steepest',(abs(np.diff(z)).max()*100).round(2),'permille')
# ---- running tracks. pieces: Tokyo (tokyo.py), open line, Omiya (tracks as drawn there)
SH=O.shapely.union_all(O.SHIN)
def omtrack(W,s_end):
    """from the southern end of the deck to s_end on the drawn tracks that lie nearest to the path W"""
    P=O.PLAN.P(O.PLAN.G2T(sec.geo(res(W,2.)))); P=P[(P[:,0]>O.S2)&(P[:,0]<s_end)]; P=P[np.argsort(P[:,0])]; X=np.array([O.shapely.ops.nearest_points(SH,O.shapely.Point(v))[0].coords[0] for v in P]); print('  Omiya: nearest drawn track',np.hypot(*(X-P).T).max().round(2),'m'); X=np.c_[gf(X[:,0],4,mode='nearest'),gf(X[:,1],4,mode='nearest')]; return sec.loc(O.T2G(O.W(X[:,0],X[:,1])))
import shapely.ops
OE=330.; ex=lambda Y,W:omtrack(np.vstack([W[np.hypot(*(W-om(14,Y(14))).T)>8],[om(s,Y(s)) for s in np.arange(16,OE+6,4.)]]),OE)
fn=lambda a,b:np.arange(a,b,-4. if b<a else 4.); sm=lambda u:u*u*(3-2*u)
def tokyo_down():                                                                     # track 21, from f = -175 on together with 22
    f=fn(520,-441); u=np.clip((-f-T.RANGE[21][0]*-1+0)/1,0,1); o=np.where(f>T.RANGE[21][0],T.off(21,f),T.off(22,f)); return sec.loc(tgeo(T.pts(f,o)))
CROSS=(-301.,-232.)                                                                   # crossover from the eastern to the western track, as on the map
def tokyo_up(): f=fn(-440,521); u=sm(np.clip((f-CROSS[0])/(CROSS[1]-CROSS[0]),0,1)); return sec.loc(tgeo(T.pts(f,T.off(23,f)*(1-u)+T.off(22,f)*u)))
def stretch(P,a,b): s=arc(P); u=np.arange(0,s[-1],2.); return np.c_[np.interp(u,s,P[:,0]),np.interp(u,s,P[:,1])]
mid=lambda sg:(p+left*HALF*sg)[3:-3]
K=[np.vstack([tokyo_down(),mid(1),ex(Y17,Wd)]),np.vstack([ex(Y14,We)[::-1],mid(-1)[::-1],tokyo_up()])]
PLAT=dict(Tokyo=(42.,465.),Ueno=None,Omiya=(-178.,246.)); UENO=3070.; tr=[]
for d,P in enumerate(K):
    P=stretch(P,0,0); P=np.c_[gf(P[:,0],6,mode='nearest'),gf(P[:,1],6,mode='nearest')]; s=arc(P); N=int(s[-1]//STEP); u=np.arange(N+1)*STEP; P=np.c_[np.interp(u,s,P[:,0]),np.interp(u,s,P[:,1])]; c,o=proj(P,p); before=np.hypot(*(P-p[0]).T); ends=(c<.5)|(c>q[-1]-.5); zz=np.interp(c,q,z)
    tt=tun[np.clip((c/STEP).round().astype(int),0,n-1)]; G_=sec.geo(P); w=np.hypot(*np.diff(P,axis=0).T); print('track',d,len(P),'nodes, spacing',w.min().round(3),w.max().round(3),'side offset on the open line',np.percentile(o[~ends],[1,50,99]).round(2))
    hd=gf(np.unwrap(np.arctan2(*np.gradient(P,axis=0).T)),3,mode='nearest'); cur=abs(np.gradient(hd,STEP)); v=mn(np.clip(np.sqrt(1.6/np.maximum(cur,1e-6)),60/3.6,sec.C['vmax']/3.6),21); v[(c<UENO+300)]=np.minimum(v[(c<UENO+300)],110/3.6)
    at=lambda X:int(np.hypot(*(P-X).T).argmin()); tf=lambda f:at(ty(21 if d==0 else 22,f)[0]); of=lambda s:at(om(s,(Y17 if d==0 else Y14)(s))); uf=lambda s:at(p[int(s/STEP)])
    half=NCAR*12.5; sg=1 if d==0 else -1; cT,cO=sum(PLAT['Tokyo'])/2,sum(PLAT['Omiya'])/2
    S=[('Tokyo',tf(cT-sg*half),sorted((tf(42),tf(465)))),('Ueno',uf(UENO+sg*half),sorted((uf(UENO-205),uf(UENO+205)))),('Omiya',of(cO+sg*half),sorted((of(-178),of(246))))]; S=S if d==0 else S[::-1]
    for _,j,_ in S: v[j]=0
    for i in range(1,len(v)): v[i]=min(v[i],np.sqrt(v[i-1]**2+2*max(.65*(1-(v[i-1]/95)**1.5),.12)*STEP))
    for i in range(len(v)-2,-1,-1): v[i]=min(v[i],np.sqrt(v[i+1]**2+2*.6*STEP))
    print('  stops',[(a,j,(b[0],b[1])) for a,j,b in S],'behind the first stop',S[0][1]*10,'m, curve radius at least',round(1/cur[3:-3].max()),'m'); assert S[0][1]*10>=NCAR*25+15
    tr.append(dict(p=P,g=G_,z=zz,tun=tt,v=v,s=u,c=c,stops=[(a,j) for a,j,_ in S],plat=[b for _,_,b in S]))
if __name__=='__main__':
    pickle.dump(dict(p=p,t=t,left=left,g=g,z=z,zg=zg,gl=gl,tun=tun,br=br,q=q,stn=[],tr=tr,src='gsi'),open('tohoku_line.pkl','wb'))
    for i in range(0,n,50): print(i*10,'T' if tun[i] else 'B' if br[i] else '-','ground',zg[i].round(1),'rail',z[i].round(1),end=' | ')
