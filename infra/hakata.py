"""Hakata station (end of the Sanyo Shinkansen): the hall over the six tracks 11 to 16 with the car park on its roof, the points in front of it and the tracks behind it.
python hakata_models.py OUT writes the models;  python hakata.py SCENE writes SCENE/hakata.xml; place.py (SECTION=hakata) leaves everything between S0 and S1 to this station. Made like shinosaka.py.
Plan: s along the line, away from Tokyo is +, 0 is the middle of the platforms; y to the left (east, Chikushi exit) of the middle between the two running tracks 15 and 14. The axis is the route of the trains.
Tracks and platforms: OpenStreetMap (hakata_osm.py), roofs and walls: aerial photo of GSI. Track 11 belongs to the Hakata-Minami line and stays empty."""
import json,os,struct,numpy as np,shapely
from plan import Plan
HERE=os.path.dirname(os.path.abspath(__file__)); G=lambda g:getattr(g,'geoms',[g])
def _axis():
    b=open(HERE+'/../drive/run/n700s_route.bin','rb').read(); n,step,ns=struct.unpack_from('<ifi',b,8); st=[struct.unpack_from('<24siiff',b,20+40*i) for i in range(ns)]; o=20+40*ns; la,lo=[np.frombuffer(b,'<i4',n,o+4*n*i)/1e7 for i in(0,1)]; z=np.frombuffer(b,'<f4',n,o+8*n)
    k=next(s[1] for s in st if s[0].strip(b'\0')==b'Hakata'); i=np.arange(k-170,n); g=np.c_[lo[i],la[i]]; e=np.arange(1,4)[:,None]      # the route ends 9 m before the last piece: go on straight
    return np.r_[g,g[-1]+(g[-1]-g[-4])/3*e],np.r_[i-k,n-1-k+e[:,0]]*step+190.,np.r_[z[i],np.full(3,z[-1])]
_g,_q,_z=_axis(); _p=Plan(_g,_q,170); _m=_p.T2G(_p.W(_q,-2.15)); PLAN=Plan(_m,_q,170); W,T2G,P=PLAN.W,PLAN.T2G,PLAN.P
H=lambda s:np.interp(s,_q,_z); Z=float(H(0.)); plan=lambda g:P(PLAN.G2T(np.array(g)))                       # rail top along the line, and at the middle of the platforms
GND,JR=3.3,3.75                                                                        # ground (survey 2.7 to 3.6 m) and rail top of the conventional lines below
TRACK={16:11.25,15:2.15,14:-2.15,13:-11.25,12:-15.75,11:-28.2}; SOUTH={16:6.45,15:2.15,14:-2.15,13:-6.45,12:-10.75,11:-15.05}; MAIN=lambda k:2.15 if k>14 else -2.15       # the same numbers stand in drive/fahrplan.h and fahrplan/bauen.py
E0,E1=-201.1,198.9                                                                       # from here the side tracks swing in
FAN,XA,XL=300.,315.,120.                                                                # length of the swing, start and length of the crossing between the running tracks behind it
S0,S1=-682.2,379.2                                                                       # joints between two pieces of the viaduct
sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1)); beyond=lambda s:np.maximum(np.maximum(E0-np.asarray(s,float),np.asarray(s,float)-E1),0)
def y(k,s): s=np.asarray(s,float); return np.where(s<0,MAIN(k)+(TRACK[k]-MAIN(k))*(1-sm(beyond(s)/FAN)),SOUTH[k]+(TRACK[k]-SOUTH[k])*(1-sm(beyond(s)/(S1-E1))))      # behind the station the real tracks draw together towards the depot
def _line(f,a,b): s=np.linspace(a,b,max(2,int(round((b-a)/5)))+1); return shapely.LineString(np.c_[s,np.broadcast_to(f(s),s.shape)])
OWN=[_line(lambda s:y(k,s),S0 if k in(14,15) else E0-FAN,S1) for k in TRACK]+[_line(lambda s:q*2.15*(1-2*sm((beyond(s)-XA)/XL)),a,b) for a,b in((E0-XA-XL,E0-XA),) for q in(1,-1)]
PLAT=[('11;12',-26.4,-17.55),('13;14',-9.45,-3.95),('15;16',3.95,9.45)]; A0,A1=-207.,204.5; PF=[(r,shapely.box(A0,a,A1,b)) for r,a,b in PLAT]
HN,HS=-31.,19.; B0,B1=-210.,207.; HALL=shapely.box(B0,HN,B1,HS)                            # walls and ends of the building
D=json.load(open(HERE+'/data/hakata_osm.json',encoding='utf-8'))
def _osm():
    """tracks of the map: the raised ones that lie beside our points, and the conventional lines below"""
    up,low=[],[]
    for x in D['shin']+D['jr']:
        a=shapely.LineString(plan(x['p'])); (up if x in D['shin'] else low).append(a) if abs(a.centroid.y)<400 and abs(a.centroid.x)<1200 else None
    near=shapely.union_all([a.buffer(4.1) for a in OWN]); box=shapely.box(-470,-26,B0-2,16)
    f=lambda A,r:[b for a in G(shapely.line_merge(shapely.union_all(A))) for b in G(r(a)) if b.geom_type=='LineString']
    return [a for a in f(up,lambda a:a.intersection(box).difference(near)) if a.length>60],low
YARD,_LOW=_osm()
def _deck():
    """edges of the viaduct: room for the tracks"""
    o=[]; ss=np.r_[np.arange(S0,B0,10.),B0,B1,np.arange(B1+10,S1,10.),S1]
    for s in ss:
        r=shapely.LineString([(s,-60),(s,60)]); v=[p.y for a in OWN+YARD for p in G(a.intersection(r)) if p.geom_type=='Point']+[-2.15,2.15]; o.append((min(v)-3.57,max(v)+3.57))
    o=np.array(o); lo,hi=o.T
    for side in(ss<=B0,ss>=B1):                                                         # round off: nowhere steeper than a turnout
        i=np.flatnonzero(side); d=abs(ss[i][:,None]-ss[i][None]); lo[i]=(lo[i][None]+d*.16).min(1); hi[i]=(hi[i][None]-d*.16).max(1)
    return ss,lo,hi
DS,DL,DH=_deck(); DN,DT=lambda s:np.interp(s,DS,DL),lambda s:np.interp(s,DS,DH)
DECK=[shapely.Polygon(np.r_[np.c_[DS[k],DL[k]],np.c_[DS[k],DH[k]][::-1]]) for k in(DS<=B0,DS>=B1)]
def area():
    """polygons without photogrammetry and generated houses: a few metres more than our own buildings, 2 m away from every house that stays (the building of the conventional lines among them)"""
    o=shapely.union_all([HALL]+DECK); h=[shapely.Polygon(plan(x['p'])).buffer(0) for x in D['houses']]; h=[x for x in h if x.area and x.intersection(o).area<.35*x.area]; a=o.buffer(5,join_style=2).intersection(shapely.box(S0,-60,S1,60)).difference(shapely.union_all([x.difference(o.buffer(.5)).buffer(1.5) for x in h if x.distance(o)<9])); a=a.difference(shapely.box(S0,-90,S1,HN-1.5)); a=a.buffer(-1.5).buffer(1.5).union(o)
    return [shapely.Polygon(g.exterior).simplify(.25) for g in G(a) if g.area>100]
AREA=area(); LOW=shapely.union_all(AREA).difference(HALL); STRIP=shapely.box(S0,-45,S1+30,45); RIVER=(-655.,-540.)
JRT=[b for a in _LOW for b in G(a.intersection(LOW).intersection(shapely.box(S0,-90,365,90))) if b.geom_type=='LineString' and b.length>4]
def parts():
    c=[B0,-117.5,-25.,91.,B1]                                # -25: here the building across the tracks begins
    d=[(a,b) for u,v,m in((S0,B0,8),(B1,S1,4)) for a,b in zip(np.linspace(u,v,m)[:-1],np.linspace(u,v,m)[1:])]
    return {**{f'Hall_{k}':(a,b) for k,(a,b) in enumerate(zip(c[:-1],c[1:]))},**{f'Inside_{k}':(a,b) for k,(a,b) in enumerate(zip(c[:-1],c[1:]))},**{f'Deck_{k}':x for k,x in enumerate(d)},'Ground_N':(RIVER[1],B0),'Ground_S':(B1,S1)}
SPAN=parts(); PART={n:((a+b)/2,0.,float(H((a+b)/2)) if n[0]!='G' else JR) for n,(a,b) in SPAN.items()}
def placed():
    """model name, longitude, latitude, height, heading"""
    for n,(s,v,z) in PART.items(): g=T2G(W([s],[v]))[0]; yield 'TKD_Hakata_'+n,float(g[0]),float(g[1]),z,0.
    def at(n,s,k,sg): g=T2G(W([s],[TRACK[k]]))[0]; d=W(s+5*sg,TRACK[k])-W(s-5*sg,TRACK[k]); return n,float(g[0]),float(g[1]),float(H(s)),float(np.degrees(np.arctan2(-d[1],d[0]))%360)
    for k in TRACK:                                                                     # gates on the left of the direction in which the platform is on the left: odd tracks away from Tokyo, even ones to Tokyo
        sg=1 if k%2 else -1; first=190. if sg>0 else -193.2
        for i in range(16): yield at(f'TKD_Gate_Fixed_{i+1:02d}',first-25*sg*i,k,sg)
        m=first-187.5*sg
        for e,end in((1,A1),(-1,A0)):
            w=m+e*195.5; left=int(np.floor((end-w)*e+.02))
            while left>0: g=min(left,10) if left>12 else left; yield at(f'TKD_Gate_End_{g:02d}',w+e*g/2,k,sg); w+=e*g; left-=g
def outside(P2,back):
    """what is left of a polygon of place.py outside this station; P2: longitude, latitude"""
    a=shapely.make_valid(shapely.Polygon(plan(P2))); 
    if not a.intersects(STRIP): return None
    return [back(T2G(W(*np.array(g.exterior.coords)[:-1].T))) for g in G(a.difference(STRIP)) if g.geom_type=='Polygon' and g.area>2]
def mine(lon,lat): s,v=plan([[lon,lat]])[0]; return S0<s<S1+30 and abs(v)<30
if __name__=='__main__':
    import sys,uuid,imodels_ids as ids
    U=lambda k:'{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s/hakata-station/'+k))+'}'; At=lambda n,g,t,v:f'        <Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>\n'; V=lambda P:''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%(b,a) for a,b in T2G(W(*np.array(P.exterior.coords)[:-1].T))); x=[]
    for k,(n,lo,la,h,hd) in enumerate(placed()): x.append(f'    <SceneryObject instanceId="{U(f"obj/{k}")}" lat="{la:.9f}" lon="{lo:.9f}" alt="{h:.3f}" pitch="0" bank="0" heading="{hd:.4f}" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(n)}" scale="1.0"/>\n    </SceneryObject>\n')
    ID='359C73E8-06BE-4FB2-ABCB-EC942F7761D0'; FL='065E9D4D-6984-4D2A-91FD-3C33C4F53B22'
    for k,a in enumerate(AREA): x.append('    <Polygon altitude="0">\n'+At('UniqueGUID',ID,'GUID',U(f'cut/{k}'))+''.join(At(n,g,'UINT8',1) for n,g in(('ExcludeDetectedBuildings','5C1A2387-1F07-47DF-A569-962CF6258E55'),('ExcludeOSMBuildings','F3C2635D-9F2F-458F-8663-90B3837BED09'),('ExcludeMSBuildings','F78A3074-8AD5-4B8B-92C4-C1C948BB7AA5'),('ExcludeTIN','18B58CBF-AE02-4A19-8AA9-3809E8E73400')))+At('FlattenMode',FL,'UINT8',0)+At('VegetationScale','6A043F59-E6F2-4117-A2E4-D510E7317C29','UINT32',0)+At('VegetationDensity','41EFF715-C392-4B31-A457-50A504353A90','UINT32',0)+V(a)+'    </Polygon>\n')
    for k,a in enumerate(g for A in AREA for g in G(A.buffer(-3).difference(shapely.box(RIVER[0],-90,RIVER[1],90)).simplify(.5)) if g.area>50): x.append(f'    <Polygon altitude="{GND:.2f}">\n'+At('UniqueGUID',ID,'GUID',U(f'flat/{k}'))+At('FlattenMode',FL,'UINT8',1)+At('FlattenFalloff','5548FDB5-2267-4328-8E6F-FD0A45ADEC8F','FLOAT32','2.000000')+V(a)+'    </Polygon>\n')
    open(sys.argv[1]+'/hakata.xml','w').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(x)+'</FSData>\n'); print(len(x),'entries')
