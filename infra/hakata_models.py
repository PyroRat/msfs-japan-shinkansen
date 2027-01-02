"""Models of Hakata station ->  python hakata_models.py OUT [name ...]   (TKD_Hakata_*). Places and measures: hakata.py, textures: shinosaka_tex.py"""
import sys,os,numpy as np,shapely; sys.path.insert(0,'..')
import imodels as I, hakata as S
from station import Mesh,Yard,lin,write,lights
OUT=sys.argv[1]; GND,JR,PH,H=S.GND,S.JR,I.PH,S.H; UP,DN=(0,0,1),(0,0,-1); FAR=(60,30,12.5,12.5); EAVE,DECK,LOWY=7.3,8.4,-13.6                 # above the rails: ceiling over the platforms, car park; LOWY: its western edge in the northern half
SY=Yard(S.OWN+S.YARD,S.PF,yr=(-60,60),cover=[S.HALL],gap=1.8); JY=Yard(S.JRT,[],yr=(-60,60)); JY.lay(S.LOW); HZ=lambda s:H(s)-S.Z
STAIR=(-150.,-62.,40.,128.)
def bands(o,ss,lo,hi,z,tile,out,w,dz=0.):
    n=max(1,int(round(np.mean(hi-lo)/w)))
    for k in range(n): o.strip(ss,lo+(hi-lo)*k/n,z+dz,lo+(hi-lo)*(k+1)/n,z+dz,tile,out)
def hall(o,a,b):
    """walls with the street level, the car park on the roof, the lower roof over platform 11;12 north of the crossing building, floor"""
    ss=lin(a,b,25 if o.d else 55); h=H(ss); u=GND+5.2; low=b<=-25; top=EAVE if low else DECK+1.2
    for v,w,t in((S.HN,-1,top),(S.HS,1,DECK+1.2)):
        o.strip(ss,v,h+t,v,u,'podium',(0,w,0)); o.strip(ss,v,u,v,GND-.3,'arcade',(0,w,0),ur=(0,1)); o.strip(ss,v,GND-.3,v,GND-2,'conc',(0,w,0),(0,.1)); o.strip(ss,v-w*.35,h+EAVE,v-w*.35,h-.25,'louver',(0,-w,0))
        if o.d>=1 and w>0: o.box(a,b,*sorted((v,v+w*1.3)),u-.35,u,'white',skip='-s+s')     # canopy over the pavement
    yl=LOWY if low else S.HN; zd=DECK
    for s,q in((S.B0,-1),(S.B1,1)):                                                     # ends: street level closed, platforms open, wall of the car park above
        if s not in(a,b): continue
        z=float(H(s)); o.wall((s,S.HN),(s,S.HS),GND-2,z-.25,'conc',12,(q,0,0),(0,.5)); o.wall((s,yl),(s,S.HS),z+EAVE,z+zd+1.2,'conc',12,(q,0,0),(0,.5))
        for v0,v1 in((S.HN,S.HN+.5),(S.HS-.5,S.HS)): o.box(s-.3,s+.3,v0,v1,GND-1,z+EAVE,'white')
    n=len(ss); f=lambda v:np.full(n,float(v)); bands(o,ss,f(S.HN),f(S.HS),h,'conc',UP,13,-.24); o.strip(ss,S.HN,h+EAVE,S.HS,h+EAVE,'soffit',DN)
    bands(o,ss,f(yl),f(S.HS),h,'grey',UP,13,zd)
    for v,w in((yl,1),(S.HS,-1)):                                                       # parapets from inside
        o.strip(ss,v+w*.3,h+zd+1.2,v+w*.3,h+zd,'conc',(0,w,0),(0,.1)); o.strip(ss,v,h+zd+1.2,v+w*.3,h+zd+1.2,'white',UP)
    if low:
        o.strip(ss,LOWY,h+zd+1.2,LOWY,h+EAVE+.3,'conc',(0,-1,0),(0,.3)); o.strip(ss,S.HN,h+EAVE+.3,LOWY,h+EAVE+.9,'roofw',(0,-.03,1),(.1,.9)); o.strip(ss,S.HN,h+EAVE+.3,S.HN,h+EAVE,'white',(0,-1,0))
        if b==-25 or abs(b+25)<.1: z=float(H(b)); o.wall((b,S.HN),(b,LOWY),z+EAVE,z+DECK+1.2,'conc',12,(-1,0,0),(0,.5))
    for s0,s1,y0,y1,t,tile in((-124,-26,-6,S.HS-.02,6.2,'white'),(-26,-17,8,S.HS-.02,4,'white'),(0,8,10,S.HS-.02,3,'white'),(18,27,10,S.HS-.02,3,'white'),(37,47,10,S.HS-.02,3,'white')):      # hall over the concourse, houses of the ramps
        p,q=max(s0,a),min(s1,b)
        if q-p<1: continue
        z0=float(H(p)); o.box(p,q,y0,y1,z0+zd-.3,z0+zd+t,tile,skip=''); o.patch([(p,y0,z0+zd+t+.06),(q,y0,z0+zd+t+.06),(q,y1,z0+zd+t+.06),(p,y1,z0+zd+t+.06)],'roofw',UP)
        if t>6 and o.d>=1: o.strip(np.array([p,q]),y1+.06,z0+zd+t-1,y1+.06,z0+zd+1.4,'podium',(0,1,0))
    if o.d>=2:                                                                         # parked cars
        for j,v in enumerate((-24,-16.5,-9,-1.5,6,13.5)):
            for s in np.arange(np.ceil(a/2.6)*2.6+1.5,b-1.5,2.6):
                if v<yl+3 or -126<s<-15 and v>-9 or -2<s<50 and v>6 or abs(s-S.B0)<14 or abs(s-S.B1)<14: continue
                r=(int(round(s*10))*7919+j*104729)%97
                if r<52: z=float(H(s))+zd; c=('white','grey','black','blue','white','metal')[r%6]; o.box(s-.9,s+.9,v-2.2,v+2.2,z+.3,z+.95,c,skip='-z'); o.box(s-.78,s+.78,v-1.3,v+.9,z+.95,z+1.45,'black',top=c,skip='-z')
    if a<=-75<b:                                                                       # name on the side of the Chikushi exit
        z=float(H(0))+zd+2.6; v=S.HS+.35; x=np.clip(-75,a+14,b-14); o.face([(x-13,v,z+1.9),(x+13,v,z+1.9),(x+13,v,z-1.35),(x-13,v,z-1.35)],'sign',(0,1,0),[(1,0),(0,0),(0,1),(1,1)]); o.box(x-13.1,x+13.1,v-.33,v-.02,z-1.4,z+1.95,'white',skip='+y')
def inside(o,a,b):
    """tracks, platforms and what stands on them"""
    SY.ribbon(o,a,b,S.Z,h=HZ); SY.platforms(o,a,b,S.Z,PH,HZ)
    for r,y0,y1 in S.PLAT:
        m=(y0+y1)/2; w=y1-y0; out=False
        for s in np.arange(np.ceil((a+200)/12.5)*12.5-200,b,12.5):
            if not S.A0+2<s<S.A1-2: continue
            z=float(H(s)); k=int(round((s+200)/12.5))
            if o.d>=1 and min(abs(s-t) for t in STAIR)>7.5:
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
    for s in np.arange(np.ceil(a/12.5)*12.5+3,b,12.5 if o.d>=2 else 25):                  # columns, not in the way of the conventional lines; one row in the river
        if S.RIVER[0]<s<S.RIVER[1] and not -604<s<(-591 if o.d>=2 else -579): continue
        y0,y1=float(S.DN(s))+1.2,float(S.DT(s))-1.2; n=max(1,int(round((y1-y0)/10))); z=float(H(s))
        for v in np.linspace(y0,y1,n+1):
            if not low.contains(shapely.Point(s,v)): o.box(s-.5,s+.5,v-.5,v+.5,GND-1.5,z-2.1,'conc',skip='+z-z')
        if o.d>=2: o.box(s-.45,s+.45,y0,y1,z-3.1,z-2.05,'conc',skip='+z')
    SY.ribbon(o,a,b,S.Z,h=HZ)
    if o.d>=1:
        for s in np.arange(-660,379,40.):
            if not a<=s<b: continue
            z=float(H(s)); y0,y1=float(S.DN(s))+.5,float(S.DT(s))-.5; c=[y0]; gap=sorted(SY.cross(s)); g=[(u+v)/2 for u,v in zip(gap[:-1],gap[1:]) if v-u>5.6]; c+=[x for x in g if 14<x-y0 and y1-x>14][:1]+[y1]
            for v in c: o.box(s-.16,s+.16,v-.16,v+.16,z-.25,z+7.6,'metal',skip='+z-z')
            o.box(s-.16,s+.16,y0,y1,z+6.9,z+7.3,'metal',skip='-y+y')
    for s,w in((S.B0,1),(S.B1,-1)):                                                     # towards the hall nothing is open
        if s in(a,b): o.wall((s-w*.05,float(S.DN(s))),(s-w*.05,float(S.DT(s))),GND-1.5,float(H(s))-.25,'conc',12,(-w,0,0),(0,.5))
def ground(o,a,b): JY.field(o,a,b,JR,GND,-60,60); JY.ribbon(o,a,b,JR)
KIND=dict(Hall=hall,Inside=inside,Deck=deck,Ground=ground); FN={n:(lambda o,n=n,r=r:KIND[n.split('_')[0]](o,*r)) for n,r in S.SPAN.items()}
def lamps(n):
    """street lights under the roofs of the outer platforms; the module lights the two in the middle as everywhere"""
    if not n.startswith('Inside'): return []
    a,b=S.SPAN[n]; return [(s,(y0+y1)/2,float(H(s))+EAVE-.3) for j,(r,y0,y1) in enumerate(S.PLAT) if r=='11;12' for s in np.arange(-195+12.5*(j%2),S.A1,25.) if a<=s<b]
def job(n):
    def w(path,*a):
        write(path,*a,'HKT','Deck|Ground'); q=lamps(n)
        if q and not path.endswith('LOD03'): lights(path,[Mesh(S.PLAN,S.PART[n],3).t([p])[0] for p in q],7000)
    def f(d): o=Mesh(S.PLAN,S.PART[n],d); FN[n](o); return o.m
    I.write=w; I.export('TKD_Hakata_'+n,f,[24,6,1.8,.3],out=OUT); return n,[r[2] for r in I.REP[-4:]]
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
