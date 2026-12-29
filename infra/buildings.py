"""Station buildings of the Sanyo section. usage: buildings.py OUT   (only the models that came with this section)
Axes as in imodels.py: x along the line away from Tokyo, y left, z up, rail top = 0, origin in the middle of the platforms.
Position and size follow the building outlines in OpenStreetMap where they are mapped (Shin-Kobe, Himeji, Aioi, Okayama), Nishi-Akashi is free. The fronts are simplified, not copies of the real ones."""
import sys,numpy as np
import iatlas as at
FLOOR=4.5
# outlines (x0,x1,y0,y1) that place.py keeps free of the simulator's own buildings
FOOT={'Shin-Kobe':[(-92,92,14,34)],'Nishi-Akashi':[(-42,42,17,33),(-14,14,-26,-17)],'Himeji':[(-14,144,-34,-17),(-32,32,17,31)],'Aioi':[(-42,42,17,33),(-14,14,-26,-17)],
      'Okayama':[(-102,102,18,40),(-42,67,-94,-18),(186,256,28,62)]}
GROUND={'Shin-Kobe':-13.5,'Nishi-Akashi':-9.,'Himeji':-8.,'Aioi':-8.,'Okayama':-8.}   # ground below the rails in front of the building, from the elevation model
SIGN={'Shin-Kobe':17,'Nishi-Akashi':18,'Himeji':19,'Aioi':20,'Okayama':21}
def wall(I,m,a,b,z0,z1,tile,n,step=12.5,d=3):
    """upright wall from a to b, one whole tile every step metres"""
    a,b=np.array(a,float),np.array(b,float); k=max(1,int(round(np.linalg.norm(b-a)/step))) if d>=1 else max(1,int(round(np.linalg.norm(b-a)/(step*2)))); P=np.linspace(a,b,k+1)
    up=lambda z:np.c_[P,np.full(len(P),z)]; I.rib(m,up(z1),up(z0),tile,(*n,0))
def block(I,m,x0,x1,y0,y1,g,floors,tile,d,base='conc',h=FLOOR,sides='xXyY',roof=True,first=None,step=12.5):
    """building with whole storeys from g upwards; sides: walls to draw (x X = low and high x, y Y = low and high y); returns the roof height"""
    W={'x':((x0,y0),(x0,y1),(-1,0)),'X':((x1,y0),(x1,y1),(1,0)),'y':((x0,y0),(x1,y0),(0,-1)),'Y':((x0,y1),(x1,y1),(0,1))}; top=g+floors*h
    for s in sides:
        a,b,n=W[s]; wall(I,m,a,b,-28,g,base,n,25,d)
        for k in range(floors): wall(I,m,a,b,g+k*h,g+(k+1)*h,first if first and k==0 else tile,n,step,d)
        o=np.array(n)*.12; wall(I,m,np.array(a)+o,np.array(b)+o,top-.1,top+.9,'white',n,25,d)                 # parapet
    if roof:
        nx=max(1,int((x1-x0)/25)) if d>=1 else 1; xs=np.linspace(x0,x1,nx+1); I.strip(m,xs,y0,top+.2,y1,top+.2,'pave',(0,0,1))
        if d>=2:
            rng=np.random.default_rng(int(abs(x0*7+y1*3))+5)                                                  # machines on the roof
            for x in np.arange(x0+8,x1-6,19.):
                w,l,q=2+rng.random()*1.6,3+rng.random()*3,1.2+rng.random()*1.4; y=y0+(y1-y0)*(.35+.3*rng.random())
                if y1-y0>w+3: m.box((x,y-w/2,top+.2),(x+l,y+w/2,top+.2+q),'metal',skip='-z')
    return top
def canopy(I,m,x0,x1,y0,y1,z,g,d,t=.45):
    m.box((x0,y0,z),(x1,y1,z+t),'white',skip='-z'); xs=np.linspace(x0,x1,max(1,int((x1-x0)/12.5))+1 if d>=1 else 2); I.strip(m,xs,y0,z,y1,z,'soffit',(0,0,-1))
    if d>=1:
        o=1. if y1>0 else -1.; y=(y1 if o>0 else y0)-o*1.
        for x in np.linspace(x0+1.2,x1-1.2,max(2,int((x1-x0)/9)+1)): m.box((x-.2,y-.2,g-3),(x+.2,y+.2,z),'white',skip='+z-z')
def name(I,m,st,x,y,z,s,w=11.):
    """name board on a front that looks to y*s"""
    t=f'sign{SIGN[st]}'; h=w/4; q=[(x+s*w/2,y,z),(x-s*w/2,y,z),(x-s*w/2,y,z+h),(x+s*w/2,y,z+h)]; m.add(q,[(0,s,0)]*4,[at.tile_uv(t,*c) for c in((0,1),(1,1),(1,0),(0,0))],[[0,1,2],[0,2,3]])
def fins(m,x0,x1,y,s,z0,z1,d,step=2.5):
    if d>=3:
        for x in np.arange(x0,x1+.01,step): m.box((x-.06,min(y,y+s*.5),z0),(x+.06,max(y,y+s*.5),z1),'white',skip='-z+z')
def link(m,x0,x1,y0,y1,z0,z1): m.box((x0,y0,z0),(x1,y1,z1),'conc',skip='-y+y')                              # passage between building and platforms
def shinkobe(I,d):
    """between two tunnels, the building stands on the town side below the tracks"""
    m=I.M(); g=GROUND['Shin-Kobe']; t=block(I,m,-90,90,15.4,25,g,4,'glass',d,sides='xXY',first='facade'); c=block(I,m,-24,24,25,30,g,5,'glass',d,sides='xXY'); wall(I,m,(-24,25),(24,25),t,c+.9,'white',(0,-1),25,d)
    fins(m,-90,-24.5,25,1,g+FLOOR,t,d); fins(m,24.5,90,25,1,g+FLOOR,t,d); canopy(I,m,-34,34,30,34,g+4.1,g,d); name(I,m,'Shin-Kobe',0,30.3,c-3.4,1,13)
    for x in(-55,55): link(m,x-6,x+6,13.9,15.6,1.2,t-.2)
    if d>=1:
        for x in(-90,84): m.box((x,16,t+.2),(x+6,22,t+3.6),'white',skip='-z')                                 # stair heads
    return m
def small(I,d,st,floors,tile):
    m=I.M(); g=GROUND[st]; t=block(I,m,-40,40,17.8,29,g,floors,tile,d,sides='xXY',first='facade' if tile=='office' else None); c=block(I,m,-10,10,29,31,g,floors,'glass',d,sides='xXY'); canopy(I,m,-16,16,31,33,g+3.9,g,d,.35); name(I,m,st,0,31.25,c-3.0,1,10)
    m.box((-7,16.9,t-4.4),(7,17.9,t),'conc',skip='-y+y'); u=block(I,m,-12,12,-25,-17.8,g,1,'glass',d,sides='xXy'); canopy(I,m,-13,13,-26,-25,u-.6,g,min(d,1),.3); name(I,m,st,0,-25.3,u+.9,-1,8); return m
def himeji(I,d):
    """long building on the castle side, smaller south entrance"""
    m=I.M(); g=GROUND['Himeji']; t=block(I,m,-12,142,-29,-17.8,g,4,'glass',d,sides='xXy',first='facade')
    for k in range(1,5): z=g+k*FLOOR; m.box((-12.6,-29.7,z-.25),(142.6,-29,z+.15),'white' if k%2 else 'metal',skip='+y')      # storeys drawn as white bands with dark edges, after the plastered walls of the castle
    c=block(I,m,20,56,-32,-29.7,g,5,'glass',d,sides='xXy'); wall(I,m,(20,-29.7),(56,-29.7),t,c+.9,'white',(0,1),25,d); canopy(I,m,14,62,-34,-32,g+4.1,g,d); name(I,m,'Himeji',38,-32.3,c-3.4,-1,13)
    s=block(I,m,-30,30,17.8,28,g,2,'office',d,sides='xXY',first='facade'); canopy(I,m,-12,12,28,31,g+3.9,g,d,.35); name(I,m,'Himeji',0,28.3,s-3,1,10); return m
def okayama(I,d):
    """main building towards the town, hall across the other tracks, hotel tower"""
    m=I.M(); g=GROUND['Okayama']; t=block(I,m,-100,100,19.2,34,g,4,'glass',d,sides='xXY',first='facade'); c=block(I,m,-30,30,34,37,g,5,'glass',d,sides='xXY'); wall(I,m,(-30,34),(30,34),t,c+.9,'white',(0,-1),25,d); fins(m,-100,-31,34,1,g+FLOOR,t,d,5); fins(m,31,100,34,1,g+FLOOR,t,d,5)
    canopy(I,m,-60,60,37,40,g+4.2,g,d); name(I,m,'Okayama',0,37.3,c-3.8,1,14); link(m,-15,15,18.0,19.4,1.2,t-.2)
    z0=-1.6; z1=z0+2*FLOOR                                                                                  # hall on columns, trains of the other lines run below
    for a,b,n in(((-40,-92),(65,-92),(0,-1)),((-40,-92),(-40,-19.2),(-1,0)),((65,-92),(65,-19.2),(1,0))):
        for k in range(2): wall(I,m,a,b,z0+k*FLOOR,z0+(k+1)*FLOOR,'glass',n,12.5,d)
        o=np.array(n)*.12; wall(I,m,np.array(a)+o,np.array(b)+o,z1-.1,z1+.8,'white',n,25,d); wall(I,m,np.array(a)+o,np.array(b)+o,z0-.9,z0+.1,'conc',n,25,d)
    for k in range(2): wall(I,m,(-40,-19.2),(65,-19.2),z0+k*FLOOR,z0+(k+1)*FLOOR,'glass',(0,1),12.5,d)
    xs=np.linspace(-40,65,5); ys=np.linspace(-92,-19.2,4)
    for a,b in zip(ys[:-1],ys[1:]): I.strip(m,xs,a,z1+.1,b,z1+.1,'roof',(0,0,1)); I.strip(m,xs,a,z0-.9,b,z0-.9,'soffit',(0,0,-1))
    if d>=1:
        for x in np.linspace(-36,61,6):
            for y in np.linspace(-88,-24,5): m.box((x-.45,y-.45,-28),(x+.45,y+.45,z0-.9),'conc',skip='+z-z')
    h=3.55; b=block(I,m,188,254,30,60,g,2,'glass',d,h=FLOOR); T=block(I,m,196,246,34,54,b,19,'office',d,h=h); block(I,m,212,230,38,50,T,2,'metal',min(d,1),h=2.6)      # 19 storeys, 83 m
    return m
MODELS={'Shin-Kobe':shinkobe,'Nishi-Akashi':lambda I,d:small(I,d,'Nishi-Akashi',3,'glass'),'Himeji':himeji,'Aioi':lambda I,d:small(I,d,'Aioi',2,'office'),'Okayama':okayama}
KIND={'Shin-Kobe':'side','Nishi-Akashi':'far','Himeji':'far','Aioi':'far','Okayama':'near'}
def models(I):
    I.export('TKD_Station_Side',lambda d:I.station('side',d),[40,15,5,.5])
    for st,fn in MODELS.items():
        n=st.replace('-',''); I.export(f'TKD_Building_{n}',lambda d:fn(I,d),[45,18,6,.5]); I.export(f'TKD_Sign_{n}',lambda d:I.sign(SIGN[st],KIND[st],d),[30,10,4,.8])
if __name__=='__main__':
    import imodels as I
    models(I); print('\n'.join(f'{r[0]} LOD{r[1]} {r[2]} vertices {r[3]} triangles, from {r[4]} %' for r in I.REP))
