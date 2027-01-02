"""Models of Omiya station ->  python omiya_models.py OUT   (26 models TKD_Omiya_*). Places and heights: omiya.py, textures: omiya_tex.py"""
import sys,os,numpy as np,shapely
import imodels as I, omiya as S
sys.path.insert(0,'..'); from station import Mesh,Yard,lin,bil,write,daylight,lights
OUT=sys.argv[1]; GND,JR,Z,TOP,PH=S.GND,S.JR,S.Z,S.TOP,I.PH; WE,EE=S.WE,S.EE; CE=Z+7.2; UP=(0,0,1); DN=(0,0,-1)      # CE: ceiling above the Shinkansen
SY=Yard(S.SHIN,S.SPF,yr=(-200,60),cover=[S.HALL],gap=1.87,snap=1.3); JY=Yard(S.JRT,S.JPF,yr=(-170,-25),cover=S.OVER); JY.lay(S.FIELD); FL=JR+6.9                # underside of the buildings above the conventional lines
FAR=(60,30,12.5,12.5)
def bands(o,ss,lo,hi,z,tile,out,w): # level area between two curves, tiles about w wide
    n=max(1,int(round(np.mean(hi-lo)/w)))
    for k in range(n): o.strip(ss,lo+(hi-lo)*k/n,z,lo+(hi-lo)*(k+1)/n,z,tile,out)
PAINT=('white','white','white','metal','metal','black','black','grey','blue','brown')
def car(o,s,y,w,z,kind,c):
    """parked car, nose towards w along y; kind 0 saloon, 1 small van, 2 van"""
    L,B,h,a0,a1,b0,b1,H=((2.2,.86,.84,-1.75,.95,-1.15,.3,1.42),(1.7,.74,.9,-1.66,1.05,-1.55,.6,1.72),(2.3,.88,1.,-2.25,1.45,-2.1,.85,1.85))[kind]; f=lambda v:y+w*v; b=sorted((f(-L),f(L)))
    o.box(s-B,s+B,*b,z+.28,z+(h if o.d else H-.25),c,skip='-z')
    if o.d<1: return
    if o.d>=2:
        for v in(-L*.62,L*.62): q=sorted((f(v-.32),f(v+.32))); o.box(s-B-.02,s+B+.02,*q,z,z+.62,'black',skip='-z+z')
    k=.14; lo=[(s-B+.03,f(a0),z+h),(s+B-.03,f(a0),z+h),(s+B-.03,f(a1),z+h),(s-B+.03,f(a1),z+h)]; up=[(s-B+k,f(b0),z+H),(s+B-k,f(b0),z+H),(s+B-k,f(b1),z+H),(s-B+k,f(b1),z+H)]
    for i,n in enumerate(((0,-w,.3),(1,0,.2),(0,w,.5),(-1,0,.2))): j=(i+1)%4; o.face([up[i],up[j],lo[j],lo[i]],'black',n)      # windows all round
    o.face(up,c,UP)
def cars(o,cell):
    """cars in the painted bays: the tile 'north' has 2 x 16 bays of 2.5 m on 40 m x 15 m"""
    s2=np.array(cell); E,W_=EE(s2),WE(s2); n=max(1,int(round(np.mean(W_-E)/14.6)))
    for k in range(n):
        R=np.random.default_rng([int(s2[0])+1000,k])
        for row,v in((0,2.5),(1,12.35)):
            for j in range(16):
                r=R.random(5); u=(j*2.5+1.25+.05)/40; s=s2[0]+(s2[1]-s2[0])*u; e,g=np.interp(s,s2,E),np.interp(s,s2,W_); y=e+(g-e)*(k+v/15)/n
                if r[0]<.64: car(o,s+(r[3]-.5)*.2,y+(r[4]-.5)*.3,(1 if row else -1)*(1 if r[1]<.3 else -1),TOP,int(np.searchsorted((.5,.82),r[2])),PAINT[int(R.integers(len(PAINT)))])
# ---------------------------------------------------------------- building over the Shinkansen tracks
def hall(o,s0,s1,park):
    """shell: walls, roof with parapet; park: stretch of the car park"""
    ss=lin(s0,s1,25)
    for f,w in((WE,1),(EE,-1)):
        y=f(ss); o.strip(ss,y,TOP,y,Z-2.3,'podium',(0,w,0)); o.strip(ss,y,Z-2.3,y,GND-.5,'ribbon' if w>0 else 'conc',(0,w,0)); o.strip(ss,y,GND-.5,y,GND-2,'conc',(0,w,0),(0,.1)); o.strip(ss,y,TOP+1.1,y,TOP,'white',(0,w,0))
        if o.d>=1: o.strip(ss,y,TOP+1.1,y-w*.4,TOP+1.1,'white',UP); o.strip(ss,y-w*.4,TOP+1.1,y-w*.4,TOP,'white',(0,-w,0))
    a,b=park; s2=lin(a,b,40); bands(o,s2,EE(s2),WE(s2),TOP,'north',UP,14.6)
    if o.d>=2:
        for s in np.arange(a+15,b-10,30.):
            for v in(-15.,0.,15.): o.box(s-.08,s+.08,v-.08,v+.08,TOP,TOP+5.5,'metal',skip='-z'); o.box(s-.15,s+.15,v-.9,v+.9,TOP+5.4,TOP+5.55,'white'); o.face([(s-.14,v-.88,TOP+5.39),(s+.14,v-.88,TOP+5.39),(s+.14,v+.88,TOP+5.39),(s-.14,v+.88,TOP+5.39)],'signs',DN,[(.03,.2),(.15,.2),(.15,.8),(.03,.8)])      # the lit glass: a white part of the sign tile
def end(o,s,w):
    """end of the building: the trains run in below the front"""
    a,b=float(EE(s)),float(WE(s)); o.wall((s,a),(s,b),CE-.5,TOP,'louver',12,(w,0,0)); o.wall((s,a),(s,b),GND-2,Z-.25,'conc',12,(w,0,0),(0,.5))
    for v0,v1 in(((a,16.),(24.,b)) if w>0 else ((a,b),)): o.box(s-.25,s+.25,v0,v1,TOP,TOP+1.1,'white')      # open where the ramp arrives
    if o.d>=1: o.wall((s-w*.5,a),(s-w*.5,b),CE-.5,TOP,'white',60,(-w,0,0))
    e=s+w*.3; m=(a+b)/2; c=(CE-.3,TOP+.8); u=(m-8,m+8) if w<0 else (m+8,m-8)
    o.face([(e,u[0],c[1]),(e,u[1],c[1]),(e,u[1],c[0]),(e,u[0],c[0])],'plate',(w,0,0),[(1,0),(0,0),(0,1),(1,1)])
def west_sign(o,s): y=float(WE(s))+.15; o.face([(s-11,y,TOP+.9),(s+11,y,TOP+.9),(s+11,y,TOP-1.9),(s-11,y,TOP-1.9)],'sign',(0,1,0),[(1,0),(0,0),(0,1),(1,1)])
def hall_s(o):
    a,b=S.S0,-50.; hall(o,a,b,(-158,b)); end(o,a,-1); s=np.array([a,-158.]); o.strip(s,EE(s),TOP,WE(s),TOP,'hvac',UP); c=[(a+.5,-27.5),(-158,-27.5),(-158,20),(a+.5,19)]
    o.prism(c,TOP,TOP+3.2,'louver',13,'hvac',(1,3)) if o.d>=1 else None                   # machines behind a screen
    for v in(-17,0): o.box(a-4,a+5,v-2,v+2,TOP+1.2,TOP+3.6,'white') if o.d>=1 else None
def hall_c(o):
    hall(o,-50,72,(-50,72)); west_sign(o,10)
    c=[(-23,-28),(58,-29),(58,-13),(-23,-13)]; o.prism(c,TOP,TOP+8,'louver',20,'grey',(3,1))                      # upper storeys of the shopping building reach over the hall
    if o.d>=1: o.box(5,62,-13,-9,TOP,TOP+3.2,'glass',top='terra')
def hall_n(o):
    hall(o,72,S.S1,(72,153)); end(o,S.S1,1); s=np.array([153.,S.S1]); bands(o,s,EE(s),WE(s),TOP+.05,'roofw',UP,29)
    if o.d>=1:
        o.box(162,182,-24,-14,TOP,TOP+3,'white'); o.box(162,168,21,float(WE(165))-.5,TOP,TOP+4,'white'); o.box(173,192,5,16,TOP,TOP+2.6,'louver',top='hvac')
def inside(o,s0,s1,p0,p1):
    """what the train sees: floor, walls, ceiling with lamps, columns; the lamps burn by day too"""
    ss=lin(s0,s1,FAR[o.d]); a,b=EE(ss),WE(ss)
    bands(o,ss,a,b,Z-.24,'conc',UP,12); bands(o,ss,a,b,CE,'soffit',DN,9.5)
    for y,w in((b-.35,-1),(a+.35,1)): o.strip(ss,y,CE,y,Z-.25,'louver',(0,w,0))
    SY.ribbon(o,s0,s1,Z); SY.platforms(o,p0,p1,Z,PH)
    for _,g,e in SY.P:
        for s in np.arange(s0+6.25,s1,12.5):
            if not e[0,0]<s<e[-1,0]: continue
            y0,y1=np.interp(s,e[:,0],e[:,1]),np.interp(s,e[:,0],e[:,2]); m=(y0+y1)/2
            if o.d>=1:
                for v in(y0+(y1-y0)*.3,y0+(y1-y0)*.7): o.box(s-.4,s+.4,v-.4,v+.4,Z+PH,CE,'white',skip='+z-z')
            if o.d>=2:
                k=int(round((s+180)/12.5))
                if k%3==0:
                    for q in(1,-1): x=s+5+q*.06; p=[(x,m-2,Z+4.6),(x,m+2,Z+4.6),(x,m+2,Z+3.9),(x,m-2,Z+3.9)]; o.face(p,'signs',(q,0,0),[(0,0),(1,0),(1,1),(0,1)] if q>0 else [(1,0),(0,0),(0,1),(1,1)])
                elif k%3==1 and y1-y0>8:                                                 # waiting rooms: a wall up to the knee, panes, a white edge
                    o.box(s+2,s+10,m-1.3,m+1.3,Z+PH,Z+PH+.7,'grey',skip='+z-z'); o.box(s+2,s+10,m-1.3,m+1.3,Z+PH+2.3,Z+PH+2.7,'white',skip=''); t=np.array([s+2,s+10]); z0,z1=Z+PH+.7,Z+PH+2.3
                    for q in(1,-1): o.strip(t,m+q*1.3,z1,m+q*1.3,z0,'glass',(0,q,0),(.127,.247),(.13,.87)); x=s+6+q*4; o.face([(x,m-1.3,z1),(x,m+1.3,z1),(x,m+1.3,z0),(x,m-1.3,z0)],'glass',(q,0,0),[(.25,.127),(.5,.127),(.5,.247),(.25,.247)])
                else: o.box(s+4,s+5,m-.9,m+.9,Z+PH,Z+PH+1.9,'blue')
# ---------------------------------------------------------------- viaduct in front of and behind the building
def deck(o,s0,s1):
    ss=lin(s0,s1,FAR[o.d]); a,b=S.DE(ss),S.DW(ss); bands(o,ss,a,b,Z-.24,'conc',UP,14); bands(o,ss,a,b,Z-2.1,'grey',DN,1e9)
    for y,w in((b,1),(a,-1)):
        o.strip(ss,y,Z+1.3,y,Z-2.1,'conc',(0,w,0),(0,.3))
        if o.d>=1: o.strip(ss,y-w*.25,Z+1.3,y-w*.25,Z-.25,'conc',(0,-w,0),(0,.15)); o.strip(ss,y,Z+1.3,y-w*.25,Z+1.3,'grey',UP)
    for s in np.arange(np.ceil(s0/12.5)*12.5+3,s1,12.5 if o.d>=2 else 25):                 # frames of columns and a beam
        y0,y1=float(S.DE(s))+1.2,float(S.DW(s))-1.2; n=max(1,int(round((y1-y0)/11)))
        for v in np.linspace(y0,y1,n+1): o.box(s-.55,s+.55,v-.55,v+.55,GND-1.5,Z-2.1,'conc',skip='+z-z')
        if o.d>=2: o.box(s-.5,s+.5,y0,y1,Z-3.2,Z-2.05,'conc',skip='+z')
    SY.ribbon(o,s0,s1,Z)
    if o.d>=1: SY.gantries(o,[s for s in np.arange(-820,480,40.) if s0<=s<s1 and not -185<s<255],Z,Z-.25,lambda s:float(S.DW(s))-.5)
    for s,w in((S.DS[0],-1),(S.DS[-1],1)):
        if s in(s0,s1): o.wall((s,float(S.DE(s))),(s,float(S.DW(s))),GND-1.5,Z-.24,'conc',12,(w,0,0),(0,.5))
def deck_n0(o): deck(o,S.S1,290); SY.platforms(o,S.S1,290,Z,PH)
# ---------------------------------------------------------------- conventional lines
def field(o,s0,s1):
    JY.field(o,s0,s1,JR,GND,-170,-25); JY.ribbon(o,s0,s1,JR)
    if o.d>=1: JY.gantries(o,[s for s in(-310,-265,-220,-175,-130,-95,95,130,165,210,255,290) if s0<=s<s1],JR,GND,lambda s:-84. if s>200 else float(EE(s) if s>S.S0 else S.DE(s))-.4)
cols=lambda o,c,z:JY.columns(o,c,JR+PH,z)
def over(o,c,z,tile,panel,roof,rn,n=(4,6),skip=()):
    """building above the tracks on columns that stand on the platforms"""
    o.prism(c,FL,z,tile,panel,roof,rn,skip=skip); o.patch([(*p,FL) for p in c],'soffit',DN,*(n if o.d>=1 else (1,1))); cols(o,c,FL)
    if o.d>=1:
        for k in range(4): a,b=c[k],c[(k+1)%4]; g=np.array([a[1]-b[1],b[0]-a[0]],float); g=g if g@(np.mean([a,b],0)-np.mean(c,0))>0 else -g; o.wall(a,b,z,z+1.1,'white',60,(*g/np.hypot(*g),0)); o.wall(a,b,z,z+1.1,'white',60,(*-g/np.hypot(*g),0))
def block(o):
    """shopping building: machines and roof in the west, sports courts in the middle, garden in the east"""
    c=[(-35,-28.8),(58,-29.5),(46,-127),(-35,-127)]; c[1]=(46,-29.5); h=31.; over(o,c,h,'glass',13,'grey',(2,3)); o.prism([(-23,-29.2),(46,-29.6),(46,-43),(-23,-43)],h,TOP+8,'louver',16,'hvac',(3,1))
    if o.d<1: return
    f=lambda s0,s1,y0,y1,z,t,n=1,m=1:o.patch([(s0,y0,z),(s1,y0,z),(s1,y1,z),(s0,y1,z)],t,UP,n,m)
    f(-12,21,-79,-59.5,h+.1,'arcade'); o.patch([(23,-49,h+.1),(43,-49,h+.1),(43,-77,h+.1),(23,-77,h+.1)],'arcade',UP); o.patch([(24,-79,h+.1),(43,-79,h+.1),(43,-113,h+.1),(24,-113,h+.1)],'arcade',UP); f(-31,5,-124,-103,h+.1,'terra',2,1); f(-22,-13,-102,-84,h+.1,'terra')
    o.prism([(-34,-45),(-14,-45),(-14,-79),(-34,-79)],h,h+5,'louver',12,'roofw',(1,2)); o.prism([(-34.5,-79),(-26,-79),(-26,-101),(-34.5,-101)],h,h+5,'louver',12,'roofw'); o.prism([(4,-90),(12,-90),(12,-121),(4,-121)],h,h+2.5,'glass',12,'tube'); o.box(21,35,-122,-117,h,h+3,'white')
    if o.d>=2:                                                                        # cages of the courts
        for s0,s1,y0,y1 in((-12,21,-79,-59.5),(23,43,-77,-49),(24,43,-113,-79)):
            for s in lin(s0,s1,6.5):
                for y in(y0,y1): o.box(s-.07,s+.07,y-.07,y+.07,h,h+5,'metal',skip='-z')
            for y in lin(y0,y1,6.5)[1:-1]:
                for s in(s0,s1): o.box(s-.07,s+.07,y-.07,y+.07,h,h+5,'metal',skip='-z')
            for y in(y0,y1): o.box(s0,s1,y-.06,y+.06,h+4.9,h+5.02,'metal',skip='-s+s')
            for s in(s0,s1): o.box(s-.06,s+.06,y0,y1,h+4.9,h+5.02,'metal',skip='-y+y')
def conc_s(o):
    c=[(-81,-28.6),(-35,-28.8),(-35,-125),(-81,-125)]; h=28.5; over(o,c,h,'louver',14,'roofg',(1,7),skip=(1,))
    if o.d>=1:
        o.patch([(-79,-34,h+.1),(-37,-34,h+.1),(-37,-81,h+.1),(-79,-81,h+.1)],'hvac',UP,2,3); o.box(-76,-64,-46,-38,h,h+3,'white'); o.box(-56,-38,-76,-62,h,h+2,'white',top='roofw'); o.box(-81.8,-77,-124,-60,h,h+1.6,'white',top='roofw')
def conc_n(o):
    c=[(46,-29.6),(68,-29.6),(66,-128),(46,-128)]; over(o,c,25.5,'glass',10,'grey',(1,4),(1,6),skip=(3,))
    if o.d>=1: o.patch([(52,-88,25.6),(64,-88,25.6),(64,-127,25.6),(52,-127,25.6)],'roofw',UP,1,1); o.box(48,55,-83,-64,25.5,29,'white',top='roofw'); o.box(47,57,-60,-52,25.5,28,'louver',top='hvac')
def east(o):
    """roof over platforms 1 and 2 with the east entrance, and the passage to the department store"""
    c=[(-48,-133),(33,-133),(33,-157.5),(-48,-157.5)]; h=23.5; over(o,c,h,'glass',12,'roofw',(3,1),(4,2)); o.wall((-48,-157.5),(33,-157.5),GND-1,FL,'ribbon',25,(0,-1,0)); l=[(33,-128),(74,-128),(74,-152),(33,-152)]; over(o,l,24.5,'glass',12,'roofw',(2,1),(2,2),skip=(3,))
    y=-157.9; o.face([(-20,y,h+.9),(4,y,h+.9),(4,y,h-2.1),(-20,y,h-2.1)],'sign',(0,-1,0),[(0,0),(1,0),(1,1),(0,1)])
    if o.d>=1: [o.box(s-.8,s+.8,-157,-133.5,h,h+1,'white') for s in(-37,13)]; o.box(-46,31,-161,-157.5,GND+4.3,GND+4.7,'white',skip='')
def lumine(o):
    c=[(31,-152.2),(106,-153.7),(106,-178),(31,-177)]; h=GND+27; o.prism(c,GND-1.5,h,'taka',26,'grey',(3,1)) 
    if o.d>=1: o.patch([(*bil(c,u,v),h+.12) for u,v in((.05,.15),(.95,.15),(.95,.85),(.05,.85))],'hvac',UP,3,1); o.prism([bil(c,u,v) for u,v in((.25,.25),(.45,.25),(.45,.7),(.25,.7))],h,h+4,'louver',12,'grey')
def ramp(o):
    """way up to the car park: over the office building and round a loop, two and a quarter turns"""
    a=[(194,20),(206,27.5),(222,37),(240,44.5),(256,47.5)]; loop=[(288,47.5),(297,44),(299,38),(296,32),(288,29),(266,29),(257,32),(254,38),(257,44),(266,47.5)]; p=shapely.LineString(a+loop+loop+loop[:1]); n=int(p.length/(20,10,5,2.5)[o.d]); u=np.linspace(0,p.length,n+1); P=np.array([p.interpolate(x).coords[0] for x in u])
    z=np.interp(u,[0,12,p.length-4,p.length],[TOP,TOP,GND+.1,GND+.1]); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]*3.6; f=lambda k,w,dz:(*(P[k]+l[k]*w),z[k]+dz)
    for i in range(n):
        q=lambda w0,d0,w1,d1,tile,out,v=(0,1):o.face([f(i,w0,d0),f(i+1,w0,d0),f(i+1,w1,d1),f(i,w1,d1)],tile,out,[(0,v[0]),(.3,v[0]),(.3,v[1]),(0,v[1])]); q(-1,0,1,0,'grey',UP); q(-1,-.9,1,-.9,'conc',DN)
        for w in(1,-1): g=(*(l[i]*w),0); q(w,1.1,w,-.9,'conc',g,(0,.2)); q(w*.94,1.1,w*.94,0,'conc',(*(-l[i]*w),0),(0,.1)); q(w*.94,1.1,w,1.1,'white',UP)
    if o.d>=1:
        k0=int(np.argmax(P[:,0]>252))
        for k in np.linspace(k0,int(n*.63),9).astype(int): x,y=P[k]; o.box(x-.45,x+.45,y-.45,y+.45,GND-1,z[k]-.9,'conc',skip='+z-z')
    c=[(213,27),(250,26),(250,50.5),(216,52.5)]; h=GND+14; o.prism(c,GND-1.5,h,'office',25,'roofw',(1,1),vr=(0,.6))
    if o.d>=1: o.patch([(232,28,h+.1),(249,28,h+.1),(249,37,h+.1),(232,37,h+.1)],'hvac',UP)
PARK=S.PARK; INSIDE=dict(Inside_S=lambda o:inside(o,S.S0,-50,-180,-50),Inside_C=lambda o:inside(o,-50,72,-50,72),Inside_N=lambda o:inside(o,72,S.S1,72,S.S1))
FN=dict(**{f'Cars_{k}':lambda o,c=c:cars(o,c) for k,c in enumerate(S.CELLS)},Hall_S=hall_s,Hall_C=hall_c,Hall_N=hall_n,**INSIDE,**{f'Deck_S{k}':lambda o,k=k:deck(o,max(-279-108*k,S.DS[0]),-171-108*k) for k in range(7)},Deck_N0=deck_n0,Deck_N1=lambda o:deck(o,290,385),Deck_N2=lambda o:deck(o,385,S.DS[-1]),
 Field_1=lambda o:field(o,-330,-170),Field_2=lambda o:field(o,-170,-10),Field_3=lambda o:field(o,-10,150),Field_4=lambda o:field(o,150,300),
 Platforms_S=lambda o:JY.platforms(o,-170,-60,JR,PH),Platforms_M=lambda o:JY.platforms(o,-60,60,JR,PH),Platforms_N=lambda o:JY.platforms(o,60,303,JR,PH),Block=block,Concourse_S=conc_s,Concourse_N=conc_n,East=east,Lumine=lumine,Ramp=ramp)
assert set(FN)==set(S.PART)
def lamps(n):
    """places (s, y, height) of the street lights inside a model: below the ceiling over the platforms, on the masts of the car park, below the roofs of the conventional platforms"""
    L=[]; span=dict(Inside_S=(S.S0,-50),Inside_C=(-50,72),Inside_N=(72,S.S1),Platforms_S=(-170,-60),Platforms_M=(-60,60),Platforms_N=(60,303)).get(n)
    if n in INSIDE or n.startswith('Platforms_'):
        Y,z,st=(SY,CE-.25,15.) if n in INSIDE else (JY,JR+PH+3.1,25.)
        for k,(_,g,e) in enumerate(Y.P):
            for s in np.arange(np.ceil(span[0]/st)*st+2+k%2*st/2,span[1],st):
                if len(e)>1 and e[0,0]+4<s<e[-1,0]-12: L.append((s,(np.interp(s,e[:,0],e[:,1])+np.interp(s,e[:,0],e[:,2]))/2,z))
    if n in PARK:
        for s in np.arange(PARK[n][0]+15,PARK[n][1]-10,30.): L+=[(s+.4,v,TOP+5.3) for v in(-15.,0.,15.)]
    return L
def job(n):
    def w(path,*a):
        write(path,*a,'OMY','Field|Deck|Ramp|Cars')
        if n in INSIDE: daylight(path)
        P=lamps(n)
        if P and not path.endswith('LOD03'): lights(path,[Mesh(S.PLAN,S.PART[n],3).t([p])[0] for p in P],9000 if n in PARK else 7000)
    def f(d): o=Mesh(S.PLAN,S.PART[n],d); FN[n](o); return o.m
    I.write=w; I.export('TKD_Omiya_'+n,f,[24,6,1.8,.3],out=OUT)
def check():
    """nothing may stand in the way of the trains: 1.7 m to both sides, 0.3 to 4.5 m above the rail; less beside the conventional lines, where no trains run"""
    for T,z,w in((S.SHIN,Z,1.7),(S.JRT,JR,1.1)):
        t=shapely.union_all([shapely.LineString(S.W(*np.array(shapely.segmentize(a,10).coords).T)) for a in T])
        for n,f in FN.items():
            o=Mesh(S.PLAN,S.PART[n],3); f(o); p,_,_,i=o.m.done(); q=np.asarray(p)[np.asarray(i).reshape(-1,3)]; q=q[(q[:,:,2].max(1)+o.o[2]>z+.3)&(q[:,:,2].min(1)+o.o[2]<z+4.5)][:,:,:2]+o.o[:2]
            for g in q:
                h=shapely.MultiPoint(g).convex_hull; assert h.distance(t)>w-.02,(n,S.PLAN.P(g).round(1).tolist(),round(h.distance(t),2))
if __name__=='__main__':
    import multiprocessing as M
    os.makedirs(OUT,exist_ok=True)
    with M.get_context('fork' if 'fork' in M.get_all_start_methods() else 'spawn').Pool(min(8,os.cpu_count())) as P: P.map(job,FN,1)
    check()
    r=sum(len(open(f'{OUT}/TKD_Omiya_{n}.xml').read())>0 for n in FN); print(r,'models')
