"""Tokyo station, the conventional lines beside the Shinkansen: tracks 1 to 10 with platforms and throats, the Chuo line (1, 2) one storey higher. No trains run here.
tokyo_west.py data SEGMENTS.parquet INFRASTRUCTURE.parquet BUILDINGS.parquet   map data (Overture/OpenStreetMap) -> data/tokyo_west.json
tokyo.py calls placements(), models() and cutouts(). Coordinates: true metres around the station (tokyo_line.loc); u = southwards along the station, v = east"""
import os,sys,json,numpy as np,shapely
from scipy.ndimage import gaussian_filter1d as gf
from tokyo_line import loc,geo,ZT
FILE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data/tokyo_west.json')
X=np.array([-.32,-1.]); X/=np.hypot(*X); Y=np.array([-X[1],X[0]]); U0,U1=-292.,322.          # north and south end
CHUO=('ad1df98d','fb4dd9fb','05bdd188','13ffde1b','01d48ee6','cf6f41c5','52d9cc67','e6e8ede0'); HIGH=7.5       # height of the Chuo line above the others: not surveyed, a full storey
SHIN=('a041fa28','c6d82ba3','4a0a16b6','014fd262','434e7f64','c58a220a','a92725de','c394b5aa')
PLAT={'1;2':('13ffde1b','05bdd188'),'3;4':('836ad1b9','b6a689f9'),'5;6':('64cb4b1b','95a0a652'),'7;8':('17e6182e','05e7038d'),'9;10':('d471da54','712a8ef9')}
EDGE,PH,HW=1.62,1.10,1.60                                                               # narrow gauge: platform edge, platform height, half width of the track ribbon
def data(seg,inf,bld):
    import pyarrow.parquet as pq; D=dict(track={},plat={},house=[]); box=shapely.Polygon([X*a+Y*b for a,b in((U0-20,-200),(U1+20,-200),(U1+20,200),(U0-20,200))])
    for r in pq.read_table(seg).to_pylist():
        n=(r['names'] or {}).get('primary') or ''; i=r['id'][:8]
        if r['class']!='standard_gauge' or i in SHIN or any(x in n for x in('新幹線','京葉','総武','横須賀')): continue
        c=loc(shapely.get_coordinates(shapely.from_wkb(r['geometry']))); c=c if c[0]@X<c[-1]@X else c[::-1]; g=shapely.LineString(c).intersection(box)
        if g.is_empty or g.length<8: continue
        g=max(getattr(g,'geoms',[g]),key=lambda q:q.length)
        if min([x['value'] for x in r['level_rules'] or []] or [0])<0 and not n: continue
        k=max(3,int(round(g.length/2))); c=np.array([g.interpolate(t,normalized=True).coords[0] for t in np.linspace(0,1,k+1)]); e=c.copy(); w=np.minimum(np.arange(k+1),np.arange(k+1)[::-1])/6
        for j in(0,1): e[:,j]=gf(np.r_[2*c[0,j]-c[12:0:-1,j],c[:,j],2*c[-1,j]-c[-2:-14:-1,j]] if k>14 else c[:,j],2.5)[12 if k>14 else 0:][:k+1]
        D['track'][i]=e.round(2).tolist()
    for r in pq.read_table(inf).to_pylist():
        s=dict(r['source_tags'] or {})
        if r['class']=='platform' and s.get('ref') in PLAT and s.get('level')=='2' and abs(c:=loc(shapely.get_coordinates(shapely.from_wkb(r['geometry'])))).max()<400: D['plat'][s['ref']]=c.round(2).tolist()
    area=shapely.LineString([X*-520+Y*120,X*0,X*640]).buffer(260)
    for r in pq.read_table(bld).to_pylist():
        if r['class']=='roof' or r['is_underground']: continue
        g=shapely.from_wkb(r['geometry'])
        for p in getattr(g,'geoms',[g]):
            c=loc(shapely.get_coordinates(p.exterior))
            if p.exterior and shapely.Polygon(c).intersects(area) and shapely.Polygon(c).area>40: D['house'].append(c.round(2).tolist())
    json.dump(D,open(FILE,'w'),separators=(',',':')); print(len(D['track']),'tracks',list(D['plat']),len(D['house']),'houses')
class Line:
    """track or edge as a smooth line, s from the north"""
    def __init__(o,P): o.P=np.asarray(P,float); o.s=np.r_[0,np.cumsum(np.hypot(*np.diff(o.P,axis=0).T))]; o.L=o.s[-1]; o.g=shapely.LineString(o.P); o.T=np.gradient(o.P,axis=0); o.T/=np.linalg.norm(o.T,axis=1)[:,None]; o.u=o.P@X
    def at(o,s,d=0.):
        p=np.stack([np.interp(s,o.s,o.P[:,j]) for j in(0,1)],-1); t=np.stack([np.interp(s,o.s,o.T[:,j]) for j in(0,1)],-1); t/=np.linalg.norm(t,axis=-1,keepdims=True); e=o.s; q=(np.minimum(s,0)+np.maximum(s-o.L,0))[...,None] if np.ndim(s) else min(s,0)+max(s-o.L,0); return p+t*q+np.stack([-t[...,1],t[...,0]],-1)*np.asarray(d)[...,None]
    def part(o,a,b):
        """range of s with a <= u <= b"""
        s0,s1=np.interp(np.clip([a,b],o.u[0],o.u[-1]),o.u,o.s); return s0,s1
D=json.load(open(FILE)) if os.path.exists(FILE) and not(__name__=='__main__' and sys.argv[1:2]==['data']) else None
if D:
    TR={k:Line(v) for k,v in D['track'].items()}
    ZO={}                                                                               # tracks that run into each other lie at slightly different heights, else they flicker
    for k in sorted(TR,key=lambda k:-TR[k].L):
        used={ZO[j] for j in ZO if (j in CHUO)==(k in CHUO) and TR[j].g.distance(TR[k].g)<2*HW}; ZO[k]=next(i for i in range(20) if i not in used)
    def band(a,b,m=300): return shapely.Polygon([X*a-Y*m,X*b-Y*m,X*b+Y*m,X*a+Y*m])
    def platform(ref):
        """rows left edge, right edge every 2 m along the platform"""
        a,b=(TR[k] for k in PLAT[ref]); g=shapely.Polygon(D['plat'][ref]).buffer(0); u=[c@X for c in np.array(D['plat'][ref])]; R=[]; ax=a if a.L>b.L else b
        for s in np.arange(0,ax.L,2.):
            p,q=ax.at(np.array([s,s]),np.array([-40.,40.])); h=shapely.LineString([p,q]).intersection(g)
            if h.is_empty or h.length<1: continue
            c=shapely.get_coordinates(h); v=c@Y; R.append((c[v.argmin()],c[v.argmax()]))
        R=np.array(R)
        for j,(l,sg) in enumerate(((a,1),(b,-1))):                                          # edges at the right distance from the tracks where a track is near
            d=np.array([l.g.distance(shapely.Point(p)) for p in R[:,j]]); pr=l.g.project(shapely.points(R[:,j])); want=l.at(pr,np.full(len(pr),sg*EDGE)); w=np.clip((5.-d)/2.,0,1)*((pr>.5)&(pr<l.L-.5)); w=gf(w,2)[:,None]; R[:,j]=R[:,j]*(1-w)+want*w
        for i in range(2): R[:,i]=np.stack([gf(R[:,i,j],2,mode='nearest') for j in(0,1)],-1)
        return Line(R[:,0]),Line(R[:,1]),Line(R.mean(1))
    PL={k:platform(k) for k in D['plat']}
    def pp(k): a,b,_=PL[k]; return shapely.Polygon(np.vstack([a.P,b.P[::-1]])).buffer(0)
    def tidy(g,w): g=g.buffer(w,join_style='mitre').buffer(-w,join_style='mitre').simplify(.15); return shapely.unary_union([shapely.Polygon(p.exterior) for p in getattr(g,'geoms',[g]) if p.area>30])
    def tb(k,w): return TR[k].g.buffer(w,cap_style='square')
    HI=tidy(shapely.unary_union([tb(k,2.5) for k in TR if k in CHUO]+[pp('1;2')]),3).intersection(band(U0,U1))
    LOW=[k for k in TR if k not in CHUO]
    def east():
        import tokyo; return shapely.unary_union([shapely.Polygon(tokyo.outline(d,d[1],d[2],0.)).buffer(0) for d in tokyo.DECK])
    EAST=east(); HOUSE=[]
    _raw=tidy(shapely.unary_union([tb(k,2.7) for k in TR]+[pp(k) for k in PL]+[HI]),9).intersection(band(U0,U1)); _gap=shapely.unary_union([_raw,EAST]).buffer(7,join_style='mitre').buffer(-7,join_style='mitre').difference(EAST).intersection(band(100,U1)); _raw=shapely.unary_union([_raw]+[g for g in getattr(_gap,'geoms',[_gap]) if g.geom_type=='Polygon' and g.distance(_raw)<.5 and g.intersection(_raw.buffer(14)).area>.95*g.area or g.intersects(_raw)]); _all=shapely.unary_union([_raw,EAST])
    for c in D['house']:                                                                 # houses beside the station; the old station halls themselves are replaced
        g=shapely.Polygon(c).buffer(0); f=g.intersection(_all).area/g.area
        if g.distance(_all)<4 and f<.35: HOUSE.append(g)
        elif f>=.35: print('  replaced by the station:',np.array(c).mean(0).round(),'area',round(g.area),round(f,2)) if os.environ.get('V') else 0
    KEEP=shapely.unary_union(HOUSE)
    DECK=shapely.make_valid(tidy(_raw.buffer(2.5,join_style='mitre'),0).difference(EAST.buffer(-.5)).difference(KEEP.difference(shapely.unary_union([tb(k,2.0) for k in TR]))).intersection(band(U0,U1)))
    DECK=shapely.unary_union([p for p in getattr(DECK,'geoms',[DECK]) if p.geom_type=='Polygon' and p.area>15])
def approach(w,e,f0=-440.,f1=-150.):
    """Tohoku tracks north of the station: our deck and `w` metres more in the west (then the real JR tracks follow), `e` in the east"""
    import tokyo; d=tokyo.DECK[0]; f=np.arange(f0,f1+.1,5.); return shapely.Polygon(np.vstack([tokyo.pts(f,d[3](f)-w),tokyo.pts(f,d[4](f)+e)[::-1]])).buffer(0)
def cutouts(room,air=2.):
    """(cut in the photogrammetry, area without trees and houses of the simulator) as lists of lon/lat polygons. The cut stays `air` metres away from every house that remains, else its wall is pulled down"""
    al=shapely.unary_union([DECK.buffer(room),EAST.buffer(room),approach(2.5,4.4),approach(3.,4.4,-152.,-7.)]).buffer(3).buffer(-3); cut=al.difference(KEEP.buffer(air)); wide=al.buffer(1.2); R=[[],[]]
    for j,g in enumerate((cut,wide)):
        for a in np.arange(-790,700,90.):                                                  # the Tohoku tracks reach to -710
            h=g.intersection(band(a-.3,a+90.3,500))
            for p in getattr(h,'geoms',[h]):
                if p.geom_type!='Polygon' or p.area<4: continue
                p=p.buffer(-.4).buffer(.4) if j==0 else p
                for q in getattr(p,'geoms',[p]):
                    if q.geom_type=='Polygon' and q.area>4:
                        assert not len(q.interiors) or max(shapely.Polygon(i).area for i in q.interiors)<400; R[j].append(geo(np.array(q.simplify(.2).exterior.coords)[:-1]))
    return R
BAND=np.linspace(U0,U1,13)
def chunks(): return [(f'TKD_Tokyo_J{i:02d}',a,b) for i,(a,b) in enumerate(zip(BAND[:-1],BAND[1:]))]
def centre(a,b): h=DECK.intersection(band(a,b)); v=np.array(h.bounds); return X*(a+b)/2+Y*(shapely.get_coordinates(h.centroid)[0]@Y)
def placements():
    R=[]
    for n,a,b in chunks(): g=geo(centre(a,b)); R.append((n,float(g[0]),float(g[1]),ZT,float(np.degrees(np.arctan2(X[0],X[1]))%360)))
    return R
def fill(m,at,poly,z,tile,C,ex,ey,cell,up=1):
    """flat polygon in cells of the size `cell`, each with the whole tile; C, ex, ey: frame of the model"""
    if poly.is_empty: return
    T=shapely.affinity.affine_transform if hasattr(shapely,'affinity') else __import__('shapely.affinity',fromlist=['x']).affine_transform
    g=T(poly,[ex[0],ex[1],ey[0],ey[1],-C@ex,-C@ey]); x0,y0,x1,y1=g.bounds; cx,cy=cell; I=np.arange(np.floor(x0/cx),np.ceil(x1/cx)); J=np.arange(np.floor(y0/cy),np.ceil(y1/cy)); gi,gj=[q.ravel() for q in np.meshgrid(I,J)]
    B=shapely.box(gi*cx,gj*cy,gi*cx+cx,gj*cy+cy); shapely.prepare(g); k=shapely.intersects(g,B); full=shapely.contains(g,B)
    for i,j,b,f in zip(gi[k],gj[k],B[k],full[k]):
        parts=[b] if f else [q for q in getattr(shapely.intersection(g,b),'geoms',[shapely.intersection(g,b)]) if q.geom_type=='Polygon' and q.area>1e-3]
        for q in parts:
            if f: P=np.array([(i*cx,j*cy),(i*cx+cx,j*cy),(i*cx+cx,j*cy+cy),(i*cx,j*cy+cy)]); t=[[0,1,2],[0,2,3]]
            else: tr=np.array([shapely.get_coordinates(y)[:3] for y in shapely.constrained_delaunay_triangles(q).geoms]); P=tr.reshape(-1,2); P,inv=np.unique(P.round(4),axis=0,return_inverse=True); t=np.asarray(inv).reshape(-1,3)
            a,c=P[:,0]/cx-i,P[:,1]/cy-j; a=np.abs(a-(i%2)); c=np.abs(c-(j%2)); m.add(np.c_[P,np.full(len(P),z)],np.tile([0,0,float(up)],(len(P),1)),[at.tile_uv(tile,x,y) for x,y in zip(a,c)],t)      # mirrored from cell to cell: no seams
def rings(g): return [np.array(r.coords) for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' for r in [p.exterior,*p.interiors]]
def build(n,a,b,lv,im):
    m=im.M(); rib=im.rib; at=im.at; C=centre(a,b); e0,e1=a-(.02 if a>U0 else 0),b+(.02 if b<U1 else 0); bd=band(e0,e1)
    def L(P,z): P=np.asarray(P)-C; return np.c_[P@X,P@Y,np.broadcast_to(np.asarray(z,float),len(P))]
    def dn(w): return np.array([w@X,w@Y,0.])
    ST={3:6.25,2:6.25,1:12.5,0:25.}[lv]; cell={3:(8.,4.),2:(8.,4.),1:(16.,8.),0:(48.,24.)}[lv]
    def ss(l,st=ST,lo=None,hi=None):
        s0,s1=l.part(e0,e1); s0=max(s0,lo) if lo is not None else s0; s1=min(s1,hi) if hi is not None else s1
        return np.linspace(s0,s1,max(1,int(round((s1-s0)/st)))+1) if s1-s0>.8 else None
    dk=DECK.intersection(bd); hi=HI.intersection(bd); solid=shapely.box(-400,-400,400,205); fill(m,at,dk,-.27,'ballast',C,X,Y,cell)
    def walls(g,z0,z1,tile,vr=(0,1),keep=lambda p:True,inset=0.,z2=None):
        for r in rings(g):
            sg=1 if shapely.LinearRing(r).is_ccw else -1; k=0
            for p,q in zip(r[:-1],r[1:]):
                d=q-p; l=np.hypot(*d)
                if l<.02: continue
                c=(p+q)/2; cu=c@X
                if min(abs(cu-e0),abs(cu-e1))<.06 and abs(d@X)<.05 and not(abs(cu-U0)<.1 or abs(cu-U1)<.1): continue      # seam to the next piece
                if not keep(c): continue
                o=np.array([d[1],-d[0]])/l*sg; f=np.linspace(0,1,max(1,int(round(l/(12.5 if lv>=2 else 40))))+1)[:,None]; W=p+d*f
                rib(m,L(W,z0),L(W,z1),tile,dn(o),vr)
                if z2: rib(m,L(W-o*.22,z0),L(W-o*.22,z2),tile,dn(-o),vr); rib(m,L(W,z0),L(W-o*.22,z0),'conc',(0,0,1),(0,.05))
    free=lambda c:EAST.distance(shapely.Point(c))>.3; side=lambda c:free(c) and U0+.3<c@X<U1-.3
    walls(dk,-.27,-7.,'conc',keep=free); walls(dk,-7.,-13.5,'conc',keep=free); walls(dk,.9,-.27,'wall',keep=side,z2=-.27)
    if not hi.is_empty:                                                                  # Chuo line: solid building beside the platforms, further north a viaduct on pillars
        t3=shapely.unary_union([tb(k,2.05) for k in LOW]); base=hi.intersection(solid).difference(t3); fill(m,at,hi,HIGH-.27,'ballast',C,X,Y,cell); fill(m,at,hi,HIGH-1.3,'conc',C,X,Y,cell,-1); walls(hi,HIGH-.27,HIGH-1.3,'wall',(.2,.8)); walls(base,HIGH-1.3,-.3,'facade'); walls(hi,HIGH+1.,HIGH-.27,'wall',keep=lambda c:U0+.3<c@X<U1-.3,z2=HIGH-.27)
        for k in('05bdd188','01d48ee6','fb4dd9fb','13ffde1b','cf6f41c5','ad1df98d'):
            l=TR[k]
            for s in np.arange(6.,l.L,12.5):
                p=l.at(s)
                if a<=p@X<b and p[1]>207: c=L(p[None],0)[0]; m.box((c[0]-.6,c[1]-.6,-.3),(c[0]+.6,c[1]+.6,HIGH-1.3),'conc',skip='+z-z')
    for k,l in TR.items():
        f=ss(l)
        if f is None: continue
        H=HIGH if k in CHUO else 0.; z=H-.20+ZO[k]*.014; rib(m,L(l.at(f,-HW),z),L(l.at(f,HW),z),'track',(0,0,1))
        if lv>=3:
            for r in(-.566,.566): zr=H+ZO[k]*.007; rib(m,L(l.at(f,r-.035),zr),L(l.at(f,r+.035),zr),'rail',(0,0,1)); rib(m,L(l.at(f,r-.035),zr),L(l.at(f,r-.035),z),'rail',dn(-Y)); rib(m,L(l.at(f,r+.035),zr),L(l.at(f,r+.035),z),'rail',dn(Y))
            for s in(1,-1): rib(m,L(l.at(f),H+5.02),L(l.at(f),H+5.05),'black',dn(Y*s))
    if lv>=2:                                                                              # masts outside the platforms
        P0=[(p[2].u[0]-6,p[2].u[-1]+6) for p in PL.values()]
        for u in np.arange(np.ceil(a/50)*50,b,50.):
            for g,H in((dk,0.),(hi,HIGH)):
                h=shapely.LineString([X*u-Y*300,X*u+Y*300]).intersection(g)
                for q in getattr(h,'geoms',[h]):
                    if q.is_empty or q.length<4: continue
                    if any(shapely.LineString(q).distance(pp(r))<5 for r in PL if (r=='1;2')==(H>0)): continue
                    v=np.sort(shapely.get_coordinates(q)@Y); v0,v1=v[0]+.5,v[-1]-.5; c0=L((X*u+Y*v0)[None],0)[0]; w=v1-v0; n=max(1,int(np.ceil(w/28)))
                    for i in range(n+1):
                        y=c0[1]+w*i/n
                        if 0<i<n: y=min((y+d for d in np.arange(-6,6.1,.5)),key=lambda y:(-min([3.]+[TR[k].g.distance(shapely.Point(X*u+Y*(v0+y-c0[1]))) for k in TR if (k in CHUO)==(H>0)]),abs(y-c0[1]-w*i/n)))
                        m.box((c0[0]-.15,y-.15,H-.3),(c0[0]+.15,y+.15,H+7.2),'metal',skip='-z')
                    m.box((c0[0]-.12,c0[1],H+6.7),(c0[0]+.12,c0[1]+w,H+7.05),'metal',skip='+y-y')
                    for k,l in TR.items():
                        if (k in CHUO)==(H>0) and l.u[0]<=u<=l.u[-1]: c=L(l.at(np.interp(u,l.u,l.s))[None],0)[0]; m.box((c[0]-.05,c[1]-.05,H+5.05),(c[0]+.05,c[1]+.05,H+6.7),'metal',skip='+z-z')
    for ref,(la,lb,mi) in PL.items():
        f=ss(mi)
        if f is None: continue
        H=HIGH if ref=='1;2' else 0.; q=f/mi.L; A=lambda q,d=0.:la.at(q*la.L,np.full(np.shape(q),d)); B=lambda q,d=0.:lb.at(q*lb.L,np.full(np.shape(q),-d)); wa,ea=A(q),B(q); p=H+PH; rib(m,L(wa,p),L(ea,p),'plat',(0,0,1)); rib(m,L(wa,p),L(wa,H-.27),'conc',dn(-Y),(0,.15)); rib(m,L(ea,p),L(ea,H-.27),'conc',dn(Y),(0,.15))
        tile='roof' if ref=='9;10' else 'roofe'; zr=H+5.0; he,hm=zr+.15,zr+.6; l,r=A(q,.1),B(q,.1); c=(l+r)/2
        rib(m,L(l,he),L(c,hm),tile,(0,0,1),(0,.5)); rib(m,L(c,hm),L(r,he),tile,(0,0,1),(.5,1)); rib(m,L(l,zr-.1),L(r,zr-.1),'soffit',(0,0,-1)); rib(m,L(l,he),L(l,zr-.1),'white',dn(-Y)); rib(m,L(r,he),L(r,zr-.1),'white',dn(Y))
        for end,sg in((0,-1),(1,1)):
            if not abs(f[0 if end==0 else -1]-end*mi.L)<.05: continue
            w,e=A(np.array([float(end)])),B(np.array([float(end)])); rib(m,np.vstack([L(w,p),L(e,p)]),np.vstack([L(w,H-.27),L(e,H-.27)]),'conc',(sg,0,0),(0,.15)); w,e=A(np.array([float(end)]),.1),B(np.array([float(end)]),.1); y=np.vstack([L(w,he),L((w+e)/2,hm),L(e,he)]); rib(m,y,y*[1,1,0]+[0,0,zr-.1],'white',(sg,0,0))
        if ref in('3;4','5;6'):                                                             # platform doors of the Yamanote and Keihin-Tohoku lines
            g=ss(mi,2.5 if lv>=2 else ST)/mi.L
            for E,o in((A,-1),(B,1)): i,j=E(g,.15),E(g,.33); rib(m,L(i,p+1.3),L(i,p),'gate',dn(Y*o)); rib(m,L(j,p+1.3),L(j,p),'gate',dn(-Y*o)); lv>=1 and rib(m,L(i,p+1.3),L(j,p+1.3),'white',(0,0,1))
        if lv<1: continue
        def obox(s,hx,hy,z0,z1,tl,top=None):
            c=L(mi.at(s)[None],0)[0]; t=L(mi.at(s+2)[None],0)[0]-L(mi.at(s-2)[None],0)[0]; t/=np.linalg.norm(t); n=np.array([-t[1],t[0],0]); Q=lambda i,j,z:c+t*hx*i+n*hy*j+[0,0,z]
            for s_ in(1,-1): m.quad([Q(-1,s_,z1),Q(1,s_,z1),Q(1,s_,z0),Q(-1,s_,z0)],tl,n*s_); m.quad([Q(s_,-1,z1),Q(s_,1,z1),Q(s_,1,z0),Q(s_,-1,z0)],tl,t*s_)
            if top: m.quad([Q(-1,-1,z1),Q(1,-1,z1),Q(1,1,z1),Q(-1,1,z1)],top,(0,0,1))
            return c,t,n
        ok=lambda s:e0<=mi.at(s)@X<e1
        for s in np.arange(6.,mi.L-2,12.5):
            if ok(s): obox(s,.18,.18,p,zr-.1,'white')
        for s in np.arange(18.,mi.L-14,50.):
            wd=np.hypot(*(A(np.array([s/mi.L]))-B(np.array([s/mi.L])))[0])
            if ok(s+3):
                c,t,n=obox(s+3,.05,min(1.8,wd/2-.6),p+2.35,p+3.25,'white')
                for sg in(1,-1):
                    hw=min(1.8,wd/2-.6); o=c+t*sg*.07; Q=np.array([o+n*sg*hw*j+[0,0,z] for j,z in((1,p+2.35),(-1,p+2.35),(-1,p+3.25),(1,p+3.25))]); nn=np.cross(Q[1]-Q[0],Q[3]-Q[0]); uv=((0,1),(1,1),(1,0),(0,0)) if nn@(t*sg)>0 else ((1,1),(0,1),(0,0),(1,0)); m.add(Q,[t*sg]*4,[at.tile_uv('signe',*y) for y in uv],[[0,1,2],[0,2,3]])
            if ok(s+15) and s+20<mi.L and wd>6: obox(s+15,4.,1.1,p,p+2.6,'kiosk'); obox(s+15,4.2,1.3,p+2.6,p+2.75,'white','white')
    return m
def models(im):
    for n,a,b in chunks(): im.export(n,lambda lv,n=n,a=a,b=b:build(n,a,b,lv,im),[80,30,10,.5])
if __name__=='__main__' and sys.argv[1]=='data': data(*sys.argv[2:5])
