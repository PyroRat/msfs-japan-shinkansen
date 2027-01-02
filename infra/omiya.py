"""Omiya station (Tohoku Shinkansen): the building over the six Shinkansen tracks with the car park on its roof, the yard of the conventional lines beside it and the shopping building above that.
python omiya_models.py OUT writes the models;  python omiya.py SCENE writes SCENE/omiya.xml, so that the station can be looked at before the line is there.
Plan: s along the platforms, north is +, 0 is their middle; y to the left (west). All places are read from the aerial photo of GSI that was turned into this grid, tracks and platforms come from OpenStreetMap (omiya_osm.py)."""
import json,os,numpy as np,shapely
from shapely.ops import linemerge
from plan import Plan
HERE=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(HERE+'/data/omiya.json',encoding='utf-8'))
LO,LA,HDG=139.62324912857,35.90602891429,19.292                                                 # middle of the platform 15/16; the line runs 19.3 degrees west of north
_m=111195.; _q=np.arange(-900.,801,100); _a=np.radians(HDG); _e=.00669438; _w=1-_e*np.sin(np.radians(LA))**2; _mn=np.pi/180*6378137*(1-_e)/_w**1.5; _me=np.pi/180*6378137/_w**.5*np.cos(np.radians(LA))
PLAN=Plan(np.c_[LO-_q*np.sin(_a)/_me,LA+_q*np.cos(_a)/_mn],_q,9); W,T2G=PLAN.W,PLAN.T2G
def plan(g): t=PLAN.G2T(np.array(g)); c,s=np.cos(_a),np.sin(_a); return np.c_[t[:,0]*c+t[:,1]*s,-t[:,0]*s+t[:,1]*c]
GND,JR=13.2,13.5                                                                       # ground (survey) and rail top of the conventional lines
Z=25.5                                                                                 # rail top of the Shinkansen, ESTIMATED: third floor; the shadows of viaduct and building on the aerial photo are 22 and 34 m long, which fits 13.5 and 21 m of height
TOP=Z+8.2                                                                              # car park on the roof
G=lambda g:getattr(g,'geoms',[g])
def lines(k,reg):
    g=linemerge([shapely.LineString(plan(a)) for a in D[k]]).intersection(reg); return [a.simplify(.04) for a in G(g) if a.geom_type=='LineString' and a.length>4]
# the building: west and east wall, north and south end
WEST=[(-171,20.3),(-158,21.7),(-85,30.6),(-35,31.3),(0,31.3),(100,31.),(195,28.6)]; EAST=[(-171,-29.),(-35,-27.4),(60,-29.2),(117,-32.4),(155,-29.2),(195,-28.6)]
S0,S1=-171.,195.; f=lambda a:(lambda s:np.interp(s,*np.array(a).T)); WE,EE=f(WEST),f(EAST); HALL=shapely.Polygon(WEST+EAST[::-1])
def smooth(a):
    """the map draws curves with points up to 50 m apart: round the corners, the ends stay"""
    n=max(2,int(a.length/5)); q=np.array([a.interpolate(k/n,normalized=True).coords[0] for k in range(n+1)]); k=7; e=np.vstack([2*q[0]-q[min(k,n):0:-1],q,2*q[-1]-q[-2:-min(k,n)-2:-1]]); w=np.hanning(2*min(k,n)+3)[1:-1]; w/=w.sum(); return shapely.LineString(np.c_[np.convolve(e[:,0],w,'valid'),np.convolve(e[:,1],w,'valid')]).simplify(.01)
S2=-850.                                                                               # southern end of the viaduct: here the two running tracks are 4.8 m apart and the usual pieces of the line take over (tohoku_line.py)
SHIN=[smooth(a) for a in lines('shin',shapely.box(S2-10,-200,480,60))]
PF=[(x['ref'],x['level'],shapely.Polygon(plan(x['p'])).buffer(0)) for x in D['platforms']]
SPF=[(r,g) for r,l,g in PF if l==3]; JPF=[(r,g) for r,l,g in PF if l<3]
# deck of the viaduct beside the building: as wide as tracks and platforms need
def _deck():
    ss=np.arange(S2,481,10.); o=[]
    for s in ss:
        r=shapely.LineString([(s,-200),(s,60)]); y=[p.y for a in SHIN for p in G(a.intersection(r)) if p.geom_type=='Point']; b=[v for _,g in SPF for v in(lambda i:[] if i.is_empty else [i.bounds[1]+2.4,i.bounds[3]-2.4])(g.intersection(r))]; y+=b; o.append((min(y)-3.5,max(y)+3.5) if y else (np.nan,)*2)
    o=np.array(o); k=np.isfinite(o[:,0]); ss,o=ss[k],o[k]; lo=np.array([o[max(0,i-1):i+2,0].min() for i in range(len(o))]); hi=np.array([o[max(0,i-1):i+2,1].max() for i in range(len(o))]); return ss,lo,hi
DS,DL,DH=_deck(); DE,DW=lambda s:np.interp(s,DS,DL),lambda s:np.interp(s,DS,DH); DECK=shapely.Polygon(np.r_[np.c_[DS,DL],np.c_[DS,DH][::-1]])
# ground of the conventional lines; the workshops in the north-west stay as they are
FIELD=shapely.Polygon([(-330,-128),(-210,-131),(-95,-134),(-50,-156),(125,-156),(135,-166),(300,-152),(300,-88),(203,-83),(203,-34),(195,-30),(117,-33.6),(60,-30.5),(-35,-28.7),(-171,-30.3),*[(s,float(DE(s))-.5) for s in(-210,-250,-290,-330)]])
JRT=[smooth(a) for a in lines('jr',FIELD.difference(HALL.union(DECK).buffer(1.6)))]                                  # a few ends of sidings would touch the wall
# outlines of the other buildings (s, y)
BLOCK=[(-35,-27),(58,-27),(58,-44),(46,-44),(46,-127),(-35,-127)]                       # shopping building over the tracks
SOUTH=[(-81,-28),(-35,-28),(-35,-125),(-81,-125)]; NORTH=[(46,-44),(68,-44),(68,-84),(65,-84),(65,-128),(46,-128)]; EASTB=[(-48,-133),(33,-133),(33,-157.5),(-48,-157.5)]; LUM=[(31,-152),(106,-153.5),(106,-178),(31,-177)]; LINK=[(33,-128),(75,-128),(75,-152),(33,-152)]
OVER=[shapely.Polygon(a) for a in(BLOCK,SOUTH,NORTH,EASTB,LINK)]
RAMP=[(194,19),(205,25.5),(222,36.5),(240,45),(262,48),(282,47),(294,40),(297,30),(291,20),(275,15.5),(258,17),(249,25),(249,37),(258,45)]
def own(): return shapely.union_all([HALL,DECK,FIELD,shapely.Polygon(LUM),shapely.LineString(RAMP).buffer(5)]+OVER)
def area():
    """polygons without photogrammetry and generated houses: a few metres more than our own buildings, but 2 m away from every house that stays"""
    o=own(); h=[shapely.Polygon(plan(p)).buffer(0) for p in D['houses']]; h=[x for x in h if x.area and x.intersection(o).area<.35*x.area]; a=o.buffer(4).buffer(-6).buffer(6).difference(shapely.union_all([x.buffer(2) for x in h if x.distance(o)<8]))
    return [W(*np.array(shapely.Polygon(g.exterior).simplify(.3).exterior.coords)[:-1].T) for g in G(a) if g.area>100]
def flats(): g=FIELD.union(HALL).buffer(-3).simplify(.5); return [(W(*np.array(x.exterior.coords)[:-1].T),GND) for x in G(g)]
# parts: name -> (s, y, height of the origin); one model each, no heading
PARK=dict(Hall_S=(-158,-50),Hall_C=(-50,72),Hall_N=(72,153))                          # stretches of the car park; the cars stand in pieces of about 40 m, one model each
CELLS=[(u,v) for a,b in PARK.values() for n in [round((b-a)/40)] for u,v in zip(np.linspace(a,b,n+1)[:-1],np.linspace(a,b,n+1)[1:])]
PART={**{f'Cars_{k}':((a+b)/2,0,TOP) for k,(a,b) in enumerate(CELLS)},'Hall_S':(-115,0,Z),'Hall_C':(0,0,Z),'Hall_N':(128,0,Z),'Inside_S':(-115,0,Z),'Inside_C':(0,0,Z),'Inside_N':(128,0,Z),**{f'Deck_S{k}':(-225-108*k,float(DE(-225-108*k)+DW(-225-108*k))/2,Z) for k in range(7)},**{f'Deck_N{k}':(243-0+95*k,0,Z) for k in range(3)},
 'Field_1':(-250,-90,JR),'Field_2':(-90,-90,JR),'Field_3':(70,-95,JR),'Field_4':(225,-115,JR),'Platforms_S':(-120,-95,JR),'Platforms_M':(0,-95,JR),'Platforms_N':(150,-105,JR),
 'Block':(10,-78,JR),'Concourse_S':(-58,-77,JR),'Concourse_N':(56,-86,JR),'East':(-5,-145,JR),'Lumine':(68,-165,JR),'Ramp':(250,32,GND)}
def placed():
    """model name, longitude, latitude, height"""
    for n,(s,y,z) in PART.items(): g=T2G(W([s],[y]))[0]; yield 'TKD_Omiya_'+n,float(g[0]),float(g[1]),z
if __name__=='__main__':
    import sys,uuid,imodels_ids as ids
    U=lambda k:'{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s/omiya/'+k))+'}'; At=lambda n,g,t,v:f'        <Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>\n'; V=lambda P:''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%(b,a) for a,b in T2G(P)); x=[]
    for n,lo,la,h in placed(): x.append(f'    <SceneryObject instanceId="{U("obj/"+n)}" lat="{la:.9f}" lon="{lo:.9f}" alt="{h:.3f}" pitch="0" bank="0" heading="0.0000" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(n)}" scale="1.0"/>\n    </SceneryObject>\n')
    ID='359C73E8-06BE-4FB2-ABCB-EC942F7761D0'; FL='065E9D4D-6984-4D2A-91FD-3C33C4F53B22'
    for k,P in enumerate(area()): x.append('    <Polygon altitude="0">\n'+At('UniqueGUID',ID,'GUID',U(f'cut/{k}'))+''.join(At(n,g,'UINT8',1) for n,g in(('ExcludeDetectedBuildings','5C1A2387-1F07-47DF-A569-962CF6258E55'),('ExcludeOSMBuildings','F3C2635D-9F2F-458F-8663-90B3837BED09'),('ExcludeMSBuildings','F78A3074-8AD5-4B8B-92C4-C1C948BB7AA5'),('ExcludeTIN','18B58CBF-AE02-4A19-8AA9-3809E8E73400')))+At('FlattenMode',FL,'UINT8',0)+At('VegetationScale','6A043F59-E6F2-4117-A2E4-D510E7317C29','UINT32',0)+At('VegetationDensity','41EFF715-C392-4B31-A457-50A504353A90','UINT32',0)+V(P)+'    </Polygon>\n')
    for k,(P,h) in enumerate(flats()): x.append(f'    <Polygon altitude="{h:.2f}">\n'+At('UniqueGUID',ID,'GUID',U(f'flat/{k}'))+At('FlattenMode',FL,'UINT8',1)+At('FlattenFalloff','5548FDB5-2267-4328-8E6F-FD0A45ADEC8F','FLOAT32','2.000000')+V(P)+'    </Polygon>\n')
    open(sys.argv[1]+'/omiya.xml','w').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(x)+'</FSData>\n'); print(len(x),'entries')
