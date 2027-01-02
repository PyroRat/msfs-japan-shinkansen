"""Models of Ueno station above the ground ->  python ueno_models.py OUT   (models TKD_Ueno_*). Places and heights: ueno.py, textures: ueno_tex.py"""
import sys,os,numpy as np,shapely
import imodels as I, ueno as S
from station import Mesh,Yard,lin,write
OUT=sys.argv[1]; GND,JU,JL,DK,PH=S.GND,S.JU,S.JL,S.DK,I.PH; FL=DK-1.2; UP=(0,0,1); DN=(0,0,-1)                # FL: underside of everything above the elevated tracks
UY=Yard(S.UPT,S.UPF,yr=(5,112),cover=S.OVER); UY.lay(S.UP); LY=Yard(S.LOT,S.LPF,yr=(-28,14),cover=S.OVER); LY.lay(S.LOW); UY.bed=UY.bed.union(S.UP.intersection(shapely.box(-97,0,90,100)))
class Fall(Mesh):
    """elevated yard: everything follows the slope of the tracks"""
    def t(o,p): p=np.array(p,float); p[:,2]+=S.DROP(p[:,0]); return Mesh.t(o,p)
def flat(o,c,z,tile,g=12.,out=UP):
    """level area of any outline, one tile about every g metres"""
    q=c if hasattr(c,'area') else shapely.Polygon(c); g=g if o.d>=1 else g*2; a,b,e,f=q.bounds
    for s in np.arange(a,e,g):
        for y in np.arange(b,f,g):
            for r in S.G(q.intersection(shapely.box(s,y,s+g,y+g))):
                if r.geom_type!='Polygon' or r.area<.05: continue
                for t in S.G(shapely.constrained_delaunay_triangles(r)): v=np.array(t.exterior.coords)[:3]; o.face(np.c_[v,np.full(3,z)],tile,out,[((u-s)/g,(w-y)/g) for u,w in v])
def edge(c,k):
    """side k of an outline that runs round: ends and outward direction"""
    a,b=np.array(c[k],float),np.array(c[(k+1)%len(c)],float); w=np.array([(b-a)[1],-(b-a)[0]])/np.hypot(*(b-a)); m=(a+b)/2; return a,b,(w if not shapely.Polygon(c).contains(shapely.Point(m+w*.05)) else -w)
def sides(o,c,z0,z1,tile,panel,skip=(),vr=(0,1)):
    for k in range(len(c)):
        if k not in skip: a,b,w=edge(c,k); o.wall(a,b,z0,z1,tile,panel,(*w,0),vr)
def rim(o,c,z,h=1.1,tile='white',skip=(),t=.3):
    """parapet with its inner side and top"""
    for k in range(len(c)):
        if k in skip or o.d<1: continue
        a,b,w=edge(c,k); o.wall(a,b,z,z+h,tile,40,(*w,0)); o.wall(a-w*t,b-w*t,z,z+h,tile,40,(*-w,0)); o.face([(*a,z+h),(*b,z+h),(*(b-w*t),z+h),(*(a-w*t),z+h)],'white',UP)
def over(o,c,z,tile,panel,roof,g=12.,skip=(),z0=FL,rimmed=True):
    """building above the elevated tracks, on columns that stand on the platforms"""
    sides(o,c,z0,z,tile,panel,skip); flat(o,c,z,roof,g); flat(o,c,z0,'soffit',14.,DN); rimmed and rim(o,c,z,.9,skip=skip)
    if S.UP.intersects(shapely.Polygon(c)): UY.columns(o,c,JU+PH,z0)
def hut(o,s0,s1,y0,y1,z0,z1,tile='white',top='roofw'): o.box(s0,s1,y0,y1,z0,z1,tile,top=top)
# ---------------------------------------------------------------- tracks
def upper(o,s0,s1):
    UY.field(o,s0,s1,JU,GND-.5,5,112); UY.ribbon(o,s0,s1,JU)
    c=[(88,6.9),(170,7.2),(257,10.9),(285,13.3)]; w=lin(max(s0,88),s1,12.5) if s1>88 else []                     # retaining wall towards the ground level tracks
    if len(w): y=np.interp(w,*np.array(c).T); o.strip(w,y,JU+.4,y,JU-3.5,'conc',(0,-1,0)); o.strip(w,y,JU-3.5,y,GND-.5,'conc',(0,-1,0)); o.strip(w,y,JU+.4,y+.4,JU+.4,'conc',UP,(0,.05)); o.strip(w,y+.4,JU+.4,y+.4,JU-.3,'conc',(0,1,0),(0,.1)); flat(o,S.UP.intersection(shapely.box(w[0],0,w[-1],24)).difference(UY.bed.buffer(-.1)),JU-.26,'conc',12.5)
    if o.d>=1: UY.gantries(o,[s for s in(-245,-205,-165,-125,105,140,175,210,245,275) if s0<=s<s1],JU,JU-.3,lambda s:1e3)
def lower(o):
    LY.field(o,67,285,JL,GND,-28,14); LY.ribbon(o,67,285,JL)
    if o.d>=1: LY.gantries(o,[125,165,205,245],JL,JL-.3,lambda s:1e3)
# ---------------------------------------------------------------- station building of 1932
def front(o):
    H,T=GND+15.,GND+20.; c=S.FRONT; sides(o,c,GND-2,H,'podium',25); flat(o,c,H,'grey',20)
    f=[(-197,-2),(-138.5,-22),(-131,0),(-190,20.5)]; sides(o,f,H,T,'podium',25,vr=(0,.24)); flat(o,f,T,'grey',20); rim(o,f,T)                  # front block, higher than the rest
    w=[(-215.4,40),(-199,40),(-199,3.5),(-213.9,8)]; sides(o,w,H,H+3.2,'podium',25,vr=(0,.22)); flat(o,w,H+3.2,'hvac',14); rim(o,w,H+3.2,.8)
    e=[(-130.5,-21.9),(-116.6,-21.9),(-116.6,3),(-130.5,3)]; sides(o,e,H,H+3.5,'louver',12); flat(o,e,H+3.5,'hvac',13)
    for a,b,d,g,z in(((-198,39.8),(-171.3,39.6),(-171.3,28),(-198,30),19.6),((-171,39.4),(-116.6,29),(-116.6,18.5),(-171,27.5),20.4),((-198,29.5),(-116.6,18),(-116.6,4),(-188,21),19.9)):       # white roofs of the grand concourse
        q=[a,b,d,g]; sides(o,q,H,z,'white',60); m0,m1=(np.array(a)+g)/2,(np.array(b)+d)/2; u=z+1.1; o.patch([(*a,z),(*b,z),(*m1,u),(*m0,u)],'roofw',UP,3,1); o.patch([(*m0,u),(*m1,u),(*d,z),(*g,z)],'roofw',UP,3,1)
    if o.d<1: return
    F=lambda u,v:np.array([-197,-2.])*(1-u)+np.array([-138.5,-22.])*u+np.array([.3235,.9462])*v                                     # along the front and into the building
    o.patch([(*F(.14,4),T+.1),(*F(.80,4),T+.1),(*F(.74,19),T+.1),(*F(.14,19),T+.1)],'arcade',UP)
    n=(-.3235,-.9462,0); k=61.8; a,b=F(.5-11/k,-.35),F(.5+11/k,-.35); o.face([(*a,T-.6),(*b,T-.6),(*b,T-3.4),(*a,T-3.4)],'sign',n,[(0,0),(1,0),(1,1),(0,1)])
    q=[F(.1,0),F(.9,0),F(.9,-6),F(.1,-6)]; sides(o,q,GND+4.4,GND+5.1,'white',30); flat(o,q,GND+5.1,'grey',20); flat(o,q,GND+4.4,'soffit',20,DN); o.wall(F(.1,-.12),F(.9,-.12),GND-.5,GND+4.4,'taka',25,n)      # canopy and entrances
    if o.d>=2:
        for u in np.linspace(.12,.88,8): x,y=F(u,-5.3); o.box(x-.25,x+.25,y-.25,y+.25,GND-1,GND+4.4,'grey',skip='+z-z')
        for u,v in((.05,8),(.9,3),(.9,10)): x,y=F(u,v); hut(o,x-2,x+2,y-2,y+2,T,T+3)
def concourse(o):
    c=S.HALL; H=DK-1.3; sides(o,c,GND-2,H,'glass',14,(3,)); flat(o,c,H,'roofb',16); rim(o,c,H,.8)
    if o.d>=1: [o.box(-113,-100,y-.5,y+.5,H,H+.9,'glass') for y in(-12,-4,4,12,20)]
    for _,_,e in UY.P:                                                                                                              # lifts and stairs from the platforms to the bridge
        if o.d<1 or not e[0,0]<-104<e[-1,0]: continue
        y0,y1=max(np.interp(s,e[:,0],e[:,1]) for s in(-104,-97)),min(np.interp(s,e[:,0],e[:,2]) for s in(-104,-97)); y1-y0>3 and y0>29 and hut(o,-103.5,-97,y0+.6,y1-.6,JU+PH,DK+1.5,'glass')
def panda(o):
    """the wide footbridge from the park to the square"""
    c=S.BRIDGE; over(o,c,DK,'conc',12,'terra',11.15,rimmed=False); flat(o,S.LAND,DK,'terra',11.15); sides(o,S.LAND,10.5,DK,'conc',12,(0,2)); rim(o,c,DK,1.2,'glass',(0,1,2)); rim(o,S.LAND,DK,1.2,'glass',(0,2))
    for a,b in(((-74.3,11.7),(-74.3,110.3)),):
        if o.d>=1: o.wall(a,b,DK,DK+1.2,'glass',12,(1,0,0)); o.wall((a[0]-.3,a[1]),(b[0]-.3,b[1]),DK,DK+1.2,'glass',12,(-1,0,0))
    for k in(0,1): a,b,w=edge([(-96.6,-41.8),(-74.3,-41.8),(-74.3,7),(-96.6,7)],k*2); o.wall(a,b,GND-2,FL,'glass' if k==0 else 'conc',12,(*w,0))                          # solid below the concourse
    if o.d>=2:
        for y in np.arange(-15,105,14.5):
            for s in(-93.5,-77.4): o.box(s-.08,s+.08,y-.08,y+.08,DK,DK+4.6,'metal',skip='-z'); o.box(s-.5,s+.5,y-.18,y+.18,DK+4.5,DK+4.65,'white')
            o.box(-86.6,-84.4,y+3,y+5,DK,DK+.6,'brown')
    if o.d>=1:                                                                                                                       # sail above the stairs, and the name of the exit
        t=[(-97,-24,DK+4.5),(-73.8,-22,DK+6.5),(-84.5,-41,DK+3.6)]; o.face(t,'white',UP,[(0,0),(1,0),(.5,1)]); o.face([(a,b,z-.08) for a,b,z in t],'white',DN,[(0,0),(1,0),(.5,1)]); [o.box(s-.2,s+.2,y-.2,y+.2,DK,z,'metal',skip='+z-z') for s,y,z in t]
        for w in(1,-1): y=-20+w*.06; o.face([(-90,y,DK+4.6),(-81,y,DK+4.6),(-81,y,DK+3.5),(-90,y,DK+3.5)],'plate',(0,w,0),[(0,0),(1,0),(1,1),(0,1)] if w<0 else [(1,0),(0,0),(0,1),(1,1)])
        [o.box(s-.15,s+.15,-20.15,-19.85,DK,DK+4.8,'metal') for s in(-90.2,-80.8)]
def plaza(o):
    """deck one storey above the square, with stairs up to Panda bridge"""
    z=GND+6.4; c=[(-156,-41.8),(-96.6,-41.8),(-96.6,-22.1),(-156,-22.1)]; flat(o,c,z,'terra',11); flat(o,c,z-1,'soffit',14,DN); sides(o,c,z-1,z,'conc',25); rim(o,c,z,1.1,'white',(1,2,3))
    for s in np.arange(-152,-98,10.5): [o.box(s-.5,s+.5,y-.5,y+.5,GND-1,z-1,'conc',skip='+z-z') for y in(-39,-25)]
    a,b=-118.,-96.7; n=(1,2,18,36)[o.d]
    if o.d<2: o.patch([(a,-37,z),(b,-37,DK),(b,-26,DK),(a,-26,z)],'terra',(-.4,0,1),2,1)
    else:
        u=np.linspace(0,1,n+1)
        for i in range(n): s0,s1=a+(b-a)*u[i],a+(b-a)*u[i+1]; h=z+(DK-z)*u[i+1]; o.patch([(s0,-37,h),(s1,-37,h),(s1,-26,h),(s0,-26,h)],'grey',UP); o.face([(s0,-37,h),(s0,-26,h),(s0,-26,z+(DK-z)*u[i]),(s0,-37,z+(DK-z)*u[i])],'conc',(-1,0,0),[(0,0),(.9,0),(.9,.05),(0,.05)])
    for y,w in((-37,-1),(-26,1)):
        for v in(w,-w): o.face([(a,y+v*.1,z+1),(b,y+v*.1,DK+1),(b,y+v*.1,z),(a,y+v*.1,z)],'conc',(0,v,0))
    if o.d>=1:
        t=[(-131,-24.5,z+5.),(-114,-22.5,z+9.5),(-131,-38.5,z+7.5)]; o.face(t,'white',UP,[(0,0),(1,0),(0,1)]); o.face([(a,b,z-.08) for a,b,z in t],'white',DN,[(0,0),(1,0),(0,1)]); [o.box(s-.2,s+.2,y-.2,y+.2,z,h,'metal',skip='+z-z') for s,y,h in t]
# ---------------------------------------------------------------- above the tracks
def house(o):
    c=S.HOUSE; sides(o,c,GND-2,DK,'glass',13,(1,3)); flat(o,c,DK,'terra',12); q=[(-74.3,-41.8),(-45.6,-41.8),(-45.6,-9.5),(-68,-9.5),(-74.3,-25)]; H=DK+5; sides(o,q,DK,H,'glass',12); flat(o,q,H,'roofb',16); rim(o,q,H,.8); flat(o,c,FL,'soffit',14,DN)
    if o.d>=1:
        flat(o,[(-64,-40),(-47,-40),(-47,-25),(-64,-25)],H+.1,'hvac',15); hut(o,-56,-47,-34,-27,H,H+2.6,'louver','hvac')
        for s in(-74,-67,-60.6,-54): o.box(s-.15,s+.15,-8,11,DK+3,DK+3.25,'white',skip='')
        for y in(-8,-1.5,4.8,11): o.box(-74,-54,y-.15,y+.15,DK+3,DK+3.25,'white',skip=''); [o.box(s-.15,s+.15,y-.15,y+.15,DK,DK+3,'white',skip='+z-z') for s in(-74,-67,-60.6,-54)]
def road(o):
    """way from the park to the car park, parked cars on both sides"""
    c=S.ROAD; over(o,c,DK,'conc',12,'grey',25,rimmed=False); rim(o,c,DK,1.2,'conc',(0,))
    if o.d>=1:
        for s0,s1 in((-48.6,-41),(-32.,-24.5)): o.patch([(s0,36,DK+.05),(s0,76,DK+.05),(s1,76,DK+.05),(s1,36,DK+.05)],'north',UP) 
    P=np.array(S.RAMP,float); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]*3.5; z=np.linspace(DK,DK-.9,len(P))
    for i in range(len(P)-1):
        f=lambda k,w,dz:(*(P[k]+l[k]*w),z[k]+dz); o.face([f(i,-1,0),f(i+1,-1,0),f(i+1,1,0),f(i,1,0)],'grey',UP); o.face([f(i,-1,-1),f(i+1,-1,-1),f(i+1,1,-1),f(i,1,-1)],'conc',DN)
        for w in(1,-1): o.face([f(i,w,1),f(i+1,w,1),f(i+1,w,-1),f(i,w,-1)],'conc',(*(l[i]*w),0),[(0,0),(1,0),(1,.2),(0,.2)]); o.face([f(i,w*.95,1),f(i+1,w*.95,1),f(i+1,w*.95,0),f(i,w*.95,0)],'conc',(*(-l[i]*w),0),[(0,0),(1,0),(1,.1),(0,.1)])
def parking(o):
    """car park on the roof above the ground level platforms"""
    c=S.PARK; flat(o,c,DK,'grey',25); flat(o,c,FL,'soffit',14,DN); UY.columns(o,c,JU+PH,FL); rim(o,c,DK,1.2,'conc',(1,3)); o.wall((-45.6,-41.8),(66.6,-41.8),GND-2,DK,'ribbon',25,(0,-1,0)); o.wall((-45.6,33.3),(66.6,33.3),FL,DK,'conc',12,(0,1,0)); o.wall((66.6,-41.8),(66.6,6.6),GND-2,DK,'conc',12,(1,0,0),(0,.8))
    o.face([(66.7,6,10.8),(66.7,-15,10.8),(66.7,-15,GND),(66.7,6,GND)],'black',(1,0,0))                                         # the ground level tracks run in here
    o.wall((-45.6,6.8),(88,6.8),GND-2,FL,'conc',12,(0,1,0))                                                                       # nothing to see below the elevated tracks
    for y0,y1 in((-37.5,-22.5),(-16.5,-1.5),(2.5,17.5),(18.,33.)): o.patch([(-31,y0,DK+.06),(45,y0,DK+.06),(45,y1,DK+.06),(-31,y1,DK+.06)],'north',UP,2,1)
    hut(o,-8,46,-33,-23.5,DK,DK+4,'ribbon')
    for s,t in((-20,'grey'),(-9,'roofw'),(1,'roofw'),(11,'roofw'),(21,'grey'),(31,'roofw')): hut(o,s-3.3,s+3.3,7.2,13.4,DK,DK+3.2,'white',t)
def hall_n(o):
    """light blue halls at the northern end"""
    H=DK+5; a=[(47,-11.5),(66.6,-11.5),(66.6,7),(47,7)]; sides(o,a,DK,H-1,'louver',12); flat(o,a,H-1,'roofb',14); rim(o,a,H-1,.6)
    b=[(46.5,7),(88.1,7),(88.1,50.6),(53.8,50.6),(53.8,33.3),(46.5,33.3)]; sides(o,b,FL,H,'glass',13); flat(o,b,H,'roofb',16); flat(o,b,FL,'soffit',14,DN); rim(o,b,H,.6); UY.columns(o,[(67,7),(88,7),(88,50),(54,50),(54,34),(67,34)],JU+PH,FL)
    over(o,S.NORTH2,H-.6,'glass',13,'roofb',13); d=[(72,-17.6),(88.1,-17.6),(88.1,7),(72,7)]; sides(o,d,10.6,13.4,'glass',13); flat(o,d,13.4,'roofg',12); flat(o,d,10.6,'soffit',14,DN)
    if o.d>=1:
        for y in(17,27,37): [o.box(s,s+9,y-.5,y+.5,H,H+.8,'glass') for s in(60,72)]
        for y0,y1 in((56,61),(68,73),(81,86)): o.box(58.5,61.5,y0,y1,H-.6,H+.3,'glass')
        o.face([(88.25,20,H-.4),(88.25,36,H-.4),(88.25,36,H-2.4),(88.25,20,H-2.4)],'sign',(1,0,0),[(0,0),(1,0),(1,1),(0,1)])
def park_gate(o):
    """Park exit: the building beside the museums"""
    c=S.GATE; over(o,c,DK+5.2,'glass',15,'roofw',20); o.wall((6.2,115),(66.3,112.6),10.5,FL,'conc',15,(0,1,0)); a=[(8,87.5),(53.6,87.5),(53.6,93),(8,93)]; over(o,a,DK+1.5,'ribbon',23,'roofb',12,rimmed=False)
    if o.d>=1:
        hut(o,55,65,97,108,DK+5.2,DK+7,'louver','hvac'); y=115.1; o.face([(20,y-.5,DK+4.6),(44,y-1.4,DK+4.6),(44,y-1.4,DK+1.8),(20,y-.5,DK+1.8)],'sign',(0,1,0),[(1,0),(0,0),(0,1),(1,1)])
        q=[(8,114.9),(66,112.6),(66,116.6),(8,118.9)]; sides(o,q,DK+.8,DK+1.2,'white',30); flat(o,q,DK+1.2,'white',60); flat(o,q,DK+.8,'soffit',20,DN)
def west(o):
    c=S.WEST; over(o,c,DK+4.5,'ribbon',21,'brown',60); o.wall((-55,115.3),(-12.7,115.3),10.5,FL,'conc',15,(0,1,0)); a=[(-24,89.3),(-2,89.3),(-2,100.4),(-24,100.4)]; over(o,a,DK+2.2,'louver',11,'roofb',11,rimmed=False)
    if o.d>=1: flat(o,[(-22,101.5),(-13.5,101.5),(-13.5,111),(-22,111)],DK+4.6,'green',10)
def long(o):
    """low buildings between tracks and street"""
    H=GND+9.5; a=[(95,-42),(207,-42),(207,-27.4),(95,-27.4)]; sides(o,a,GND-1.5,H,'ribbon',25); flat(o,a,H,'roofw',15); b=[(66.7,-42),(95,-42),(95,-27.4),(66.7,-27.4)]; sides(o,b,GND-1.5,H+2,'glass',14); flat(o,b,H+2,'hvac',14); rim(o,b,H+2)
    c=[(207,-42),(234.6,-42),(234.6,-27.4),(207,-27.4)]; sides(o,c,GND-1.5,H-2,'ribbon',25); flat(o,c,H-2,'grey',20); rim(o,c,H-2); d=[(66.7,-27.4),(105.7,-27.4),(105.7,-17.7),(66.7,-17.7)]; sides(o,d,GND-1.5,H+1,'ribbon',20); flat(o,d,H+1,'roofg',12)
    if o.d>=1:
        hut(o,96,125,-36,-28,H,H+2.4,'louver'); hut(o,185,196,-40,-35,H,H+2,'louver','hvac'); hut(o,219,229,-38,-31,H-2,H+1)
        q=[(70,-46),(92,-46),(92,-42),(70,-42)]; sides(o,q,GND+4,GND+4.5,'white',22); flat(o,q,GND+4.5,'white',40); flat(o,q,GND+4,'soffit',20,DN); o.face([(74,-42.1,H+1.4),(90,-42.1,H+1.4),(90,-42.1,H-.6),(74,-42.1,H-.6)],'sign',(0,-1,0),[(0,0),(1,0),(1,1),(0,1)])
U=dict(Upper_1=lambda o:upper(o,-260,-97),Upper_2=lambda o:upper(o,-97,53),Upper_3=lambda o:upper(o,53,170),Upper_4=lambda o:upper(o,170,285),Platforms_S=lambda o:UY.platforms(o,-262,-97,JU,PH),Platforms_M=lambda o:UY.platforms(o,-97,88,JU,PH),Platforms_N=lambda o:UY.platforms(o,88,285,JU,PH))
FN=dict(**U,Lower=lower,Platforms_L=lambda o:LY.platforms(o,88,285,JL,PH),Front=front,Concourse=concourse,Panda=panda,Plaza=plaza,House=house,Road=road,Parking=parking,Hall_N=hall_n,Park_Gate=park_gate,West=west,Long=long)
assert set(FN)==set(S.PART)
mesh=lambda n,d:(Fall if n in U else Mesh)(S.PLAN,S.PART[n],d)
def job(n):
    def f(d): o=mesh(n,d); FN[n](o); return o.m
    I.write=lambda path,*a:write(path,*a,'UEN','Upper|Lower'); I.export('TKD_Ueno_'+n,f,[24,6,1.8,.3],out=OUT)
def check():
    """nothing may stand in the way of the trains: 1.1 m to both sides, 0.3 to 4.5 m above the rail"""
    bad=0
    for T,z,fall in((S.UPT,JU,1),(S.LOT,JL,0)):
        t=shapely.union_all([shapely.LineString(S.W(*np.array(shapely.segmentize(a,10).coords).T)) for a in T])
        for n,f in FN.items():
            o=mesh(n,3); f(o); p,_,_,i=o.m.done(); q=np.asarray(p)[np.asarray(i).reshape(-1,3)]; s=S.PLAN.P((q.mean(1)+o.o)[:,:2])[:,0] if fall else 0; zz=z+(S.DROP(s) if fall else 0); k=(q[:,:,2].max(1)+o.o[2]>zz+.3)&(q[:,:,2].min(1)+o.o[2]<zz+4.5); q=q[k][:,:,:2]+o.o[:2]
            for g in q:
                h=shapely.MultiPoint(g).convex_hull
                if h.distance(t)<1.08: bad+=1; bad<40 and print('IN THE WAY',n,S.PLAN.P(g).round(1).tolist(),round(h.distance(t),2))
    assert not bad,bad
if __name__=='__main__':
    import multiprocessing as M
    os.makedirs(OUT,exist_ok=True)
    with M.get_context('fork' if 'fork' in M.get_all_start_methods() else 'spawn').Pool(min(8,os.cpu_count())) as P: P.map(job,FN,1)
    print(sum(os.path.exists(f'{OUT}/TKD_Ueno_{n}.xml') for n in FN),'models'); check()
