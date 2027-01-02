"""Shared tools for stations that are made for their place (shinagawa_models.py, omiya_models.py): mesh, yards of tracks and platforms from map data, glTF output.
The textures of these stations share one tile layout, see shinagawa_tex.py."""
import re,json,numpy as np,shapely
import imodels as I
from shinagawa_tex import tile_uv
B=I.B
lin=lambda a,b,step:np.linspace(a,b,max(1,int(round((b-a)/step)))+1)
def bil(c,u,v): c=np.array(c,float); return (c[0]*(1-u)+c[1]*u)*(1-v)+(c[3]*(1-u)+c[2]*u)*v
class Mesh:
    """collects faces in plan coordinates (s, y, height) and turns them into metres around the origin of the part"""
    def __init__(o,plan,org,d): o.m=B.M(); o.W=plan.W; o.o=np.r_[o.W([org[0]],[org[1]])[0],org[2]]; o.d=d
    def t(o,p): p=np.asarray(p,float); return np.c_[o.W(p[:,0],p[:,1]),p[:,2]]-o.o
    def face(o,p,tile,out,uv=((0,0),(1,0),(1,1),(0,1)),tri=None):
        p=np.asarray(p,float); c=p.mean(0); w=o.t(np.vstack([p,c,c+np.asarray(out,float)*.5])); h=w[-1]-w[-2]; w=w[:-2]; n=np.cross(w[1]-w[0],w[2]-w[0])
        if np.linalg.norm(n)<1e-6: n=np.cross(w[2]-w[0],w[3]-w[0]) if len(w)>3 else h
        n=n/max(np.linalg.norm(n),1e-9); n=n if n@h>=0 else -n
        if n@h<1e-6: n=h/np.linalg.norm(h)
        o.m.add(w,[n]*len(w),[tile_uv(tile,*a) for a in uv],tri or [[0,k,k+1] for k in range(1,len(w)-1)])
    def strip(o,ss,y0,z0,y1,z1,tile,out,vr=(0,1),ur=(0,1)):
        """band along the line; y and z are constants or one value for every s; every section gets the whole tile"""
        a=[np.broadcast_to(np.asarray(v,float),(len(ss),)) for v in(y0,z0,y1,z1)]
        for k in range(len(ss)-1): o.face([(ss[k],a[0][k],a[1][k]),(ss[k+1],a[0][k+1],a[1][k+1]),(ss[k+1],a[2][k+1],a[3][k+1]),(ss[k],a[2][k],a[3][k])],tile,out,[(ur[0],vr[0]),(ur[1],vr[0]),(ur[1],vr[1]),(ur[0],vr[1])])
    def wall(o,a,b,z0,z1,tile,panel,out,vr=(0,1)):
        """upright wall from a to b (s, y), repeated about every panel metres"""
        a,b=np.asarray(a,float),np.asarray(b,float); n=max(1,int(round(np.hypot(*(b-a))/panel))); 
        for k in range(n): p,r=a+(b-a)*k/n,a+(b-a)*(k+1)/n; o.face([(*p,z1),(*r,z1),(*r,z0),(*p,z0)],tile,out,[(0,vr[0]),(1,vr[0]),(1,vr[1]),(0,vr[1])])
    def patch(o,c,tile,out,nu=1,nv=1):
        """four corners (s, y, z), nu x nv tiles"""
        c=np.asarray(c,float); f=lambda u,v:(c[0]*(1-u)+c[1]*u)*(1-v)+(c[3]*(1-u)+c[2]*u)*v
        for i in range(nu):
            for j in range(nv): o.face([f(i/nu,j/nv),f((i+1)/nu,j/nv),f((i+1)/nu,(j+1)/nv),f(i/nu,(j+1)/nv)],tile,out)
    def box(o,s0,s1,y0,y1,z0,z1,tile,skip='-z',top=None):
        c=[(s0,y0),(s1,y0),(s1,y1),(s0,y1)]
        for (a,b),w,k in(((c[0],c[1]),(0,-1,0),'-y'),((c[3],c[2]),(0,1,0),'+y'),((c[0],c[3]),(-1,0,0),'-s'),((c[1],c[2]),(1,0,0),'+s')):
            if k not in skip: o.wall(a,b,z0,z1,tile,1e9,w)
        if '+z' not in skip: o.patch([(*p,z1) for p in c],top or tile,(0,0,1))
        if '-z' not in skip: o.patch([(*p,z0) for p in c],top or tile,(0,0,-1))
    def prism(o,c,z0,z1,tile,panel,roof=None,rn=(1,1),bottom=None,vr=(0,1),skip=()):
        """building on four corners"""
        g=np.mean(c,0)
        for k in range(4):
            if k in skip: continue
            a,b=np.array(c[k],float),np.array(c[(k+1)%4],float); w=np.array([-(b-a)[1],(b-a)[0]]); w=w if w@((a+b)/2-g)>0 else -w; o.wall(a,b,z0,z1,tile,panel,(*w/np.linalg.norm(w),0),vr)
        if roof: o.patch([(*p,z1) for p in c],roof,(0,0,1),*rn)
        if bottom: o.patch([(*p,z0) for p in c],bottom,(0,0,-1),*(rn if o.d>1 else (1,1)))
def levels(T):
    """tracks that touch get different heights, a few millimetres apart, so that points do not flicker"""
    b=[a.buffer(1.6) for a in T]; c=[]
    for i in range(len(T)): u={c[j] for j in range(i) if b[i].intersects(b[j])}; c.append(next(k for k in range(99) if k not in u))
    return c
class Yard:
    """tracks (lines in plan coordinates) and platforms (reference, polygon) of one level. yr: range of y that is searched, limit(s): platforms end there on the left, gap: from the middle of a track to the edge of a platform, cover: areas where another building is the roof of the platforms"""
    def __init__(y,tracks,platforms,yr=(-240,20),limit=None,cover=(),roof='roofw',gap=1.55,snap=0.):
        y.T,y.C,y.yr,y.limit,y.cover,y.roof,y.gap,y.snap=tracks,levels(tracks),yr,limit,list(cover),roof,gap,snap; y.P=[(r,g,y.edges(g)) for r,g in platforms]; y.solid=[g.buffer(-1.) for _,g in platforms]; y.bed=None
    def cross(y,s):
        r=[]
        for a in y.T:
            i=a.intersection(shapely.LineString([(s,y.yr[0]),(s,y.yr[1])])); r+=[p.y for p in getattr(i,'geoms',[i]) if p.geom_type=='Point']
        return sorted(r)
    def edges(y,g,step=12.5):
        """platform as a band: s, left and right edge, kept clear of the tracks beside it"""
        a,_,b,_=g.bounds; ss=lin(a+.3,b-.3,step); o=[]
        for s in ss:
            i=g.intersection(shapely.LineString([(s,y.yr[0]),(s,y.yr[1])])); 
            if i.is_empty: continue
            lo,hi=i.bounds[1],i.bounds[3]; m=(lo+hi)/2; t=y.cross(s); up=[v for v in t if v>m]; dn=[v for v in t if v<m]
            if up: hi=up[0]-y.gap if up[0]-y.gap-hi<y.snap else hi                       # snap: a gap to the track up to this much too wide is closed
            if dn: lo=dn[-1]+y.gap if lo-dn[-1]-y.gap<y.snap else lo
            if y.limit: hi=min(hi,y.limit(s))
            if hi-lo>.8: o.append((s,lo,hi))
        return np.array(o)
    def on_platform(y,s,v): return any(g.contains(shapely.Point(s,v)) for g in y.solid)
    def lay(y,region):
        """area of the ballast: around all tracks and platforms, small gaps closed"""
        G=lambda g:getattr(g,'geoms',[g]); b=shapely.union_all([a.buffer(2.5) for a in y.T]+[g.buffer(.3) for _,g,_ in y.P]).buffer(5).buffer(-5).intersection(region); b=shapely.union_all([g for g in G(b) if g.area>60]); y.bed=shapely.union_all([shapely.Polygon(g.exterior) for g in G(b)])
    def ribbon(y,o,s0,s1,z,rail=True,h=lambda s:0*np.asarray(s,float)):
        step=(50,25,6.25,6.25)[o.d]
        for a,k in zip(y.T,y.C):
            g=a.intersection(shapely.box(s0,y.yr[0],s1,y.yr[1]))
            for g in getattr(g,'geoms',[g]):
                if g.geom_type!='LineString' or g.length<1: continue
                n=max(1,int(round(g.length/step))); u=np.linspace(0,1,n+1); p=np.array([g.interpolate(x,normalized=True).coords[0] for x in u]); t=np.gradient(p,axis=0) if n>1 else np.repeat(p[1:]-p[:1],2,0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; zz=z+h(p[:,0]); w=1.525
                pt=lambda q,dz:np.c_[p+l*q,zz+dz]; A,E=pt(w,-.18+.012*k),pt(-w,-.18+.012*k)
                for i in range(n): o.face([A[i],A[i+1],E[i+1],E[i]],'track',(0,0,1))
                if o.d>=3 and rail:
                    n2=max(1,int(round(g.length/12.5))); I2=np.linspace(0,n,n2+1).round().astype(int)
                    for q in(.534,-.534):
                        H0,H1,G0,G1=pt(q+.033,0),pt(q-.033,0),pt(q+.033,-.17),pt(q-.033,-.17)
                        for i,j in zip(I2[:-1],I2[1:]): sg=np.r_[l[i],0]; o.face([H0[i],H0[j],H1[j],H1[i]],'rail',(0,0,1)); o.face([H0[i],H0[j],G0[j],G0[i]],'rail',sg); o.face([H1[i],H1[j],G1[j],G1[i]],'rail',-sg)
                if o.d>=3:
                    I2=np.linspace(0,n,max(1,int(round(g.length/25)))+1).round().astype(int); V=pt(0,5.1),pt(0,5.13)
                    for i,j in zip(I2[:-1],I2[1:]):
                        for sg in(1,-1): o.face([V[0][i],V[0][j],V[1][j],V[1][i]],'black',np.r_[l[i]*sg,0])
    def field(y,o,s0,s1,z,gnd,y0,y1):
        """ballast between and beside the tracks, as an area with an edge down into the ground"""
        z=z-.22; g0=(50,25,12.5,12.5)[o.d]; ns=max(1,int(round((s1-s0)/g0))); ss=np.linspace(s0,s1,ns+1)
        for a,b in zip(ss[:-1],ss[1:]):
            for v0 in np.arange(y0,y1,g0):
                r=y.bed.intersection(shapely.box(a,v0,b,v0+g0))
                for r in getattr(r,'geoms',[r]):
                    if r.geom_type!='Polygon' or r.area<.05: continue
                    for t in shapely.constrained_delaunay_triangles(r).geoms: q=np.array(t.exterior.coords)[:3]; o.face(np.c_[q,np.full(3,z)],'ballast',(0,0,1),[((u-a)/(b-a),(v-v0)/g0) for u,v in q])
        E=y.bed.simplify(.15)
        for g in getattr(E,'geoms',[E]):
            q=np.array(shapely.geometry.polygon.orient(g).exterior.coords)
            for a,b in zip(q[:-1],q[1:]):
                m=(a+b)/2
                if s0<=m[0]<s1 and np.hypot(*(b-a))>.2: o.wall(a,b,gnd-1.5,z,'ballast',25,((b-a)[1],-(b-a)[0],0))
    def gantries(y,o,places,z,gnd,end):
        """overhead line portals across the open yard; end(s): last mast on the left"""
        for s in places:
            v=y.cross(s); gaps=[(a+b)/2 for a,b in zip(v[:-1],v[1:]) if b-a>5.4]; col=[v[0]-3]; e=min(v[-1]+2.6,end(s))
            for g in gaps+[e]:
                if g==e or min([x for x in gaps+[e] if x>g],default=e)-col[-1]>42: col.append(g)
            for g in col: o.box(s-.2,s+.2,g-.2,g+.2,gnd,z+8,'metal',skip='+z-z')
            o.box(s-.25,s+.25,col[0],col[-1],z+7.2,z+7.8,'metal',skip='-y+y')
    def platforms(y,o,s0,s1,z,ph,h=lambda s:0*np.asarray(s,float)):
        for r,g,e in y.P:
            if len(e)<2: continue
            full=e; e=e[(e[:,0]>=s0-13)&(e[:,0]<=s1+13)]; f=lambda s:(np.interp(s,full[:,0],full[:,1]),np.interp(s,full[:,0],full[:,2])); a,b=max(s0,full[0,0]),min(s1,full[-1,0])
            if b-a<2: continue
            ss=lin(a,b,12.5 if o.d>=2 else 25 if o.d==1 else 50); y0,y1=f(ss); zz=z+ph+h(ss); w=np.minimum(2.,(y1-y0)*.45); u=(0,0,1)
            if o.d>=1: o.strip(ss,y0,zz,y0+w,zz,'plat',u,(0,.25)); o.strip(ss,y0+w,zz,y1-w,zz,'plat',u,(.26,.74)); o.strip(ss,y1-w,zz,y1,zz,'plat',u,(.75,1))
            else: o.strip(ss,y0,zz,y1,zz,'plat',u)
            o.strip(ss,y0,zz,y0,zz-ph-.4,'conc',(0,-1,0),(0,.1)); o.strip(ss,y1,zz,y1,zz-ph-.4,'conc',(0,1,0),(0,.1))
            for s,q in((a,-1),(b,1)):
                if s in(full[0,0],full[-1,0]): i=0 if q<0 else -1; o.wall((s,y0[i]),(s,y1[i]),zz[i]-ph-.4,zz[i],'conc',8,(q,0,0),(0,.1))
            # roof, open above the last metres of the platform; under the halls their floor is the roof
            ca,cb=max(a,full[0,0]+9),min(b,full[-1,0]-12)
            if cb-ca<4: continue
            cs=lin(ca,cb,12.5 if o.d>=2 else 25); y0,y1=f(cs); ym=(y0+y1)/2; zt=z+ph+3.45+h(cs)
            for i in range(len(cs)-1):
                if y1[i]-y0[i]<2.2 or any(v.contains(shapely.Point((cs[i]+cs[i+1])/2,(ym[i]+ym[i+1])/2)) for v in y.cover): continue
                j=slice(i,i+2); S2=cs[j]; t=y.roof
                o.strip(S2,y0[j]-.1,zt[j]+.55,ym[j],zt[j]+.25,t,u,(0,.5)); o.strip(S2,ym[j],zt[j]+.25,y1[j]+.1,zt[j]+.55,t,u,(.5,1))
                if o.d>=1:
                    o.strip(S2,y0[j]-.1,zt[j]+.2,y1[j]+.1,zt[j]+.2,'soffit',(0,0,-1)); o.strip(S2,y0[j]-.1,zt[j]+.55,y0[j]-.1,zt[j]+.2,'white',(0,-1,0)); o.strip(S2,y1[j]+.1,zt[j]+.55,y1[j]+.1,zt[j]+.2,'white',(0,1,0))
                    wd=y1[i]-y0[i]
                    for yy in((ym[i],) if wd<11 else (y0[i]+wd*.28,y0[i]+wd*.72)): o.box(cs[i]+3,cs[i]+3.3,yy-.15,yy+.15,zt[i]-3.45,zt[i]+.2,'white',skip='+z-z')
                    if o.d>=2 and i%4==2 and wd>3.4:
                        for q in(1,-1): x=cs[i]+7+q*.05; w2=1.5; p=[(x,ym[i]-w2,zt[i]-.35),(x,ym[i]+w2,zt[i]-.35),(x,ym[i]+w2,zt[i]-.8),(x,ym[i]-w2,zt[i]-.8)]; o.face(p,'signs',(q,0,0),[(0,0),(1,0),(1,1),(0,1)] if q>0 else [(1,0),(0,0),(0,1),(1,1)])
                        if wd>5: o.box(cs[i]+8.5,cs[i]+11.5,ym[i]-.9,ym[i]+.9,zt[i]-3.45,zt[i]-1.2,'blue')
    def columns(y,o,c,z0,z1,step=11.):
        if o.d<1: return
        g=shapely.Polygon(c); a,b,e,f=g.bounds
        for s in np.arange(a+3,e,step):
            for v in np.arange(b+1.5,f,2.2):
                if g.contains(shapely.Point(s,v)) and y.on_platform(s,v) and not y.on_platform(s,v-2.2): o.box(s-.35,s+.35,v+.65,v+1.35,z0,z1,'white',skip='+z-z')
def write(path,name,mesh,far,atlas,dark):
    """glTF with the texture set ATLAS_*; models whose name matches dark get no light texture"""
    B.gltf(path,name,mesh,far); g=json.load(open(path+'.gltf')); lit=not far and not re.search(dark,name); m=g['materials'][0]
    for i in g['images']: i['uri']=i['uri'].replace('N700S_',atlas+'_')
    m['name']=m['name'].replace('N700S_Body',atlas)+('' if lit or far else '_Dark'); m['emissiveFactor']=[400,400,400] if lit else [0,0,0]; lit or m.pop('emissiveTexture',None); g['asset']['generator']='N700S line builder'; json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
W0=I.write
def daylight(path):
    """the lamps lie inside a building: they burn by day too, so without the day and night switch"""
    g=json.load(open(path+'.gltf')); e='ASOBO_material_day_night_switch'; m=g['materials'][0]; x=m.get('extensions',{})
    if e in x: x.pop(e); g['extensionsUsed'].remove(e); m['name']+='_Day'
    if not x: m.pop('extensions',None)
    json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
def lights(path,pos,intensity,cone=150,col=(1.,.96,.9)):
    """street lights of the simulator inside a model, shining down; they burn at night only. pos: metres around the origin of the model, axes as in Mesh.t"""
    import asobo as A
    g=json.load(open(path+'.gltf')); n=path.replace('\\','/').split('/')[-1]; A.add_lights(g,[A.light(f'{n}_Light_{k}',(p[1],p[2],p[0]),(0,-1,0),list(col),intensity,cone) for k,p in enumerate(pos)]); json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
def always(path,name,mesh,far): W0(path,name,mesh,far); daylight(path)
