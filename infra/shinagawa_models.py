"""Models of Shinagawa station with four LODs.   usage: shinagawa_models.py OUT   (positions and plan coordinates: shinagawa.py, textures: shinagawa_tex.py)"""
import sys,os,json,numpy as np,shapely
import imodels as I, shinagawa as S
from station import Mesh,Yard,lin,bil,write,always,W0
from shapely.ops import linemerge
OUT=sys.argv[1]; Z,GND,JR=S.Z,S.GND,S.JR; PH=1.10                                # platforms of the conventional lines are 1.10 m high
D=json.load(open(S.HERE+'/data/shinagawa.json',encoding='utf-8'))
J=lambda *p:[(6700+.28*a,(45-.28*b)*.9934) for a,b in p]                                 # positions read from the aerial picture that was laid along the line, .28 m per pixel
# ---------------------------------------------------------------- plan of the conventional lines
def plan(g): return S.P(S.G2T(np.array(g)))
FIELD=shapely.Polygon([(6692,-13),(6692,-155),(6800,-167),(6930,-167),(7000,-148),(7100,-125),(7200,-90.5),(7290,-58),(7290,-8.2),(7090,-7.4),(7068,-9.4),(7055,-11.2)])
def lines(k,reg):
    g=linemerge([shapely.LineString(plan(a)) for a in D[k] if len(a)>1]).intersection(reg); g=[a for a in getattr(g,'geoms',[g]) if a.geom_type=='LineString' and a.length>4]; return [a.simplify(.04) for a in g]
KK=shapely.Polygon([(6762,-222),(6762,-189),(6850,-187),(6905,-166),(6990,-150),(7110,-150),(7238,-120),(7238,-160),(7100,-200),(6900,-195)])
JRT,KKT=lines('jr',FIELD),lines('keikyu',KK)
PF=[]
for x in D['platforms']:
    g=shapely.Polygon(plan(x['p'])).buffer(0); s=g.centroid.x
    if not 6700<s<7250: continue
    kk=g.centroid.y<-145 and x['ref'] in('1','2;3'); PF.append((x['ref'],kk,g))
JRY=Yard(JRT,[(r,g) for r,k,g in PF if not k],limit=lambda s:-10.6 if s<7055 else -8.); KKY=Yard(KKT,[(r,g) for r,k,g in PF if k],limit=JRY.limit,roof='grey'); on_platform=JRY.on_platform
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
    I.closed(m,a,b,c['a'][1],-1,d); I.closed(m,a,b,c['b'][0],1,d)                          # no trains at 22 and 23; the gates where trains stop are pieces of their own (place.py, gates.py)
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
JRY.lay(FIELD)
HA,HB=J((808,485),(905,462),(945,695),(858,712)),J((912,460),(1155,410),(1190,630),(965,692)); HC=J((1156,385),(1385,340),(1418,590),(1181,632)); JRY.cover=[shapely.Polygon(a) for a in(HA,HB,HC)]; columns=lambda o,c,z1:JRY.columns(o,c,JR+PH,z1)
def field(o,s0,s1):
    JRY.field(o,s0,s1,JR,GND,-168,-6); JRY.ribbon(o,s0,s1,JR)
    if o.d>=1: JRY.gantries(o,[s for s in np.arange(6705,7290,45.) if s0<=s<s1 and not 6915<s<7105],JR,GND,lambda s:-9.5 if s<7070 else -6.6)
# ---------------------------------------------------------------- halls over the platforms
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
        y=KKY.cross(min(max(s,a+.5),b-.5)); E.append((min(y)-2.3,max(y)+2.3))
        for _,_,e in KKY.P:
            if len(e) and e[0,0]-3<s<e[-1,0]+3: E[-1]=(min(E[-1][0],np.interp(s,e[:,0],e[:,1])-.3),max(E[-1][1],np.interp(s,e[:,0],e[:,2])+.3))
    E=np.array(E); z=KZ-.24+ramp(ss); o.strip(ss,E[:,0],z,E[:,1],z,'conc',(0,0,1),(.2,.8))
    for i in range(len(ss)-1):                                                         # arches towards the street beside the station
        if 7000<ss[i]<7125: o.strip(ss[i:i+2],E[i:i+2,0]-.12,z[i:i+2]+.9,E[i:i+2,0]-.12,GND,'arcade',(0,-1,0),ur=(0,.5) if o.d>=1 else (0,1))
    for y,w in((E[:,0],-1),(E[:,1],1)): o.strip(ss,y,z+1.2,y,GND-1.5,'conc',(0,w,0)); o.strip(ss,y-w*.2,z+1.2,y-w*.2,z,'conc',(0,-w,0),(0,.2)); o.strip(ss,y,z+1.2,y-w*.2,z+1.2,'grey',(0,0,1))
    for s,w,i in((a,-1,0),(b,1,-1)): o.wall((s,E[i,0]),(s,E[i,1]),GND-1.5,z[i],'conc',12,(w,0,0))
    KKY.ribbon(o,a,b,KZ,h=ramp); KKY.platforms(o,6990,b,KZ,PH,ramp)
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
 Platforms_N=lambda o:JRY.platforms(o,6692,6925,JR,PH),Platforms_M=lambda o:JRY.platforms(o,6925,7050,JR,PH),Platforms_S=lambda o:JRY.platforms(o,7050,7290,JR,PH),Concourse=concourse,East=east,South=south,Passages=passages,Offices=offices,Keikyu=keikyu,Keikyu_Hall=keikyu_hall,Takanawa=takanawa)
def one(j):
    if j[0]=='line': I.write=always if 'Station' in j[1] or 'Sign' in j[1] else W0; n,f=j[1],LINEPARTS[j[1]]; I.export(n,f,[40,15,5,.5] if 'Throat' not in n else [34,12,3.5,.5])
    else:
        I.write=lambda *a:write(*a,'SGW','Field'); n='TKD_Shinagawa_'+j[1]
        def f(d): o=Mesh(S.PLAN,S.PART[j[1]],d); FN[j[1]](o); return o.m
        I.export(n,f,[24,6,1.8,.3])
    return I.REP[-4:]
LINEPARTS={'TKD_Station_Shinagawa':station,'TKD_Sign_Shinagawa':sign,**{f'TKD_Throat_Shinagawa_{n}{k}':(lambda d,s=s,k=k:throat(s,k,d)) for n,s in(('N',-1),('S',1)) for k in range(S.NT)}}
if __name__=='__main__':
    import multiprocessing as mp
    os.makedirs(OUT,exist_ok=True); only=sys.argv[2:]; jobs=[('line',n) for n in LINEPARTS]+[('part',n) for n in S.PART]; jobs=[j for j in jobs if not only or any(k in j[1] for k in only)]
    with mp.get_context('fork' if 'fork' in mp.get_all_start_methods() else 'spawn').Pool(min(4,os.cpu_count())) as p:
        for r in p.imap(one,jobs,chunksize=1): print(r[0][0],'vertices',[x[2] for x in r],'minSize',[x[4] for x in r],flush=True)
