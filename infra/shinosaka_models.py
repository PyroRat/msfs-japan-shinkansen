"""Models of Shin-Osaka station ->  python shinosaka_models.py OUT [name ...]   (TKD_ShinOsaka_*). Places and measures: shinosaka.py, textures: shinosaka_tex.py"""
import sys,os,numpy as np,shapely; sys.path.insert(0,'..')
import imodels as I, shinosaka as S
from station import Mesh,Yard,lin,write,lights
OUT=sys.argv[1]; GND,JR,PH,H=S.GND,S.JR,I.PH,S.H; UP,DN=(0,0,1),(0,0,-1); FAR=(60,30,12.5,12.5); EAVE=7.3                 # EAVE: edge of the roofs above the rails
SY=Yard(S.OWN+S.YARD,S.PF,yr=(-60,90),cover=[S.HALL],gap=1.8); JY=Yard(S.JRT,[],yr=(-90,90)); JY.lay(S.LOW); HZ=lambda s:H(s)-S.Z
ROOF=[(-30.8,-20.),(-17.2,-1.4),(1.4,20.3),(22.,39.8),(43.6,59.8)]                     # one roof over every platform, open above the tracks between them
STAIR=(-150.,-62.,40.,128.); BLOCK=(('27',-62),('25;26',-62),('23;24',-62),('21;22',-62))
def bands(o,ss,lo,hi,z,tile,out,w,dz=0.):
    n=max(1,int(round(np.mean(hi-lo)/w)))
    for k in range(n): o.strip(ss,lo+(hi-lo)*k/n,z+dz,lo+(hi-lo)*(k+1)/n,z+dz,tile,out)
def hall(o,a,b):
    """walls with the street level, roofs, floor"""
    ss=lin(a,b,25 if o.d else 55); h=H(ss); u=GND+5.2
    for v,w in((S.HN,-1),(S.HS,1)):
        o.strip(ss,v,h+EAVE,v,u,'podium',(0,w,0)); o.strip(ss,v,u,v,GND-.3,'arcade',(0,w,0),ur=(0,1)); o.strip(ss,v,GND-.3,v,GND-2,'conc',(0,w,0),(0,.1)); o.strip(ss,v-w*.35,h+EAVE,v-w*.35,h-.25,'louver',(0,-w,0))
        if o.d>=1: o.box(a,b,*sorted((v,v+w*1.3)),u-.35,u,'white',skip='-s+s')                  # canopy over the pavement
    for s,q in((S.B0,-1),(S.B1,1)):                                                     # ends: street level closed, platforms open
        if s not in(a,b): continue
        o.wall((s,S.HN),(s,S.HS),GND-2,float(H(s))-.25,'conc',12,(q,0,0),(0,.5))
        for v0,v1 in((S.HN,S.HN+.5),(S.HS-.5,S.HS)): o.box(s-.3,s+.3,v0,v1,GND-1,float(H(s))+EAVE,'white')
    o.strip(ss,np.full(len(ss),S.HN),h-.24,np.full(len(ss),S.HS),h-.24,'conc',UP) if o.d<1 else bands(o,ss,np.full(len(ss),S.HN),np.full(len(ss),S.HS),h,'conc',UP,13,-.24)
    for y0,y1 in ROOF:
        n=(2,2,4,6)[o.d]; v=np.linspace(y0,y1,n+1); r=.95*(1-(2*(v-y0)/(y1-y0)-1)**2); cs=lin(a,b,12.5 if o.d>=2 else 27)
        for p,q,zp,zq in zip(v[:-1],v[1:],r[:-1],r[1:]): o.strip(cs,p,H(cs)+EAVE+.25+zp,q,H(cs)+EAVE+.25+zq,'roofw',(0,-(zq-zp)/(q-p),1),(.1,.9))
        o.strip(cs,y0,H(cs)+EAVE,y1,H(cs)+EAVE,'soffit',DN)
        for e,w in((y0,-1),(y1,1)): o.strip(cs,e,H(cs)+EAVE+.25,e,H(cs)+EAVE,'white',(0,w,0))
        for s,q in((S.B0,-1),(S.B1,1)):
            if s in(a,b): z=float(H(s))+EAVE; o.face([(s,p,z+.25+k) for p,k in zip(v,r)]+[(s,y1,z),(s,y0,z)],'white',(q,0,0),[(.5,.5)]*(n+3))
        if o.d>=1 and a<-62<=b and y1<40: m=(y0+y1)/2; o.box(-66,-58,m-4,m+4,float(H(-62))+EAVE,float(H(-62))+EAVE+3.2,'white')      # lift housings
    if o.d>=2:                                                                        # beams that carry the overhead line in the gaps
        for s in np.arange(np.ceil(a/25)*25+6,b,25.):
            for p,q in zip(ROOF[:-1],ROOF[1:]): o.box(s-.15,s+.15,p[1]-.3,q[0]+.3,float(H(s))+EAVE-.35,float(H(s))+EAVE-.05,'metal',skip='-y+y')
    if a<=-20<b:                                                                       # name on the side of the forecourt
        z=float(H(0))+EAVE; v=S.HS+.2; x=np.clip(-20,a+14,b-14); o.face([(x-13,v,z+1.9),(x+13,v,z+1.9),(x+13,v,z-1.35),(x-13,v,z-1.35)],'sign',(0,1,0),[(1,0),(0,0),(0,1),(1,1)]); o.box(x-13.1,x+13.1,v-.35,v-.02,z-1.4,z+1.95,'white',skip='+y')
def inside(o,a,b):
    """tracks, platforms and what stands on them"""
    SY.ribbon(o,a,b,S.Z,h=HZ); SY.platforms(o,a,b,S.Z,PH,HZ)
    for r,y0,y1 in S.PLAT:
        m=(y0+y1)/2; w=y1-y0; out=r in('20','27')
        for s in np.arange(np.ceil((a+200)/12.5)*12.5-200,b,12.5):
            if not S.A0+2<s<S.A1-2: continue
            z=float(H(s)); k=int(round((s+200)/12.5))
            if o.d>=1:
                for v in((m,) if w<10.4 else (m-w*.17,m+w*.17)): o.box(s-.3,s+.3,v-.3,v+.3,z+PH,z+EAVE,'white',skip='+z-z')
            if o.d<2: continue
            if k%3==0:
                for q in(1,-1): x=s+5+q*.06; p=[(x,m-2,z+4.55),(x,m+2,z+4.55),(x,m+2,z+3.85),(x,m-2,z+3.85)]; o.face(p,'signs',(q,0,0),[(0,0),(1,0),(1,1),(0,1)] if q>0 else [(1,0),(0,0),(0,1),(1,1)])
                if o.d>=3:
                    for v in(-1.6,1.6): o.box(s+4.97,s+5.03,m+v-.03,m+v+.03,z+4.55,z+EAVE,'metal',skip='+z-z')
            near=min(abs(s+5-t) for t in STAIR)
            if near>15 and k%3==1 and w>8:                                                # waiting rooms
                h=1.25; z0,z1=z+PH+.7,z+PH+2.3; t=np.array([s+2,s+10]); o.box(*t,m-h,m+h,z+PH,z0,'grey',skip='+z-z'); o.box(*t,m-h,m+h,z1,z1+.4,'white',skip='')
                for q in(1,-1): o.strip(t,m+q*h,z1,m+q*h,z0,'glass',(0,q,0),(.127,.247),(.13,.87)); x=s+6+q*4; o.face([(x,m-h,z1),(x,m+h,z1),(x,m+h,z0),(x,m-h,z0)],'glass',(q,0,0),[(.25,.127),(.5,.127),(.5,.247),(.25,.247)])
            elif near>15 and k%3==2: o.box(s+4,s+5,m-.9,m+.9,z+PH,z+PH+1.9,'blue')
        for t in STAIR:                                                                # stairs down to the concourse: parapet and dark opening
            if not a<=t<b or o.d<1: continue
            z=float(H(t))+PH; h=1.5 if w<9 else 2.1; e=m if not out else m+(1.2 if r=='20' else -1.2)
            o.box(t-7,t+7,e-h,e+h,z,z+1.15,'white',top='white'); o.patch([(t-6.8,e-h+.2,z+1.17),(t+6.8,e-h+.2,z+1.17),(t+6.8,e+h-.2,z+1.17),(t-6.8,e+h-.2,z+1.17)],'black',UP)
def deck(o,a,b):
    """viaduct with the points"""
    ss=lin(a,b,FAR[o.d]); lo,hi,h=S.DN(ss),S.DT(ss),H(ss); bands(o,ss,lo,hi,h,'conc',UP,13,-.24); o.strip(ss,lo,h-2.1,hi,h-2.1,'grey',DN)
    for y,w in((hi,1),(lo,-1)):
        o.strip(ss,y,h+1.,y,h-2.1,'conc',(0,w,0),(0,.3))
        if o.d>=1: o.strip(ss,y-w*.25,h+1.,y-w*.25,h-.25,'wall' if 0 else 'conc',(0,-w,0),(0,.15)); o.strip(ss,y,h+1.,y-w*.25,h+1.,'grey',UP)
    low=shapely.union_all([t.buffer(2.6) for t in S.JRT]) if S.JRT else shapely.Point(0,999)
    for s in np.arange(np.ceil(a/12.5)*12.5+3,b,12.5 if o.d>=2 else 25):                  # columns, not in the way of the conventional lines
        y0,y1=float(S.DN(s))+1.2,float(S.DT(s))-1.2; n=max(1,int(round((y1-y0)/10))); z=float(H(s))
        for v in np.linspace(y0,y1,n+1):
            if not low.contains(shapely.Point(s,v)): o.box(s-.5,s+.5,v-.5,v+.5,GND-1.5,z-2.1,'conc',skip='+z-z')
        if o.d>=2: o.box(s-.45,s+.45,y0,y1,z-3.1,z-2.05,'conc',skip='+z')
    SY.ribbon(o,a,b,S.Z,h=HZ)
    if o.d>=1:
        for s in np.arange(-640,660,40.):
            if not a<=s<b: continue
            z=float(H(s)); y0,y1=float(S.DN(s))+.5,float(S.DT(s))-.5; c=[y0]; gap=sorted(SY.cross(s)); g=[(u+v)/2 for u,v in zip(gap[:-1],gap[1:]) if v-u>5.6]; c+=[x for x in g if 14<x-y0 and y1-x>14][:1]+[y1]
            for v in c: o.box(s-.16,s+.16,v-.16,v+.16,z-.25,z+7.6,'metal',skip='+z-z')
            o.box(s-.16,s+.16,y0,y1,z+6.9,z+7.3,'metal',skip='-y+y')
    for s,w in((S.B0,1),(S.B1,-1)):                                                     # towards the hall nothing is open
        if s in(a,b): o.wall((s-w*.05,float(S.DN(s))),(s-w*.05,float(S.DT(s))),GND-1.5,float(H(s))-.25,'conc',12,(-w,0,0),(0,.5))
def ground(o,a,b): JY.field(o,a,b,JR,GND,-90,90); JY.ribbon(o,a,b,JR)
KIND=dict(Hall=hall,Inside=inside,Deck=deck,Ground=ground); FN={n:(lambda o,n=n,r=r:KIND[n.split('_')[0]](o,*r)) for n,r in S.SPAN.items()}
def lamps(n):
    """street lights under the roofs of the outer platforms; the module lights the two in the middle as everywhere"""
    if not n.startswith('Inside'): return []
    a,b=S.SPAN[n]; return [(s,(y0+y1)/2,float(H(s))+EAVE-.3) for j,(r,y0,y1) in enumerate(S.PLAT) if r not in('25;26','23;24') for s in np.arange(-195+12.5*(j%2),S.A1,25.) if a<=s<b]
def job(n):
    def w(path,*a):
        write(path,*a,'SOS','Deck|Ground'); q=lamps(n)
        if q and not path.endswith('LOD03'): lights(path,[Mesh(S.PLAN,S.PART[n],3).t([p])[0] for p in q],7000)
    def f(d): o=Mesh(S.PLAN,S.PART[n],d); FN[n](o); return o.m
    I.write=w; I.export('TKD_ShinOsaka_'+n,f,[24,6,1.8,.3],out=OUT); return n,[r[2] for r in I.REP[-4:]]
def check():
    """nothing may stand in the way of the trains: 1.7 m to both sides, 0.3 to 4.5 m above the rail"""
    t=shapely.union_all([shapely.LineString(S.W(*np.array(shapely.segmentize(a,10).coords).T)) for a in S.OWN]); bad=0
    for n,f in FN.items():
        o=Mesh(S.PLAN,S.PART[n],3); f(o); p,_,_,i=o.m.done(); q=np.asarray(p)[np.asarray(i).reshape(-1,3)]; s=S.P(q.mean(1)[:,:2]+o.o[:2])[:,0]; z=H(s); q=q[(q[:,:,2].max(1)+o.o[2]>z+.3)&(q[:,:,2].min(1)+o.o[2]<z+4.5)][:,:,:2]+o.o[:2]
        for g in q:
            h=shapely.MultiPoint(g).convex_hull
            if h.distance(t)<1.68: bad+=1; bad<9 and print('in the way',n,S.P(g).round(1).tolist(),round(h.distance(t),2))
    assert not bad,bad
if __name__=='__main__':
    import multiprocessing as M
    os.makedirs(OUT,exist_ok=True); only=sys.argv[2:]; N=[n for n in FN if not only or any(k in n for k in only)]
    with M.get_context('fork' if 'fork' in M.get_all_start_methods() else 'spawn').Pool(min(8,os.cpu_count())) as P:
        for r in P.imap(job,N,1): print(*r)
    check(); print(len(N),'models')
