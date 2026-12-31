"""Models of Shinagawa station with four LODs.   usage: shinagawa_models.py OUT   (positions and plan coordinates: shinagawa.py, textures: shinagawa_tex.py)"""
import sys,os,re,json,types,numpy as np,shapely
import imodels as I, iatlas, shinagawa as S, shinagawa_tex as X
from shapely.ops import linemerge
B=I.B; OUT=sys.argv[1]; Z,GND,JR=S.Z,S.GND,S.JR; PH=1.10                                # platforms of the conventional lines are 1.10 m high
D=json.load(open(S.HERE+'/data/shinagawa.json',encoding='utf-8'))
class Mesh:
    """collects faces in plan coordinates (s, y, height) and turns them into metres around the origin of the part"""
    def __init__(o,org,d): o.m=B.M(); o.o=np.r_[S.W([org[0]],[org[1]])[0],org[2]]; o.d=d
    def t(o,p): p=np.asarray(p,float); return np.c_[S.W(p[:,0],p[:,1]),p[:,2]]-o.o
    def face(o,p,tile,out,uv=((0,0),(1,0),(1,1),(0,1)),tri=None):
        p=np.asarray(p,float); c=p.mean(0); w=o.t(np.vstack([p,c,c+np.asarray(out,float)*.5])); h=w[-1]-w[-2]; w=w[:-2]; n=np.cross(w[1]-w[0],w[2]-w[0])
        if np.linalg.norm(n)<1e-6: n=np.cross(w[2]-w[0],w[3]-w[0]) if len(w)>3 else h
        n=n/max(np.linalg.norm(n),1e-9); n=n if n@h>=0 else -n
        if n@h<1e-6: n=h/np.linalg.norm(h)
        o.m.add(w,[n]*len(w),[X.tile_uv(tile,*a) for a in uv],tri or [[0,k,k+1] for k in range(1,len(w)-1)])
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
lin=lambda a,b,step:np.linspace(a,b,max(1,int(round((b-a)/step)))+1)
J=lambda *p:[(6700+.28*a,(45-.28*b)*.9934) for a,b in p]                                 # positions read from the aerial picture that was laid along the line, .28 m per pixel
# ---------------------------------------------------------------- plan of the conventional lines
def plan(g): return S.P(S.G2T(np.array(g)))
FIELD=shapely.Polygon([(6692,-13),(6692,-155),(6800,-167),(6930,-167),(7000,-148),(7100,-125),(7200,-90.5),(7290,-58),(7290,-8.2),(7090,-7.4),(7068,-9.4),(7055,-11.2)])
def lines(k,reg):
    g=linemerge([shapely.LineString(plan(a)) for a in D[k] if len(a)>1]).intersection(reg); g=[a for a in getattr(g,'geoms',[g]) if a.geom_type=='LineString' and a.length>4]; return [a.simplify(.04) for a in g]
KK=shapely.Polygon([(6762,-222),(6762,-189),(6850,-187),(6905,-166),(6990,-150),(7110,-150),(7238,-120),(7238,-160),(7100,-200),(6900,-195)])
JRT,KKT=lines('jr',FIELD),lines('keikyu',KK)
def levels(T):
    """tracks that touch get different heights, a few millimetres apart, so that points do not flicker"""
    b=[a.buffer(1.6) for a in T]; c=[]
    for i in range(len(T)): u={c[j] for j in range(i) if b[i].intersects(b[j])}; c.append(next(k for k in range(99) if k not in u))
    return c
JRC,KKC=levels(JRT),levels(KKT)
PF=[]
for x in D['platforms']:
    g=shapely.Polygon(plan(x['p'])).buffer(0); s=g.centroid.x
    if not 6700<s<7250: continue
    kk=g.centroid.y<-145 and x['ref'] in('1','2;3'); PF.append((x['ref'],kk,g))
near=lambda s,T,y:min([abs(p.y-y) for a in T for p in getattr(a.intersection(shapely.LineString([(s,-240),(s,20)])),'geoms',[a.intersection(shapely.LineString([(s,-240),(s,20)]))]) if p.geom_type=='Point'] or [99])
def cross(T,s):
    r=[]
    for a in T:
        i=a.intersection(shapely.LineString([(s,-240),(s,20)])); r+=[p.y for p in getattr(i,'geoms',[i]) if p.geom_type=='Point']
    return sorted(r)
def edges(g,T,step=12.5):
    """platform as a band: s, left and right edge, kept clear of the tracks beside it"""
    a,_,b,_=g.bounds; ss=lin(a+.3,b-.3,step); o=[]
    for s in ss:
        i=g.intersection(shapely.LineString([(s,-240),(s,20)])); 
        if i.is_empty: continue
        lo,hi=i.bounds[1],i.bounds[3]; m=(lo+hi)/2; t=cross(T,s); up=[y for y in t if y>m]; dn=[y for y in t if y<m]
        if up: hi=min(hi,up[0]-1.55)
        if dn: lo=max(lo,dn[-1]+1.55)
        hi=min(hi,-10.6 if s<7055 else -8.)
        if hi-lo>.8: o.append((s,lo,hi))
    return np.array(o)
PE=[(r,k,g,edges(g,KKT if k else JRT)) for r,k,g in PF]
SOLID=[g.buffer(-1.) for _,k,g in PF if not k]
def on_platform(s,y): return any(g.contains(shapely.Point(s,y)) for g in SOLID)
# ---------------------------------------------------------------- pieces of the Shinkansen part, x along the line, repeated or bent, painted with the atlas of the line
c=S.SEC; WT=7.15                                                                        # ceiling above the rails
def station(d):
    m=I.M(); a,b=-12.53,12.53; x1=np.array([a,b]); xs=np.linspace(a,b,(4 if d>=2 else 1)+1); u=(0,0,1)
    for y in(I.HALF,-I.HALF,c['t22'],c['t23'],c['t24']): I.track(m,a,b,y,d)
    for y0,y1 in((4.25,8.7),(12.9,13.0),(17.2,21.6),(-9.2,-4.25),(25.8,26.05)): I.strip(m,x1,y0,-.21,y1,-.21,'conc',u,(0,.2))
    P=[(-c['wedge'],-c['west'][0]),(c['a'][0],c['a'][1]),c['b']]
    for k,(y0,y1) in enumerate(P):
        I.strip(m,xs,y0,I.PH,y1,I.PH,'plat',u,(.16,1) if k==0 else (0,1))
        for y,o in((y0,-1),(y1,1)): I.strip(m,x1,y,I.PH,y,-.2,'conc',(0,o,0),(0,.15))
        yc=(y0+y1)/2
        if d>=1:
            for x in(-6.25,6.25): m.box((x-.3,yc-.3,I.PH),(x+.3,yc+.3,WT),'white',skip='+z-z')
            for x,e in((a,-1),(b,1)): I.rib(m,[(x,y0,I.PH),(x,y1,I.PH)],[(x,y0,-.2),(x,y1,-.2)],'conc',(e,0,0),ur=(0,.5))
        if d>=2:                                                                      # light band over the platform
            m.box((a,yc-.5,5.45),(b,yc+.5,5.6),'metal',skip='-z+x-x'); I.strip(m,xs,yc-.5,5.45,yc+.5,5.45,'soffit',(0,0,-1),(.14,.3))
    I.closed(m,a,b,c['a'][1],-1,d); I.closed(m,a,b,c['b'][0],1,d); I.closed(m,a,b,c['b'][1],-1,d)
    I.strip(m,xs,-c['wedge']-.1,WT,8.4,WT,'soffit',(0,0,-1)); I.strip(m,xs,8.4,WT,c['edge']+.1,WT,'soffit',(0,0,-1))
    for y,s in((-c['wedge'],1),(c['edge'],-1)): I.strip(m,xs,y,WT,y,I.PH if s>0 else -.2,'wall',(0,s,0)); I.strip(m,x1,y-s*.25,-.2,y-s*.25,-12,'conc',(0,-s,0))
    if d>=1:
        for x,e in((a,-1),(b,1)): I.rib(m,[(x,-c['wedge'],-.22),(x,c['edge'],-.22)],[(x,-c['wedge'],-12),(x,c['edge'],-12)],'conc',(e,0,0))
    I.wires(m,a,b,(I.HALF,-I.HALF,c['t22'],c['t23'],c['t24']),d); return m
def sign(d):
    m=I.M(); z=3.55
    for yc,w in((-6.6,1.5),(6.47,1.8),(19.4,1.8)):
        for g in((1,-1) if d>=1 else ()): x=g*.06; p=np.array([(x,yc-g*w,z),(x,yc+g*w,z),(x,yc+g*w,z+.85),(x,yc-g*w,z+.85)]); m.add(p,[(g,0,0)]*4,[I.at.tile_uv('sign1',*q) for q in((0,1),(1,1),(1,0),(0,0))],[[0,1,2],[0,2,3]])
        for g in((1.2,-1.2) if d>=2 else ()): m.box((-.04,yc+g-.04,z+.85),(.04,yc+g+.04,5.45),'metal',skip='+z-z')
        if yc>0: m.box((3.4,yc-1.1,I.PH),(11.4,yc+1.1,I.PH+2.6),'kiosk',skip='-z+z'); m.box((3.2,yc-1.25,I.PH+2.6),(11.6,yc+1.25,I.PH+2.75),'white',skip='-z' if d<2 else '')
    return m
def throat(sg,k,d):
    """50 m pieces beyond the platforms, local x always along the line; the side tracks swing in, 200 m long"""
    m=I.M(); a,b=-25.06,25.06; xs=np.linspace(a,b,(8 if d>=2 else 4 if d==1 else 2)+1); u=(0,0,1); sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1)); r=lambda x:sg*x+25+50*k; HF=I.HALF
    f24=lambda x:HF+(c['t24']-HF)*(1-sm(r(x)/195)); f22=lambda x:HF+(c['t22']-HF)*(1-sm(r(x)/110)); f23=lambda x:f22(x)+(c['t23']-c['t22'])*(1-sm(r(x)/80)); e1=lambda x:np.maximum(f24(x)+2.55,5.72); e0=lambda x:5.72+(c['wedge']+.05-5.72)*(1-sm(r(x)/40))
    for y in(HF,-HF): I.track(m,a,b,y,d)
    for j,(f,end) in enumerate(((f24,200),(f22,110),(f23,80))):
        lo,hi=sorted((sg*(-25),sg*(min(50,end-50*k)-25))); 
        if hi>lo+1: I.track(m,lo-.06,hi+.06,f,d,z=-.155-.015*j)
    I.strip(m,xs,-e0(xs)+.2,-.25,e1(xs)-.2,-.25,'conc',u)
    for s,e in((1,e1(xs)),(-1,e0(xs))): I.strip(m,xs,s*(e-.2),1.,s*(e-.2),-.25,'wall',(0,-s,0),(0,.6)); I.strip(m,xs,s*(e-.2),1.,s*e,1.,'conc',u,(0,.05)); I.strip(m,xs,s*e,1.,s*e,-2.,'wall',(0,s,0)); I.strip(m,xs,s*e,-2,s*e,-14,'conc',(0,s,0))
    if d>=1:
        for x,q in((a,-1),(b,1)): I.rib(m,[(x,-e0(x),-.25),(x,e1(x),-.25)],[(x,-e0(x),-14),(x,e1(x),-14)],'conc',(q,0,0))
    I.wires(m,a,b,(HF,-HF),d)
    if d>=2:
        for y in(-float(e0(0.))+.5,float(e1(0.))-.5): m.box((-.14,y-.14,-.3),(.14,y+.14,7.3),'metal',skip='-z')
        m.box((-.12,-float(e0(0.))+.5,6.75),(.12,float(e1(0.))-.5,7.05),'metal',skip='+y-y')
    return m
# ---------------------------------------------------------------- building over the Shinkansen tracks
TOP=19.; BW,BE=S.BW,S.BE; UW,UE=-5.5,22.5                                                 # roof of the base; walls of the upper storeys
def base(o,s0,s1):
    ss=lin(s0,s1,25); 
    for y,w in((BW,-1),(BE,1)):
        o.strip(ss,y,TOP,y,5.,'podium',(0,w,0)); o.strip(ss,y,5.,y,GND-2,'conc',(0,w,0),(0,.3)); i=y-w*.35
        if o.d>=1: o.strip(ss,y,TOP+1,y,TOP,'white',(0,w,0)); o.strip(ss,i,TOP+1,i,TOP,'white',(0,-w,0)); o.strip(ss,y,TOP+1,i,TOP+1,'white',(0,0,1))
    o.strip(ss,BW,TOP,UW+.3,TOP,'roofw',(0,0,1),(0,.3)); o.strip(ss,UE-.3,TOP,BE,TOP,'roofw',(0,0,1),(0,.3))
def upper(o,s0,s1,h,tile,y0=UW,y1=UE,ends='',roof=((.1,.36,'hvac'),(.44,.78,'green'))):
    ss=lin(s0,s1,25); o.strip(ss,y0,h,y0,TOP,tile,(0,-1,0)); o.strip(ss,y1,h,y1,TOP,tile,(0,1,0)); w=y1-y0
    for k,e in(('n',s0),('s',s1)):
        if k in ends:
            w=-1 if k=='n' else 1; o.wall((e,y0),(e,y1),TOP,h,'louver',14,(w,0,0))
            if o.d>=1: o.wall((e+w*.12,(y0+y1)/2-5),(e+w*.12,(y0+y1)/2+5),TOP+1.2,h-1.2,'glass',10,(w,0,0))
    o.strip(ss,y0,h-.4,y1,h-.4,'grey',(0,0,1))
    if o.d>=1:
        for a,b in((y0-.5,y0+1.5),(y1-1.5,y1+.5)): o.strip(ss,a,h+.7,b,h+.7,'white',(0,0,1)); o.strip(ss,a,h+.7,a,h-.5,'white',(0,-1,0)); o.strip(ss,b,h+.7,b,h-.5,'white',(0,1,0))
        for a,b,t in roof: s2=lin(s0+2,s1-2,12.5 if t=='green' else 14); o.strip(s2,y0+w*a,h-.25,y0+w*b,h-.25,t,(0,0,1))
        if o.d>=2:
            for s in np.arange(s0+5,s1-6,7.): o.box(s,s+3.6,y0+w*.38,y0+w*.38+2.,h-.4,h+1.3,'white')
def portal(o,s,w):
    """end of the building: the trains run in below the front"""
    i=S.C-w*S.HALFLEN if 0 else S.C+w*S.HALFLEN; ss=sorted((s,i)); ce=Z+WT
    o.wall((s,BW),(s,BE),ce-.6,TOP+1,'louver',12,(w,0,0)); o.strip(ss,BW,ce,BE,ce,'soffit',(0,0,-1))
    for y,k in((BW+.4,1),(BE-.4,-1)): o.strip(ss,y,ce,y,GND-1,'conc',(0,k,0)); o.wall((s,min(y,y-k*.4)),(s,max(y,y-k*.4)),GND-1,ce,'white',9,(w,0,0))
    for y in(6.47,19.4): o.box(s-w*1.-.5,s-w*1.+.5,y-.5,y+.5,GND-1,ce,'white',skip='+z-z')
    e=s+w*.06; f=lambda y0,y1,z0,z1,t:o.face([(e,y0 if w<0 else y1,z1),(e,y1 if w<0 else y0,z1),(e,y1 if w<0 else y0,z0),(e,y0 if w<0 else y1,z0)],t,(w,0,0),[(1,0),(0,0),(0,1),(1,1)])
    f(BW,BE,ce-.6,ce+.1,'blue'); f(-3.,19.8,14.3,17.1,'plate')
def hall_n(o):
    base(o,S.S0,6705); portal(o,S.S0,-1); upper(o,6612,6660,30.5,'north',ends='n'); upper(o,6660,6712,31.5,'north',y0=UW+1,y1=UE-1,ends='ns')
    o.patch([(S.S0,UW,TOP),(6612.2,UW,TOP),(6612.2,UE,TOP),(S.S0,UE,TOP)],'roofw',(0,0,1),1,2)
def hall_m1(o):
    base(o,6705,6830); o.patch([(6711.8,UW,TOP),(6748.2,UW,TOP),(6748.2,UE,TOP),(6711.8,UE,TOP)],'terra',(0,0,1),3,2); upper(o,6748,6830,30,'ribbon',ends='n')
    n=(6,10,18,28)[o.d]; a=np.linspace(0,2*np.pi,n+1); R=[(6729+9.8*np.cos(x),8.5+9.8*np.sin(x)) for x in a]                                        # round terrace
    for p,r in zip(R[:-1],R[1:]): g=((p[0]+r[0])/2-6729,(p[1]+r[1])/2-8.5,0); o.wall(p,r,TOP,TOP+2.6,'louver',9,np.array(g)/np.hypot(*g[:2])); o.face([(*p,TOP+2.6),(*r,TOP+2.6),(6729,8.5,TOP+2.6)],'terra',(0,0,1),[(.5+.5*np.cos(0),.5),(.9,.8),(.5,.5)])
    o.box(6740,6748,2,14,TOP,25,'white')
    if o.d>=1: glazed(o,6783,6792)
def glazed(o,a,b):
    for y,w in((UW-.12,-1),(UE+.12,1)): o.wall((a,y),(b,y),TOP+.4,29.2,'glass',10,(0,w,0))
def hall_m2(o):
    base(o,6830,6902); upper(o,6830,6902,30,'ribbon')
    if o.d>=1: glazed(o,6846,6855)
def hall_c(o):
    """glass hall with the curved metal roof, where the passages from the west arrive"""
    s0,s1=6902.,6968.; y0,y1=-7.2,24.2; base(o,s0,s1); e=30.
    for y,w in((y0,-1),(y1,1)):
        for a,b,t,p in((s0,6914,'louver',12),(6914,6956,'glass',10.5),(6956,s1,'louver',12)): o.wall((a,y),(b,y),TOP,e,t,p,(0,w,0))
    ys=np.linspace(y0-1,y1+1,{3:15,2:9,1:6,0:4}[o.d]); zs=e+2.8*(1-((ys-8.5)/(16.7))**2); ss=lin(s0-.6,s1+.6,12.5 if o.d>=2 else 33)
    for a,b,za,zb in zip(ys[:-1],ys[1:],zs[:-1],zs[1:]): o.strip(ss,a,za,b,zb,'tube',(0,0,1),(.1,.9))
    for s,w in((s0,-1),(s1,1)):
        o.wall((s,y0),(s,y1),TOP,e,'louver',14,(w,0,0)); E=s+w*.6; p=[(E,y,z) for y,z in zip(ys,zs)]; o.face(p+[(E,ys[-1],e-.6),(E,ys[0],e-.6)],'white',(w,0,0),[(.5,.5)]*(len(p)+2),[[0,k,k+1] for k in range(1,len(p)+1)])
    for y,w in((y0-1,-1),(y1+1,1)): o.strip(ss,y,e,y,e-.6,'white',(0,w,0))
    if o.d>=1:                                                                        # two sunken courts with machines
        for s in(6905.5,6953.5): o.strip([s,s+11],3.6,e+2.95,13.4,e+2.95,'black',(0,0,1)); o.strip([s+1,s+10],4.6,e+3.0,12.4,e+3.0,'hvac',(0,0,1))
    for y,w in((y0-.1,-1),(y1+.1,1)): r=((6924,6946) if w<0 else (6946,6924)); o.face([(r[0],y,28.9),(r[1],y,28.9),(r[1],y,26.1),(r[0],y,26.1)],'sign',(0,w,0),[(0,0),(1,0),(1,1),(0,1)] if DIRW else [(1,0),(0,0),(0,1),(1,1)])
def hall_s(o):
    base(o,6968,S.S1); upper(o,6968,7044,29.6,'ribbon',ends='s'); portal(o,S.S1,1); o.patch([(7043.8,UW,TOP),(S.S1,UW,TOP),(S.S1,UE,TOP),(7043.8,UE,TOP)],'roofw',(0,0,1),1,2)
DIRW=True
# ---------------------------------------------------------------- tracks and platforms of the conventional lines
BED=shapely.union_all([a.buffer(2.5) for a in JRT]+[g.buffer(.3) for _,k,g in PF if not k]).buffer(5).buffer(-5).intersection(FIELD)
BED=shapely.union_all([g for g in getattr(BED,'geoms',[BED]) if g.area>60]); BED=shapely.union_all([shapely.Polygon(g.exterior) for g in getattr(BED,'geoms',[BED])])
def ribbon(o,T,Cc,s0,s1,z,rail=True,h=lambda s:0*np.asarray(s,float)):
    step=(50,25,6.25,6.25)[o.d]
    for a,k in zip(T,Cc):
        g=a.intersection(shapely.box(s0,-240,s1,20))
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
def field(o,s0,s1):
    z=JR-.22; g0=(50,25,12.5,12.5)[o.d]; ns=max(1,int(round((s1-s0)/g0))); ss=np.linspace(s0,s1,ns+1)
    for a,b in zip(ss[:-1],ss[1:]):
        for y in np.arange(-168,-6,g0):
            r=BED.intersection(shapely.box(a,y,b,y+g0))
            for r in getattr(r,'geoms',[r]):
                if r.geom_type!='Polygon' or r.area<.05: continue
                for t in shapely.constrained_delaunay_triangles(r).geoms: q=np.array(t.exterior.coords)[:3]; o.face(np.c_[q,np.full(3,z)],'ballast',(0,0,1),[((u-a)/(b-a),(v-y)/g0) for u,v in q])
    E=BED.simplify(.15)
    for g in getattr(E,'geoms',[E]):
        q=np.array(shapely.geometry.polygon.orient(g).exterior.coords)
        for a,b in zip(q[:-1],q[1:]):
            m=(a+b)/2
            if s0<=m[0]<s1 and np.hypot(*(b-a))>.2: o.wall(a,b,GND-1.5,z,'ballast',25,((b-a)[1],-(b-a)[0],0))
    ribbon(o,JRT,JRC,s0,s1,JR)
    if o.d>=1:                                                                        # overhead line portals in the open yard
        for s in np.arange(6705,7290,45.):
            if not s0<=s<s1 or 6915<s<7105: continue
            y=cross(JRT,s); gaps=[(a+b)/2 for a,b in zip(y[:-1],y[1:]) if b-a>5.4]; col=[y[0]-3]; e=min(y[-1]+2.6,-9.5 if s<7070 else -6.6)
            for g in gaps+[e]:
                if g==e or min([x for x in gaps+[e] if x>g],default=e)-col[-1]>42: col.append(g)
            for g in col: o.box(s-.2,s+.2,g-.2,g+.2,GND,JR+8,'metal',skip='+z-z')
            o.box(s-.25,s+.25,col[0],col[-1],JR+7.2,JR+7.8,'metal',skip='-y+y')
HA,HB=J((808,485),(905,462),(945,695),(858,712)),J((912,460),(1155,410),(1190,630),(965,692)); HC=J((1156,385),(1385,340),(1418,590),(1181,632)); COVER=[shapely.Polygon(a) for a in(HA,HB,HC)]
def platforms(o,s0,s1,kk=False,z=JR,ph=PH,h=lambda s:0*np.asarray(s,float)):
    for r,k,g,e in PE:
        if k!=kk or len(e)<2: continue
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
            if y1[i]-y0[i]<2.2 or any(v.contains(shapely.Point((cs[i]+cs[i+1])/2,(ym[i]+ym[i+1])/2)) for v in COVER): continue
            j=slice(i,i+2); S2=cs[j]; t='grey' if kk else 'roofw'
            o.strip(S2,y0[j]-.1,zt[j]+.55,ym[j],zt[j]+.25,t,u,(0,.5)); o.strip(S2,ym[j],zt[j]+.25,y1[j]+.1,zt[j]+.55,t,u,(.5,1))
            if o.d>=1:
                o.strip(S2,y0[j]-.1,zt[j]+.2,y1[j]+.1,zt[j]+.2,'soffit',(0,0,-1)); o.strip(S2,y0[j]-.1,zt[j]+.55,y0[j]-.1,zt[j]+.2,'white',(0,-1,0)); o.strip(S2,y1[j]+.1,zt[j]+.55,y1[j]+.1,zt[j]+.2,'white',(0,1,0))
                wd=y1[i]-y0[i]
                for yy in((ym[i],) if wd<11 else (y0[i]+wd*.28,y0[i]+wd*.72)): o.box(cs[i]+3,cs[i]+3.3,yy-.15,yy+.15,zt[i]-3.45,zt[i]+.2,'white',skip='+z-z')
                if o.d>=2 and i%4==2 and wd>3.4:
                    for q in(1,-1): x=cs[i]+7+q*.05; w2=1.5; p=[(x,ym[i]-w2,zt[i]-.35),(x,ym[i]+w2,zt[i]-.35),(x,ym[i]+w2,zt[i]-.8),(x,ym[i]-w2,zt[i]-.8)]; o.face(p,'signs',(q,0,0),[(0,0),(1,0),(1,1),(0,1)] if q>0 else [(1,0),(0,0),(0,1),(1,1)])
                    if wd>5: o.box(cs[i]+8.5,cs[i]+11.5,ym[i]-.9,ym[i]+.9,zt[i]-3.45,zt[i]-1.2,'blue')
# ---------------------------------------------------------------- halls over the platforms
def columns(o,c,z1,step=11.):
    if o.d<1: return
    g=shapely.Polygon(c); a,b,e,f=g.bounds
    for s in np.arange(a+3,e,step):
        for y in np.arange(b+1.5,f,2.2):
            if g.contains(shapely.Point(s,y)) and on_platform(s,y) and not on_platform(s,y-2.2): o.box(s-.35,s+.35,y+.65,y+1.35,JR+PH,z1,'white',skip='+z-z')
def bil(c,u,v): c=np.array(c,float); return (c[0]*(1-u)+c[1]*u)*(1-v)+(c[3]*(1-u)+c[2]*u)*v
FL=9.6                                                                                # underside of the concourse
def concourse(o):
    n=(1,2,3,3)[o.d]
    for c,z,e in((HA,17.2,0),(HB,18.6,1)):
        o.prism(c,FL,FL+2.2,'louver',14); o.prism(c,FL+2.2,z,'glass',7); o.patch([(*p,FL) for p in c],'soffit',(0,0,-1),n,n)
        r=np.array(c)+(np.array(c)-np.mean(c,0))*.012; o.prism(r,z,z+.7,'white',30,'roofb',(n if e else 1,n*2)); columns(o,c,FL)
    if o.d>=1:
        for u in(.62,.84):                                                            # skylights on the great roof
            for k in range(8 if u>.8 else 5):
                p=bil(HB,u,(k+.7)/8.6+(0 if u>.8 else .33)); a,b,y,z=p[0]-4.4,p[0]+4.4,p[1],19.3
                o.face([(a,y-1.3,z+.05),(b,y-1.3,z+.05),(b,y,z+1.9)],'glass',(0,-1,.4),[(0,1),(1,1),(1,0)]); o.face([(a,y+1.3,z+.05),(b,y+1.3,z+.05),(b,y,z+1.9)],'white',(0,1,.4),[(0,1),(1,1),(1,0)]); o.face([(b,y-1.3,z+.05),(b,y+1.3,z+.05),(b,y,z+1.9)],'white',(1,0,0),[(0,1),(1,1),(.5,0)])
        q=bil(HB,.5,.14); o.box(q[0]-6,q[0]+6,q[1]-5,q[1]+5,19.3,21,'white',top='hvac')
    c=J((967,692),(1045,676),(1049,710),(971,727)); o.prism(c,FL,15.5,'louver',10,'terra',(2,1),'grey')
def east(o):
    """shops east of the great hall"""
    for c,z0,z,t,r,n in((J((990,322),(1006,318),(1018,402),(990,420)),FL,16,'louver','grey',(1,2)),(J((1006,255),(1080,247),(1087,388),(1018,398)),FL,21,'office','grey',(1,2)),(J((1080,262),(1133,255),(1160,392),(1087,404)),FL,16.5,'louver','roofw',(1,3))):
        o.prism(c,z0,z,t,16,r,n,'soffit',vr=(0,.44) if t=='office' else (0,1)); columns(o,c,FL)
    if o.d>=1:
        c=J((1006,255),(1080,247),(1087,388),(1018,398)); o.patch([(*bil(c,u,v),21.15) for u,v in((.08,.06),(.92,.06),(.92,.5),(.08,.5))],'hvac',(0,0,1),1,1); p=[bil(c,u,v) for u,v in((.1,.56),(.9,.56),(.9,.95),(.1,.95))]; m=np.mean(p,0)
        for k in range(4): a,b=p[k],p[(k+1)%4]; g=(a+b)/2-m; o.face([(*a,21.1),(*b,21.1),(*m,24.6)],'glass',(*g/np.hypot(*g),.6),[(0,1),(1,1),(.5,0)])
def south(o):
    """older hall south of the concourse: five bays with roof lights, open below"""
    o.prism(HC,12.4,15,'white',30,None,bottom='soffit'); columns(o,HC,12.4); v=[0,.2,.4,.6,.8,1.]
    for a,b in zip(v[:-1],v[1:]):
        p=[bil(HC,0,a),bil(HC,1,a),bil(HC,1,(a+b)/2),bil(HC,0,(a+b)/2),bil(HC,1,b),bil(HC,0,b)]; h=(15,15,16.3,16.3,15,15); w=[(*x,z) for x,z in zip(p,h)]; t='roofg' if a<.75 else 'terra'
        o.face([w[0],w[1],w[2],w[3]],t,(0,.3,1),[(0,0),(1,0),(1,.5),(0,.5)]); o.face([w[3],w[2],w[4],w[5]],t,(0,-.3,1),[(0,.5),(1,.5),(1,1),(0,1)])
        for x,q in((0,-1),(1,1)): i=(0,3,5) if x==0 else (1,2,4); o.face([w[k] for k in i],'white',(q,0,0),[(0,1),(.5,0),(1,1)])
def tube(o,path,hw,top,wing=0):
    p=np.array(path,float); P=[p[0]]
    for a,b in zip(p[:-1],p[1:]): n=max(1,int(round(np.hypot(*(b-a))/((60,30,10,10)[o.d])))); P+=[a+(b-a)*k/n for k in range(1,n+1)]
    P=np.array(P); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; n=(4,6,9,13)[o.d]; th=np.linspace(0,np.pi,n+1); hh=top-13.
    ring=[(hw*np.cos(a),13+hh*np.sin(a)) for a in th]
    for i in range(len(P)-1):
        f=lambda w,z,j:(*(P[j]+l[j]*w),z); d3=lambda w,z:(*(l[i]*w),z)
        for (w0,z0),(w1,z1) in zip(ring[:-1],ring[1:]): m=(w0+w1)/2; o.face([f(w0,z0,i),f(w0,z0,i+1),f(w1,z1,i+1),f(w1,z1,i)],'tube',d3(m/hw,.4+((z0+z1)/2-13)/hh),[(0,.1),(1,.1),(1,.9),(0,.9)])
        W2=hw+wing
        for s in(1,-1):
            if wing: o.face([f(s*hw*.97,14.2,i),f(s*hw*.97,14.2,i+1),f(s*W2,13.4,i+1),f(s*W2,13.4,i)],'tube',(0,0,1)); 
            o.face([f(s*W2,13.4 if wing else 13,i),f(s*W2,13.4 if wing else 13,i+1),f(s*W2,FL,i+1),f(s*W2,FL,i)],'glass',d3(s,0),[(0,0),(1,0),(1,.4),(0,.4)])
        o.face([f(W2,FL,i),f(W2,FL,i+1),f(-W2,FL,i+1),f(-W2,FL,i)],'soffit',(0,0,-1))
        if o.d>=2:
            for w in(-1.6,0,1.6): c=(P[i]+P[i+1])/2+l[i]*w; o.box(c[0]-.55,c[0]+.55,c[1]-.55,c[1]+.55,top-.5,top+.3,'white')
        if o.d>=1:
            for w in(W2-1,-W2+1):
                c=P[i]+l[i]*w
                if on_platform(*c): o.box(c[0]-.35,c[0]+.35,c[1]-.35,c[1]+.35,JR+PH,FL,'white',skip='+z-z')
def passages(o):
    y=lambda c:(c[0],BW+.1); a=J((850,195),(866,292),(938,447)); a[0]=y(a[0]); tube(o,a,6.2,18.2,wing=3.6); b=J((758,195),(816,478)); b[0]=y(b[0]); tube(o,b,5.,16.6); c=J((1126,195),(1153,330)); c[0]=y(c[0]); tube(o,c,4.8,16.4)
def offices(o):
    for c,h,t in((J((288,206),(420,206),(424,252),(292,256)),28,'office'),(J((440,206),(550,206),(552,248),(440,250)),10,'louver'),(J((605,206),(725,206),(725,232),(605,238)),22,'office')):
        o.prism(c,GND-1.5,h,t,25 if t=='office' else 14,'grey',(1,1),vr=(0,min(1,h/25)))
        if o.d>=1: o.patch([(*bil(c,u,v),h+.12) for u,v in((.06,.1),(.94,.1),(.94,.9),(.06,.9))],'hvac' if t=='office' else 'roofw',(0,0,1),2,1)
# ---------------------------------------------------------------- Keikyu: raised station west of the JR tracks, ramp down to the tunnel in the north
KZ=10.4; ramp=lambda s:-np.clip((6860-np.asarray(s,float))*.03,0,6.4)
def keikyu(o):
    a,b=6762.,7238.; ss=lin(a,b,12.5 if o.d>=1 else 50); E=[]
    for s in ss:
        y=cross(KKT,min(max(s,a+.5),b-.5)); E.append((min(y)-2.3,max(y)+2.3))
        for _,k,_,e in PE:
            if k and e[0,0]-3<s<e[-1,0]+3: E[-1]=(min(E[-1][0],np.interp(s,e[:,0],e[:,1])-.3),max(E[-1][1],np.interp(s,e[:,0],e[:,2])+.3))
    E=np.array(E); z=KZ-.24+ramp(ss); o.strip(ss,E[:,0],z,E[:,1],z,'conc',(0,0,1),(.2,.8))
    for i in range(len(ss)-1):                                                         # arches towards the street beside the station
        if 7000<ss[i]<7125: o.strip(ss[i:i+2],E[i:i+2,0]-.12,z[i:i+2]+.9,E[i:i+2,0]-.12,GND,'arcade',(0,-1,0),ur=(0,.5) if o.d>=1 else (0,1))
    for y,w in((E[:,0],-1),(E[:,1],1)): o.strip(ss,y,z+1.2,y,GND-1.5,'conc',(0,w,0)); o.strip(ss,y-w*.2,z+1.2,y-w*.2,z,'conc',(0,-w,0),(0,.2)); o.strip(ss,y,z+1.2,y-w*.2,z+1.2,'grey',(0,0,1))
    for s,w,i in((a,-1,0),(b,1,-1)): o.wall((s,E[i,0]),(s,E[i,1]),GND-1.5,z[i],'conc',12,(w,0,0))
    ribbon(o,KKT,KKC,a,b,KZ,h=ramp); platforms(o,6990,b,True,KZ,PH,ramp)
KH=[(J((1205,655),(1352,628),(1395,800),(1218,858)),20.5,'roofw'),(J((1122,732),(1206,704),(1218,858),(1168,868)),19.,'roofw'),(J((1352,640),(1430,632),(1490,768),(1395,800)),18.6,'roofw'),(J((1352,614),(1420,600),(1429,632),(1354,640)),17.2,'brown')]
def keikyu_hall(o):
    for c,h,t in KH:
        o.prism(c,16.4,h,'louver',16,t,(2,3) if o.d>=2 else (1,2),'soffit')
        if o.d>=2 and t=='roofw':
            for v in(.3,.5): p=[bil(c,u,w) for u,w in((.12,v),(.88,v),(.88,v+.05),(.12,v+.05))]; o.patch([(*x,h+.12) for x in p],'grey',(0,0,1))
    f=[KH[1][0][3],KH[0][0][3],KH[0][0][2],KH[2][0][2]]
    for a,b in zip(f[:-1],f[1:]): o.wall(a,b,GND,16.4,'arcade',30,(0,-1,0))                  # arches towards the street
    a=KH[1][0]; o.wall(a[0],a[3],GND+6,16.4,'glass',10,(-1,0,0))
    o.prism(J((1148,786),(1192,778),(1198,850),(1160,860)),19.,25.,'louver',12,'hvac'); p,r=np.array(f[0]),np.array(f[1]); m=(p+r)/2; e=(r-p)/np.hypot(*(r-p)); q=[m-e*8,m+e*8]; o.face([(q[0][0],q[0][1]-.2,18.4),(q[1][0],q[1][1]-.2,18.4),(q[1][0],q[1][1]-.2,16.6),(q[0][0],q[0][1]-.2,16.6)],'signs',(0,-1,0))
def takanawa(o):
    c=J((848,768),(1052,744),(1060,792),(860,836)); o.prism(c,GND-.5,14,'taka',25,'grey',(3,1)); 
    if o.d>=1: o.patch([(*bil(c,u,v),14.12) for u,v in((.04,.2),(.96,.2),(.96,.8),(.04,.8))],'hvac',(0,0,1),4,1)
    a,b=np.array(c[3]),np.array(c[2]); e=(b-a)/np.hypot(*(b-a)); m=(a+b)/2; p,r=m-e*13,m+e*13; o.face([(p[0],p[1]+.3,17.6),(r[0],r[1]+.3,17.6),(r[0],r[1]+.3,14.4),(p[0],p[1]+.3,14.4)],'sign',(0,-1,0)); o.face([(p[0],p[1]+.4,17.6),(r[0],r[1]+.4,17.6),(r[0],r[1]+.4,14.4),(p[0],p[1]+.4,14.4)],'grey',(0,1,0))
    s=np.array([a,b]); w=np.array([-e[1],e[0]]); w=w if w[1]<0 else -w; k=[a,b,b+w*4,a+w*4]; o.prism(k,7.9,8.6,'blue',30,'grey',(1,1),'soffit')                          # canopy over the entrance
FN=dict(Hall_N=hall_n,Hall_M1=hall_m1,Hall_M2=hall_m2,Hall_C=hall_c,Hall_S=hall_s,Field_1=lambda o:field(o,6692,6830),Field_2=lambda o:field(o,6830,6970),Field_3=lambda o:field(o,6970,7120),Field_4=lambda o:field(o,7120,7290),
 Platforms_N=lambda o:platforms(o,6692,6925),Platforms_M=lambda o:platforms(o,6925,7050),Platforms_S=lambda o:platforms(o,7050,7290),Concourse=concourse,East=east,South=south,Passages=passages,Offices=offices,Keikyu=keikyu,Keikyu_Hall=keikyu_hall,Takanawa=takanawa)
def write(path,name,mesh,far):
    B.gltf(path,name,mesh,far); g=json.load(open(path+'.gltf')); lit=not far and not re.search('Field',name); m=g['materials'][0]
    for i in g['images']: i['uri']=i['uri'].replace('N700S_','SGW_')
    m['name']=m['name'].replace('N700S_Body','SGW')+('' if lit or far else '_Dark'); m['emissiveFactor']=[400,400,400] if lit else [0,0,0]; lit or m.pop('emissiveTexture',None); g['asset']['generator']='N700S line builder'; json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
W0=I.write
def always(path,name,mesh,far):
    """the platforms lie inside a building: their lamps burn by day too, so without the day and night switch"""
    W0(path,name,mesh,far); g=json.load(open(path+'.gltf')); e='ASOBO_material_day_night_switch'; g['materials'][0]['extensions'].pop(e); g['extensionsUsed'].remove(e); g['materials'][0]['name']+='_Day'
    if not g['materials'][0]['extensions']: g['materials'][0].pop('extensions')
    json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
def one(j):
    if j[0]=='line': I.write=always if 'Station' in j[1] or 'Sign' in j[1] else W0; n,f=j[1],LINEPARTS[j[1]]; I.export(n,f,[40,15,5,.5] if 'Throat' not in n else [34,12,3.5,.5])
    else:
        I.write=write; n='TKD_Shinagawa_'+j[1]
        def f(d): o=Mesh(S.PART[j[1]],d); FN[j[1]](o); return o.m
        I.export(n,f,[24,6,1.8,.3])
    return I.REP[-4:]
LINEPARTS={'TKD_Station_Shinagawa':station,'TKD_Sign_Shinagawa':sign,**{f'TKD_Throat_Shinagawa_{n}{k}':(lambda d,s=s,k=k:throat(s,k,d)) for n,s in(('N',-1),('S',1)) for k in range(S.NT)}}
if __name__=='__main__':
    import multiprocessing as mp
    os.makedirs(OUT,exist_ok=True); only=sys.argv[2:]; jobs=[('line',n) for n in LINEPARTS]+[('part',n) for n in S.PART]; jobs=[j for j in jobs if not only or any(k in j[1] for k in only)]
    with mp.get_context('fork').Pool(min(4,os.cpu_count())) as p:
        for r in p.imap(one,jobs,chunksize=1): print(r[0][0],'vertices',[x[2] for x in r],'minSize',[x[4] for x in r],flush=True)
