"""Centre line, structures (viaduct / embankment / tunnel / station) and rail height of the Tokaido Shinkansen -> line.pkl, n700s_route.bin
usage: line.py [srtm|gsi], section see section.py"""
import sys,os,json,pickle,struct,io,urllib.request,concurrent.futures as cf,numpy as np
from scipy.ndimage import gaussian_filter1d as gf,median_filter,percentile_filter,minimum_filter1d,maximum_filter1d
from scipy.optimize import linprog
from scipy.interpolate import CubicSpline
from scipy import sparse as sp
from PIL import Image
import section as sec
SRC=sys.argv[1] if len(sys.argv)>1 else 'srtm'
M=111195.;STEP=10.;C0=sec.C0; LA0,LO0=sec.LA,sec.LO; HALF=2.15; J=pickle.load(open(sec.C['join'],'rb')) if sec.C['join'] else None; OV=sec.OVERLAP
loc,geo=sec.loc,sec.geo
P,F=pickle.load(open(sec.C['route'],'rb'))['up']; P=P[::-1]; F=np.r_[F[::-1][1:],0]          # Tokyo -> Osaka, flag i = edge i..i+1
def arc(p): return np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
p=loc(P)
for e,L in(() if J else ((0,60.),(-1,60.))):                                                                     # straight run-out at both termini
    d=p[e]-p[3 if e==0 else -4]; d/=np.linalg.norm(d); q=p[e]+d*L
    if e==0: p=np.vstack([q,p]);F=np.r_[0,F]
    else: p=np.vstack([p,q]);F=np.r_[F,0]
s=arc(p); q=np.arange(0,s[-1],STEP); fl=F[np.clip(np.searchsorted(s,q,'right')-1,0,len(F)-1)]
p=np.c_[np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])]; p=np.c_[gf(p[:,0],4,mode='nearest'),gf(p[:,1],4,mode='nearest')]
def nrm(p): t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; return t,np.c_[-t[:,1],t[:,0]]
t,left=nrm(p); p=p+left*HALF; s=arc(p); q=np.arange(0,s[-1],STEP); fl=fl[np.clip(np.searchsorted(s,q),0,len(fl)-1)]; p=np.c_[np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])]   # up track is right of the centre line
if J:                                                                                              # start on the last nodes of the older section and swing onto the mapped track
    o=loc(J['g'][-OV:]); k=int(np.argmin(np.hypot(*(p-o[-1]).T))); p,fl=p[k:],fl[k:]; u=(p[1]-p[0])/np.hypot(*(p[1]-p[0])); x=(p[0]-o[-1])@u; r=arc(p)+x; d=o[-1]-(p[0]-u*x); w=np.clip(r/400,0,1); w=w*w*(3-2*w); print('seam: side step',np.hypot(*d).round(2),'m')
    p=np.vstack([o,(p+d*(1-w)[:,None])[r>5]]); fl=np.r_[np.full(OV,2),fl[r>5]]; s=arc(p); q=np.arange(0,s[-1],STEP); fl=fl[np.clip(np.searchsorted(s,q),0,len(fl)-1)]; p=np.c_[np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])]
    m=60; i0=OV; T0=p[i0:i0+m].copy(); D=np.zeros((m+3,i0+m+3)); r_=np.arange(m+3)                    # no kink at the seam: the first 600 m are the smoothest curve that leaves in the direction of the older section and ends on the mapped track
    for c,k in((-1,0),(3,1),(-3,2),(1,3)): D[r_,i0-3+r_+k]=c
    lam=1e-5*(np.arange(m)/m)**2; X=np.linalg.solve(D[:,i0:i0+m].T@D[:,i0:i0+m]+np.diag(lam+1e-9),(lam+1e-9)[:,None]*T0-D[:,i0:i0+m].T@(D[:,:i0]@p[:i0]+D[:,i0+m:]@p[i0+m:i0+m+3])); print('seam: moved by up to',np.hypot(*(X-T0).T).max().round(2),'m'); p[i0:i0+m]=X
    e=np.flatnonzero(geo(p)[:,0]<sec.C['b'][1]) if sec.NAME=='sanyo' else []; k=e[0] if len(e) else len(q); q,p,fl=q[:k],p[:k],fl[:k]
    t,left=nrm(p)                                                                                  # the mapped main track is not in the middle between the platforms: move the centre line there, metres to the left
    if sec.NAME=='sanyo':
     for c,o in((32190,1.),(54438,4.5),(160425,14.5)): w=np.clip((abs(q-c)-230)/600,0,1) if c<160000 else np.clip((c-230-q)/600,0,1); p=p+left*(o*(1-w*w*(3-2*w)))[:,None]
    XS=json.load(open(f'data/{sec.NAME}_stations.json',encoding='utf-8')) if sec.NAME!='sanyo' else []      # five points on the middle line between the platforms, from the mapped platform edges
    def foot(P):                                                                                   # place along the line and side offset (+ = left) of points
        b=p[1:]-p[:-1]; o=[]
        for e in P: x=np.clip(((e-p[:-1])*b).sum(1)/(b*b).sum(1),0,1); f=p[:-1]+b*x[:,None]-e; i=int(np.argmin((f*f).sum(1))); l=np.array([-b[i,1],b[i,0]])/np.hypot(*b[i]); o.append((q[i]+x[i]*STEP,-f[i]@l))
        return np.array(o)
    def ease(i0,i1,w,T0):                                                                          # nodes i0..i1 as smooth as possible (least change of curvature), pulled to T0 with weight w
        m=i1-i0; D=np.zeros((m+3,m+6)); r_=np.arange(m+3)
        for c,k in((-1,0),(3,1),(-3,2),(1,3)): D[r_,r_+k]=c
        return np.linalg.solve(D[:,3:m+3].T@D[:,3:m+3]+np.diag(w),w[:,None]*T0-D[:,3:m+3].T@(D[:,:3]@p[i0-3:i0]+D[:,m+3:]@p[i1:i1+3]))
    if XS:                                                                                         # mapping errors inside tunnels: kinks sharper than R 1100 are drawn as a smooth curve
        a=np.unwrap(np.arctan2(t[:,0],t[:,1])); k=np.flatnonzero((np.degrees(abs(np.gradient(a)))>.52)&((fl&1)>0))
        for c in(np.split(k,np.flatnonzero(np.diff(k)>30)+1) if len(k) else []): i0,i1=c[0]-60,c[-1]+60; o=np.flatnonzero((fl&1)==0); i0=max(i0,o[o<c[0]].max()+4); i1=min(i1,o[o>c[-1]].min()-4); X=ease(i0,i1,np.full(i1-i0,1e-9),p[i0:i1]); print('tunnel kink at',c[0]*10,'moved',np.hypot(*(X-p[i0:i1]).T).max().round(1)); p[i0:i1]=X
        t,left=nrm(p)
    for x in XS:                                                                                   # (stations whose tracks fan out: only the middle 200 m count, the ends follow from the curve) the mapped track may run over a side track here: through the platforms the line is their middle, up to 800 m before and behind it is the smoothest curve onto the open line
        E=foot(loc(np.array(x['mid']))); ka,kb=int(E[0,0]//STEP),int(E[-1,0]//STEP)+1; i0,i1=max(OV,ka-80),min(len(p)-3,kb+80); i=np.arange(i0,i1); m=len(i); T0=CubicSpline(E[:,0],loc(np.array(x['mid'])))(np.clip(q[i],E[0,0]-15,E[-1,0]+15)); f0,f1=E[[1,3] if x['near'] else [0,4],0]; w=np.where((q[i]>=f0)&(q[i]<=f1),3e-3,0)
        X=ease(i0,i1,w,T0); d=(ka-i0,kb-i0); print(x['name'],'side offset',E[:,1].round(1),'error at the platform',np.hypot(*(X-T0)[d[0]:d[1]].T).max().round(2),'moved',np.hypot(*(X-p[i]).T).max().round(1)); p[i]=X; t,left=nrm(p)
    s=arc(p); u=np.arange(0,s[-1],STEP); fl=fl[np.clip(np.searchsorted(s,u),0,len(fl)-1)]; p=np.c_[np.interp(u,s,p[:,0]),np.interp(u,s,p[:,1])]; q=u
    if XS: q=np.arange(len(p))*STEP; k=int((foot(loc(np.array(XS[-1]['mid'][-1:])))[0,0]+200)//STEP); q,p,fl=q[:k],p[:k],fl[:k]                     # Hakata: 200 m behind the platforms are enough
t,left=nrm(p); g=geo(p); n=len(q)
def runs(m): e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); return [list(x) for x in zip(e[::2],e[1::2])]
def close(m,gap,mn):
    m=m.copy()
    for a,b in runs(~m):
        if a>0 and b<n and (b-a)*STEP<gap: m[a:b]=True
    for a,b in runs(m):
        if (b-a)*STEP<mn: m[a:b]=False
    return m
tun=close((fl&1)>0,80,60); br=close(((fl&2)>0)&~tun,60,20)&~tun
# ---- terrain
def tiles(z,fn,g):
    N=2**z*256; la=np.radians(g[:,1]); x=(g[:,0]+180)/360*N-.5; y=(1-np.log(np.tan(la)+1/np.cos(la))/np.pi)/2*N-.5; i=np.floor(x).astype(int);j=np.floor(y).astype(int);u,w=x-i,y-j
    ks={(a//256,b//256) for dx in(0,1) for dy in(0,1) for a,b in zip(i+dx,j+dy)}
    with cf.ThreadPoolExecutor(12) as ex: T=dict(ex.map(fn,ks))
    A=lambda i,j:np.array([T[(a//256,b//256)][b%256,a%256] for a,b in zip(i,j)])
    return A(i,j)*(1-u)*(1-w)+A(i+1,j)*u*(1-w)+A(i,j+1)*(1-u)*w+A(i+1,j+1)*u*w
def srtm(k):
    a=np.asarray(Image.open(f'../drive/tiles/12_{k[0]}_{k[1]}.png' if os.path.exists(f'../drive/tiles/12_{k[0]}_{k[1]}.png') else io.BytesIO(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{k[0]}/{k[1]}.png',timeout=60).read())).convert('RGB')).astype(np.float32); return k,a[...,0]*256+a[...,1]+a[...,2]/256-32768
def gsi(k,kind='dem',z=14):
    f=f'gsi/{kind}_{z}_{k[0]}_{k[1]}.png'
    if not os.path.exists(f):
        d=None
        for tr in range(4):
            try: d=urllib.request.urlopen(f'https://cyberjapandata.gsi.go.jp/xyz/{kind}_png/{z}/{k[0]}/{k[1]}.png',timeout=60).read(); break
            except urllib.error.HTTPError as e:
                if e.code==404: d=b''; break
            except Exception: d=None
        if d is None: raise SystemExit('GSI tile failed')
        open(f,'wb').write(d)
    if os.path.getsize(f)==0: return k,np.full((256,256),np.nan)
    a=np.asarray(Image.open(f).convert('RGB')).astype(np.int64); x=a[...,0]*65536+a[...,1]*256+a[...,2]; return k,np.where(x==2**23,np.nan,np.where(x<2**23,x,x-2**24)*.01)
def ground(g):
    if SRC=='srtm': return tiles(12,srtm,g)
    os.makedirs('gsi',exist_ok=True); a=tiles(15,lambda k:gsi(k,'dem5a',15),g); b=tiles(14,gsi,g); return np.where(np.isnan(a),np.where(np.isnan(b),0,b),a)
z0=ground(g); zl=ground(geo(p+left*25)); zr=ground(geo(p-left*25)); zc=np.maximum(ground(geo(p+left*5)),ground(geo(p-left*5)))
if SRC=='srtm':                                                                                     # surface model: strip buildings on flat land
    rel=percentile_filter(z0,90,61)-percentile_filter(z0,10,61); lo=percentile_filter(np.minimum(np.minimum(zl,zr),z0),30,31); zg=np.where(rel<15,gf(lo,8),median_filter(z0,5))
else: zg=np.maximum(z0,zc-.5)
if sec.NAME=='hakata':                                                                                   # mapped tunnels without a hill: the aerial photo shows open track
    for a,b in runs(tun):
        if np.median(z0[a:b])<np.interp((a+b)/2,[max(0,a-6),min(n-1,b+6)],[zg[max(0,a-6)],zg[min(n-1,b+6)]])+2 and (b-a)<40: print('no tunnel at',a*10,b*10); tun[a:b]=False
gl=np.minimum(np.minimum(zl,zr),zg) if SRC!='srtm' else zg                                                # lowest ground beside the line, sees rivers and valleys next to dykes
# ---- stations: name, japanese, lon, lat, type (S = trains stop, platform beside the main track; P = through tracks, loops at the platforms)
ST=[('Tokyo','東京',139.7678,35.6810,'S'),('Shinagawa','品川',139.7404,35.6288,'S'),('Shin-Yokohama','新横浜',139.6174,35.5075,'S'),('Odawara','小田原',139.1553,35.2562,'P'),('Atami','熱海',139.0778,35.1039,'P'),
 ('Mishima','三島',138.9110,35.1263,'P'),('Shin-Fuji','新富士',138.6633,35.1424,'P'),('Shizuoka','静岡',138.3890,34.9717,'P'),('Kakegawa','掛川',138.0147,34.7694,'P'),('Hamamatsu','浜松',137.7347,34.7039,'P'),
 ('Toyohashi','豊橋',137.3817,34.7630,'P'),('Mikawa-Anjo','三河安城',137.0605,34.9690,'P'),('Nagoya','名古屋',136.8816,35.1709,'S'),('Gifu-Hashima','岐阜羽島',136.6856,35.3155,'P'),('Maibara','米原',136.2900,35.3145,'P'),
 ('Kyoto','京都',135.7588,34.9850,'S'),('Shin-Osaka','新大阪',135.5002,34.7335,'S')]
# platform extent (metres along the centre line) measured from the mapped platforms
PL=dict(zip([x[0] for x in ST],[(46,476),(6601,7057),(25639,26061),(76921,77333),(95620,96035),(111642,112086),(135147,135553),(167490,167914),(211328,211724),(238773,239172),(273880,274277),(312402,312812),(341623,342026),(366704,367099),(407933,408360),(475924,476330),(514898,515314)]))
if J and not XS:
    ST=[('Shin-Kobe','新神戸',135.1967,34.7071,'S'),('Nishi-Akashi','西明石',134.9604,34.6669,'P'),('Himeji','姫路',134.6907,34.8264,'P'),('Aioi','相生',134.4743,34.8182,'P'),('Okayama','岡山',133.9181,34.6659,'S')]
    PL=dict(zip([x[0] for x in ST],[(31990,32394),(54230,54645),(85272,85678),(105300,105702),(160215,160635)]))    # Shin-Kobe stands between two tunnel mouths, 16 pieces have to do
if J and XS:
    ST=[(x['name'],x['jp'],0,0,x['type']) for x in XS]; PL={x['name']:tuple(foot(loc(np.array(x['mid'])[[0,-1]]))[:,0]) for x in XS}
NEAR=('Tokyo','Shinagawa','Shin-Yokohama','Atami','Mishima','Nagoya','Kyoto','Shin-Osaka','Shin-Kobe','Okayama','Hiroshima','Kokura','Hakata')            # platforms directly beside the main tracks
stn=[]
for nm,jp,lo,la,ty in ST:
    a,b=PL[nm]; c=round((a+b)/20)*STEP; stn.append(dict(name=nm,**(dict(kind='Side') if nm=='Shin-Kobe' else {}),jp=jp,c=c,off=0.,type=ty,near=nm in NEAR,real=round(b-a),mod=17 if b-a>=406 else 16))
print([(x['name'],round(x['c']/1e3,2),x['real'],x['mod']*25) for x in stn])
sta=np.zeros(n,bool)
for x in stn: sta|=abs(q-x['c'])<=215
if (tun&sta).any(): print('tunnel in station',[(x['name'],int(tun[abs(q-x['c'])<=215].sum())) for x in stn]); tun&=~sta
# ---- rail height
K=np.arange(0,n,5); H=50.; m=len(K); wn=lambda a,f:np.array([f(a[max(0,i-2):i+3]) for i in K])
Tn=wn(tun,np.max)>0; Bn=wn(br,np.mean)>.35; Sn=wn(sta,np.max)>0; zz=wn(zg,np.median); zt=wn(zg,np.max); zm=wn(gl,np.min)
flat=np.zeros(m-1,bool)
for x in stn: flat|=abs((K[:-1]+K[1:])/2*STEP-x['c'])<=375
# the bare-earth model contains the real embankments and cuttings, but not the bridges: beside bridges the ground is already the track level
cut=np.minimum(wn(zl,np.median),wn(zr,np.median))>zz+1.5
tgt=np.where(Bn,8.0,np.where(Sn,7.5,np.where(cut,2.0,1.3))); lo=np.where(Bn,5.0,np.where(Sn,1.5,.9)); near=maximum_filter1d(Tn.astype(float),5)>0; near&=~Tn; tgt[near&~Bn]=1.2; lo[near]=.6
deep=minimum_filter1d(Tn.astype(float),5)>0
A,Bv,cost=[],[],[]
I=sp.identity(m).tocsr(); D1=sp.diags([-1,1],[0,1],(m-1,m)).tocsr(); D2=sp.diags([1,-2,1],[0,1,2],(m-2,m)).tocsr()
G=np.where(flat,.0002*H,.017*H); Cv=np.full(m-2,H*H/12000)
# z ; over ; under ; below(minimum clearance) ; roof(tunnel cover)
Z=sp.csr_matrix; O=lambda r,c=m:Z((r,c)); ks=sp.csr_matrix
Aub=sp.vstack([sp.hstack([D1]+[O(m-1)]*4),sp.hstack([-D1]+[O(m-1)]*4),sp.hstack([D2]+[O(m-2)]*4),sp.hstack([-D2]+[O(m-2)]*4),
  sp.hstack([-I,O(m),O(m),-I,O(m)]),sp.hstack([I,O(m),O(m),O(m),-I])]).tocsr()
bub=np.r_[G,G,Cv,Cv,-(np.where(Tn,-1e4,zt+lo)),np.where(deep,zz-10,1e4)]
Aeq=sp.hstack([I,-I,I,O(m),O(m)]).tocsr(); beq=zz+tgt; zb=[(None,None)]*m
if J: zb[0]=(J['z'][-OV],)*2; zb[1]=(J['z'][-1]+(J['z'][-1]-J['z'][-OV])/4,)*2                     # height and gradient at the seam
w=np.where(Tn,0,1.); ol=np.ones(m)
for it in range(4):                                                                               # contradicting terrain samples (steep slopes, data errors) lose their weight
    wn2=np.where(near&~Bn,2.5,np.where(Bn,.12,np.where(Sn,.12,1.)))*w*ol
    r=linprog(np.r_[np.zeros(m),wn2,wn2*.7,np.where(Bn,.6,3)*w*ol,.3*deep],A_ub=Aub,b_ub=bub,A_eq=Aeq,b_eq=beq,bounds=zb+[(0,None)]*(4*m),method='highs-ipm',options=dict(time_limit=60)); d=r.x[:m]-zz-tgt; ol=np.where(Tn,1,1/np.maximum(1,(abs(d)/8)**1.5)); print(r.status,'nodes off by >15 m',int((abs(d[~Tn])>15).sum()))
zz2=r.x[:m]; z=np.interp(q,q[K],zz2); z=np.where(maximum_filter1d(sta.astype(float),9)>0,z,gf(z,4,mode='nearest'))
if J: w=np.clip((q-40)/160,0,1); z=z+(J['z'][-1]-z[OV-1])*(1-w*w*(3-2*w)); z[:OV]=J['z'][-OV:]
z,br=sec.high(q,z,br)
o=~tun; h=(z-zg)[o]; print('height over ground pct 1 5 25 50 75 95 99',np.percentile(h,[1,5,25,50,75,95,99]).round(1),'bridge',np.percentile((z-zg)[br],[1,5,50,95]).round(1),'max grade',abs(np.diff(z)).max()*100,'buried km',(h<0).sum()/100)
print('km tunnel',tun.sum()/100,'bridge',br.sum()/100,'viaduct runs',len(runs(br)),'tunnels',len(runs(tun)))
# ---- running: down track left (+), up track right (-); both use the heights of the centre line
def running(d):
    pp=p+left*HALF*(1 if d==0 else -1); zz=z; tt=tun; cs=q
    if d: pp,zz,tt,cs=pp[::-1],z[::-1],tun[::-1],q[-1]-q[::-1]
    ss=arc(pp); u=np.arange(0,ss[-1],STEP)
    if J:                                                                                          # the grid of 10 m goes on over the seam: down starts one step after the last node, up ends one step before the first
        e=loc(J['tr'][d]['g'][[-1 if d==0 else 0]])[0]; a=pp[:-1]; b=pp[1:]-a; x=np.clip(((e-a)*b).sum(1)/(b*b).sum(1),0,1); f=np.hypot(*(a+b*x[:,None]-e).T); k=int(np.argmin(f)); at=ss[k]+x[k]*(ss[k+1]-ss[k]); print('seam track',d,'at',at.round(2),'side error',f[k].round(3)); u=np.arange(at+STEP,ss[-1],STEP) if d==0 else np.arange((at-STEP)%STEP,at-STEP+.01,STEP)
    u0=u; P2=np.c_[np.interp(u,ss,pp[:,0]),np.interp(u,ss,pp[:,1])]; c=np.interp(u,ss,cs); zz=np.interp(u,ss,zz); tt=tt[np.clip(np.round(c/STEP).astype(int),0,n-1)]
    hd=gf(np.unwrap(np.arctan2(*np.gradient(P2,axis=0).T)),12,mode='nearest'); cur=abs(np.gradient(hd,STEP)); vl=np.clip(np.sqrt(2.45/np.maximum(cur,1e-6)),18,sec.C['vmax']/3.6); vl=minimum_filter1d(vl,41); stops=[]
    for x in stn:
        if x['type']!='S': continue
        e=x['c'] if d==0 else q[-1]-x['c']; stops.append([x['name'],float(np.interp(e+187.5,c,u))])
    if d: stops=stops[::-1]
    st=[(a,int(round((b-u0[0])/STEP))) for a,b in stops]; u=np.arange(len(u0))*STEP
    v=vl.copy()
    for _,j in st: v[j]=0
    for i in range(1,len(v)): v[i]=min(v[i],np.sqrt(v[i-1]**2+2*max(.65*(1-(v[i-1]/95)**1.5),.12)*STEP))
    for i in range(len(v)-2,-1,-1): v[i]=min(v[i],np.sqrt(v[i+1]**2+2*.6*STEP))
    return dict(p=P2,g=geo(P2),z=zz,tun=tt,v=v,stops=st,s=u,c=c)
tr=[running(0),running(1)]
for k in tr: print(len(k['s']),[(a,round(j/100,2)) for a,j in k['stops']],'>270',(k['v']>75).mean())
pickle.dump(dict(p=p,t=t,left=left,g=g,z=z,zg=zg,gl=gl,**(dict(z0=z0) if sec.NAME=='hakata' else {}),tun=tun,br=br,q=q,stn=stn,tr=tr,src=SRC),open(sec.f('line.pkl'),'wb'))
with open(sec.f('n700s_route.bin'),'wb') as f:
    f.write(b'N7R2'+struct.pack('<i',2))
    for k in tr:
        f.write(struct.pack('<ifi',len(k['s']),STEP,len(k['stops'])))
        for a,i in k['stops']: f.write(struct.pack('<16si',a.encode(),i))
        f.write(np.round(k['g'][:,1]*1e7).astype('<i4').tobytes()+np.round(k['g'][:,0]*1e7).astype('<i4').tobytes()+k['z'].astype('<f4').tobytes()+k['v'].astype('<f4').tobytes()+k['tun'].astype('u1').tobytes())
