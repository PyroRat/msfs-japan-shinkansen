"""photo.py: cut-outs for photogrammetry (Exclude TIN) and which bridges and buildings stay whole. Used by place.py.
The simulator pulls everything inside a cut-out down to the ground. A house or bridge that is only partly inside becomes a stretched wall, so
- the cut is as narrow as our own structure,
- bridges above the line (over.pkl, see overpass.py) are not cut at all, the trains run through below them,
- a building that reaches only a little beyond the cut is taken out completely (buildings.pkl), so that no half of it remains."""
import os,pickle,numpy as np,shapely
import section as sec
CORE={'station':18.4,'throat':0.,'portal':16.,'lowportal':6.6,'Viaduct':6.2,'Embankment':6.6}         # half widths; throat: follows the narrowing structure
ROOM={'station':16.,'throat':10.,'portal':0.,'lowportal':0.,'Viaduct':8.,'Embankment':8.}              # so far a building may reach beyond the cut and still be taken out completely
# areas with photogrammetry in MSFS 2024 (World Update 20 and older): here also the terrain is shaped only below our own structure. lon0,lon1,lat0,lat1
CITY=dict(tokyo=(139.55,139.80,35.47,35.70),kyoto=(135.70,135.80,34.95,35.02),osaka=(135.44,135.62,34.68,34.80),hiroshima=(132.38,132.53,34.35,34.45))
BIG=('motorway','trunk','primary','secondary','tertiary','monorail','standard_gauge'); STEP=5.
AIR,IN=6.,4.                                                                            # the photogrammetry of a wall stands up to some metres beside its outline on the map: go that far into the free space behind the house (Shinagawa: with 1 m the whole facade stayed as a curtain). IN: walls that end this little inside our own edge count too
QUIET=dict(tokaido=1000.)                                                               # Tokyo station: cut by hand, no extra space
# measured on the aerial photo, where the map lacks a building: section -> [(side 0 left / 1 right, [(s, half width)])]
HAND=dict(tokaido=[(0,[(6515,0),(6530,15),(6550,17),(6565,20),(6575,26),(6600,29),(6605,0)])])  # Shinagawa: annex and curved ramp north of the station
def incity(g): g=np.atleast_2d(g); return np.any([(g[:,0]>a)&(g[:,0]<b)&(g[:,1]>c)&(g[:,1]<d) for a,b,c,d in CITY.values()],axis=0)
def bridges(spans,END):
    """places along the line where nothing is cut: [(s0,s1)]"""
    R=[]; bad=[(a-10,b+10) for a,b,k in spans if k in('portal','lowportal')]; plat=[(a,b) for a,b,k in spans if k=='station']
    for a,b,c,lv,hw in pickle.load(open(sec.f('over.pkl'),'rb')):
        if any(a<y and b>x for x,y in bad) or b>END or a<0: continue
        if any(a<y and b>x for x,y in plat) and c not in BIG: continue                    # footbridges inside a station belong to the real station, which ours replaces
        if R and a-R[-1][1]<20: R[-1][1]=max(R[-1][1],b)
        else: R.append([a,b])
    return [(a,b) for a,b in R if b-a<=120]
def cuts(spans,at,taper,END,skip=()):
    """-> [polygon] ; spans [(s0,s1,kind)], at(s) -> xy, taper(a,b) -> half width of a throat"""
    keep=bridges(spans,END); B=[shapely.make_valid(shapely.Polygon(x)) for x in pickle.load(open(sec.f('buildings.pkl'),'rb'))]; T=shapely.STRtree(B) if len(B) else None; shapely.prepare(np.array(B,object)) if len(B) else 0
    sp=sorted((a,b,k) for a,b,k in spans if b-a>1); s=np.unique(np.r_[np.arange(0,END,STEP),END]); W=np.zeros((len(s),2)); kind=np.full(len(s),'',object); lim=np.zeros(len(s)); out=0
    for a,b,k in sp:
        i=np.flatnonzero((s>=a-1)&(s<=b+1)); f=taper(a,b) if k=='throat' else None
        for j in i:
            w=f(s[j]) if f else CORE[k]
            if w>W[j,0]: W[j]=w; kind[j]=k; lim[j]=ROOM[k]
    P=np.array([at(x) for x in s]); t=np.array([at(min(END,x+4))-at(max(0,x-4)) for x in s]); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; W0=W.copy()
    if T is not None:
        off=W[:,0]==0; e_=np.flatnonzero(off&np.convolve(~off,np.ones(25),'same').astype(bool)); ray=shapely.linestrings(np.stack([P[e_]-l[e_]*36,P[e_]+l[e_]*36],1)) if len(e_) else []
        beyond=set(T.query(ray,predicate='intersects')[1].tolist()) if len(e_) else set()      # houses that go on behind the end of the cut cannot be taken out completely
        for e,sg in((0,1),(1,-1)):
            j=np.flatnonzero((W[:,0]>0)&(lim>0)); A=P[j]+l[j]*sg*(W0[j,e]-IN)[:,None]; Z=P[j]+l[j]*sg*(W0[j,e]+lim[j]+2*AIR+1)[:,None]; ray=shapely.linestrings(np.stack([A,Z],1)); r,bi=T.query(ray,predicate='intersects')
            for k in np.unique(r):
                w=W0[j[k],e]; b=sorted((lambda c:(np.hypot(*(c-A[k]).T).min(),np.hypot(*(c-A[k]).T).max()))(shapely.get_coordinates(shapely.intersection(ray[k],B[x]))) for x in bi[r==k] if x not in beyond); r1=0.
                quiet=s[j[k]]<QUIET.get(sec.NAME,0); nxt=1e9
                for u,v in b:
                    if u<=max(IN,r1+.3): r1=max(r1,v)             # houses wall to wall count as one
                    else: nxt=u; break
                r0=r1-IN                                                                  # end of the house, seen from our own edge
                if quiet: ok=r0>.05 and r0<lim[j[k]]+.9; air=1.
                else: ok=r1>0 and -IN+.5<r0<lim[j[k]]+.9; air=float(np.clip((nxt-r1)/2,1.,AIR))
                if ok and r0+air>0: W[j[k],e]=w+r0+air; out+=1
        for e,H in HAND.get(sec.NAME,[]): h=np.interp(s,*zip(*H)); W[:,e]=np.where(W[:,e]>0,np.maximum(W[:,e],h),0)
        for e in(0,1): X=W[:,e].copy(); m=(np.r_[kind[1:],['']]==kind); X[:-1]=np.where(m[:-1]&(W[1:,e]>W0[1:,e]),np.maximum(X[:-1],W[1:,e]),X[:-1]); m=(np.r_[[''],kind[:-1]]==kind); X[1:]=np.where(m[1:]&(W[:-1,e]>W0[:-1,e]),np.maximum(X[1:],W[:-1,e]),X[1:]); W[:,e]=X   # the gables too
    on=W[:,0]>0; res=[]
    free=[]                                                                             # stretches with a cut: spans without bridges
    for a,b,k in sp:
        a,b=max(0,a),min(END,b)
        if free and a-free[-1][1]<2: free[-1][1]=max(b,free[-1][1])
        else: free.append([a,b])
    for u,v in list(keep)+list(skip): free=[y for a,b in free for y in(([a,b],) if v<=a or u>=b else ([a,u],[v,b]))]
    for a,b in free:
        if b-a<3: continue
        n=max(1,int(np.ceil((b-a)/600))); E=np.linspace(a,b,n+1)
        for x0,x1 in zip(E[:-1],E[1:]):
            x1=min(b,x1+.5) if x1<b else x1; m=s[(s>x0+.5)&(s<x1-.5)&on]; ss=np.r_[x0,m,x1]; Q=np.array([at(x) for x in ss]); tt=np.array([at(min(END,x+4))-at(max(0,x-4)) for x in ss]); tt/=np.linalg.norm(tt,axis=1)[:,None]; ll=np.c_[-tt[:,1],tt[:,0]]
            i=np.searchsorted(s,ss).clip(0,len(s)-1); i=np.where(on[i],i,np.maximum(i-1,0)); near=np.where(abs(s[np.maximum(i-1,0)]-ss)<abs(s[i]-ss),np.maximum(i-1,0),i); near=np.where(on[near],near,i); w=np.maximum(W[near],5.8)
            g=shapely.Polygon(np.vstack([Q+ll*w[:,:1],(Q-ll*w[:,1:])[::-1]])); g=g if g.is_valid else g.buffer(0); g=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda y:y.area); res.append(np.array(g.simplify(.25).exterior.coords)[:-1])
    print('photogrammetry: cuts',len(res),'vertices',sum(map(len,res)),'bridges kept',len(keep),'km',round(sum(b-a for a,b in keep)/1e3,2),'house edges moved',out)
    return res,keep
