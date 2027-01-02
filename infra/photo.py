"""photo.py: cut-outs for photogrammetry (Exclude TIN) and which bridges and buildings stay whole. Used by place.py.
The simulator pulls everything inside a cut-out down to the ground. A house or bridge that is only partly inside becomes a stretched wall, so
- the cut is as narrow as our own structure,
- bridges above the line (over.pkl, see overpass.py) are not cut at all, the trains run through below them,
- a building that reaches only a little beyond the cut is taken out completely (buildings.pkl), so that no half of it remains."""
import os,pickle,numpy as np,shapely
import section as sec
CORE={'station':18.4,'throat':0.,'portal':16.,'lowportal':6.6,'duct':6.6,'Viaduct':6.2,'Embankment':6.6}         # half widths; throat: follows the narrowing structure
ROOM={'station':16.,'throat':10.,'portal':0.,'lowportal':8.,'duct':8.,'Viaduct':8.,'Embankment':8.}              # so far a building may reach beyond the cut and still be taken out completely
# areas with photogrammetry in MSFS 2024 (World Update 20 and older): here also the terrain is shaped only below our own structure. lon0,lon1,lat0,lat1
CITY=dict(tokyo=(139.08,139.80,35.21,35.70),tokyo_north=(139.68,139.80,35.70,35.79),kyoto=(135.70,135.80,34.95,35.02),osaka=(135.44,135.62,34.68,34.80),hiroshima=(132.38,132.53,34.35,34.45))
BIG=('motorway','trunk','primary','secondary','tertiary','monorail','standard_gauge'); STEP=2.
AIR=6.                                                                            # the photogrammetry of a wall stands up to some metres beside its outline on the map: go that far into the free space behind the house (Shinagawa: with 1 m the whole facade stayed as a curtain).
WIDE,MIN,FACADE=9.5,5.,1.   # open line: the cut takes the edge and the masts of the real viaduct with it (they stand up to 8 m from the middle and otherwise remain as spikes and a wavy wall); large houses stay whole, the cut ends FACADE in front of them, but at least MIN from the middle
# river bridges in photogrammetry areas: section -> [(s0,s1)]. A bridge of its own instead of the viaduct, and a wide cut that takes the whole real bridge out
RIVER=dict(tokaido=[(15790,16205),(22060,22300),(479800,480070)],sanyo=[(4830,5420)],hakata=[(141800,141980),(145270,145490),(146230,146500),(147660,147970)])
river=lambda s:any(a<=s<=b for a,b in RIVER.get(sec.NAME,[]))
QUIET=dict(tokaido=1000.)                                                               # Tokyo station: cut by hand, no extra space
def incity(g): g=np.atleast_2d(g); return np.any([(g[:,0]>a)&(g[:,0]<b)&(g[:,1]>c)&(g[:,1]<d) for a,b,c,d in CITY.values()],axis=0)
def bridges(spans,END):
    """places along the line where nothing is cut: [(s0,s1)]"""
    R=[]; bad=[(a-10,b+10) for a,b,k in spans if k in('portal','lowportal')]; plat=[(a,b) for a,b,k in spans if k=='station']
    for a,b,c,lv,hw in pickle.load(open(sec.f('over.pkl'),'rb')):
        if any(a<y and b>x for x,y in bad) or b>END or a<0 or b-a>120: continue                    # longer: a road that runs along above the line
        if any(a<y and b>x for x,y in plat) and c not in BIG: continue                    # footbridges inside a station belong to the real station, which ours replaces
        if R and a-R[-1][1]<20: R[-1][1]=max(R[-1][1],b)
        else: R.append([a,b])
    return [(a,b) for a,b in R]
def cuts(spans,at,taper,END,skip=(),deep=None,high=None):
    """-> [polygon] ; spans [(s0,s1,kind)], at(s) -> xy, taper(a,b) -> half width of a throat, deep(s) -> (left, right) True where the ground beside the line is higher than the rails, high(s) -> True on a viaduct high above the ground: there the edge of the real viaduct always goes, even if that takes a strip of a lower roof with it"""
    hv=lambda x:high is not None and bool(high(x))
    keep=bridges(spans,END); B=[shapely.make_valid(shapely.Polygon(x)) for x in pickle.load(open(sec.f('buildings.pkl'),'rb'))]; T=shapely.STRtree(B); shapely.prepare(np.array(B,object))
    sp=sorted((a,b,k) for a,b,k in spans if b-a>1); s=np.unique(np.r_[np.arange(0,END,STEP),END]); W=np.zeros((len(s),2)); kind=np.full(len(s),'',object); lim=np.zeros(len(s)); out=0
    for a,b,k in sp:
        i=np.flatnonzero((s>=a-1)&(s<=b+1)); f=taper(a,b) if k=='throat' else None
        for j in i:
            w=f(s[j]) if f else CORE[k]
            if w>W[j,0]: W[j]=w; kind[j]=k; lim[j]=ROOM[k]
    P=np.array([at(x) for x in s]); t=np.array([at(min(END,x+4))-at(max(0,x-4)) for x in s]); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; W0=W.copy()
    adj=pickle.load(open(sec.f('adj.pkl'),'rb')); adj=np.minimum.reduce([np.roll(adj,k,0) for k in(-1,0,1)])[np.minimum((s/10).round().astype(int),len(adj)-1)]
    free=np.isin(kind,('Viaduct','Embankment','lowportal','duct')); hard=np.isin(kind,('station','throat','portal')); q=s<QUIET.get(sec.NAME,-1); gap=np.zeros(len(s),bool)
    for a,b in list(keep)+list(skip): gap|=(s>=a)&(s<=b)
    for e,sg in((0,1),(1,-1)):
        rv=np.array([river(x) for x in s]); side=np.where(rv,16.,WIDE); W[free,e]=np.clip(adj[free,e]-2.2,5.8,side[free])                                        # beside other tracks the cut ends at their ballast
        if deep is not None: c=free&deep(s)[e]; W[c,e]=np.minimum(W[c,e],7.8)                # cutting: the real slopes and retaining walls stay
        base=W[:,e].copy(); R=36.; r,bi=T.query(shapely.linestrings(np.stack([P,P+l*sg*R],1)),predicate='intersects'); m=W0[r,0]>0; r,bi=r[m],bi[m]; ray=shapely.linestrings(np.stack([P[r],P[r]+l[r]*sg*R],1)); g=shapely.intersection(ray,np.array(B,object)[bi]); U,V=np.zeros(len(r)),np.zeros(len(r))
        for n,(x,k) in enumerate(zip(g,r)): d=((shapely.get_coordinates(x)-P[k])@l[k])*sg; U[n],V[n]=d.min(),d.max()
        E=shapely.linestrings(np.stack([P+l*sg*(R-1),P+l*sg*(R+1)],1)); by={}
        for n,b in enumerate(bi): by.setdefault(b,[]).append(n)
        cap=np.full(len(s),99.); want=np.zeros(len(s)); firsts={}
        for n in range(len(r)): firsts.setdefault(r[n],[]).append((U[n],V[n]))
        for b,N in by.items():
            N=np.array(N); k=r[N]; u,v=U[N].min(),V[N].max(); w=base[k].max(); k2=np.arange(max(0,k.min()-1),min(len(s),k.max()+2))
            if v<3.5 or q[k].any(): continue                                              # shops below the viaduct
            far=v>=R-1.5; ok=not far and not gap[k2].any() and (W0[k2,0]>0).all() and (kind[k2]!='portal').all()
            if hard[k].any(): take=ok and v<=W0[k,e].max()+lim[k].max()+.9; near=u<W0[k,e].max()+1
            else: take=ok and ((u<7. and v<=w+ROOM['Viaduct']) or (u<3. and v<=32)); near=u<w+1.5
            if not near: continue
            if take:
                for n in N:
                    nxt=min((x for x,_ in firsts[r[n]] if x>V[n]+.3),default=99.); want[r[n]]=max(want[r[n]],V[n]+float(np.clip((nxt-V[n])/2,.5,AIR)))
                for j in(k.min()-1,k.max()+1):                                               # the gables too
                    if 0<=j<len(s) and kind[j]==kind[np.clip(j,k.min(),k.max())]: want[j]=max(want[j],want[np.clip(j,k.min(),k.max())])
                out+=1
            elif not hard[k].any():
                if hv(s[k[0]]) and B[b].area>1500 and u<7.: continue                            # low halls of a depot under the edge of the viaduct
                for n in N: cap[max(0,r[n]-1):r[n]+2]=np.minimum(cap[max(0,r[n]-1):r[n]+2],max(6.8,U[n]-FACADE) if hv(s[r[n]]) else max(MIN,U[n]-(FACADE if U[n]>7.5 else 2.)))
        X=np.minimum(np.maximum(base,want),np.where(hard,99.,cap)); W[:,e]=np.where(W0[:,0]>0,X,0)
        # Tokyo station and its approach: as before, whole houses only
        if q.any():
            for k in np.flatnonzero(q&(lim>0)):
                r1=max((v-W0[k,e] for u,v in firsts.get(k,[]) if u<=W0[k,e]+1e-6 and v<R-1.5),default=0.); W[k,e]=W0[k,e]+(r1+1 if .05<r1<lim[k]+.9 else 0)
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
            i=np.searchsorted(s,ss).clip(0,len(s)-1); i=np.where(on[i],i,np.maximum(i-1,0)); near=np.where(abs(s[np.maximum(i-1,0)]-ss)<abs(s[i]-ss),np.maximum(i-1,0),i); near=np.where(on[near],near,i); w=np.maximum(W[near],MIN)
            g=shapely.Polygon(np.vstack([Q+ll*w[:,:1],(Q-ll*w[:,1:])[::-1]])); g=g if g.is_valid else g.buffer(0); g=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda y:y.area); res.append(np.array(g.simplify(.25).exterior.coords)[:-1])
    print('photogrammetry: cuts',len(res),'vertices',sum(map(len,res)),'bridges kept',len(keep),'km',round(sum(b-a for a,b in keep)/1e3,2),'house edges moved',out)
    return res,keep
