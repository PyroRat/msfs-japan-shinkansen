"""Ueno station above the ground: the elevated conventional tracks 1 to 12, the edge of the ground level tracks, the station building of 1932, Panda bridge, car park deck and halls.
The Shinkansen platforms lie four storeys below the ground and are not built (tohoku_line.py runs its trains through there unseen).
python ueno_models.py OUT writes the models;  python ueno.py SCENE writes SCENE/ueno.xml
Plan: s along the platforms, north-east is +; y to the left (north-west, the park). All places are read from the aerial photo of GSI turned into this grid, tracks, platforms and outlines come from OpenStreetMap (ueno_osm.py)."""
import json,os,numpy as np,shapely
from shapely.ops import linemerge
from plan import Plan
from omiya import smooth
HERE=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(HERE+'/data/ueno.json',encoding='utf-8'))
LO,LA,HDG=139.7772,35.7135,-28.80                                                       # the platforms run 28.8 degrees east of north
_m=111195.; _q=np.arange(-400.,401,100); _a=np.radians(HDG); _e=.00669438; _w=1-_e*np.sin(np.radians(LA))**2; _mn=np.pi/180*6378137*(1-_e)/_w**1.5; _me=np.pi/180*6378137/_w**.5*np.cos(np.radians(LA))
PLAN=Plan(np.c_[LO-_q*np.sin(_a)/_me,LA+_q*np.cos(_a)/_mn],_q,4); W,T2G=PLAN.W,PLAN.T2G
def plan(g): t=PLAN.G2T(np.array(g)); c,s=np.cos(_a),np.sin(_a); return np.c_[t[:,0]*c+t[:,1]*s,-t[:,0]*s+t[:,1]*c]
GND=3.6                                                                                # street in front of the station (survey)
JU,JL=11.8,4.5                                                                         # rail top of the elevated and of the ground level tracks: survey of their ground (11.5 and 4.2 m) plus 0.3 m
DROP=lambda s:-1.2*np.clip((np.asarray(s,float)-100)/160,0,1)                          # the elevated tracks fall towards Uguisudani, as the survey does
DK=18.5                                                                                # Panda bridge and car park, ESTIMATED: 6.7 m above the rails, and the way into the park (17.5 m) starts there
G=lambda g:getattr(g,'geoms',[g])
def lines(k,reg):
    g=linemerge([shapely.LineString(plan(a)) for a in D[k]]).intersection(reg); return [a.simplify(.04) for a in G(g) if a.geom_type=='LineString' and a.length>4]
# regions of the two yards
UP=shapely.Polygon([(-260,49),(-216,46.5),(-216,41.5),(-171,41),(-148,34),(-123,32.5),(-116,29.8),(-97,29.5),(-97,7),(170,7.3),(257,11),(285,14),(285,76),(200,88),(100,99),(67,101),(66,108),(-180,109),(-260,106)])
LOW=shapely.Polygon([(67,-27),(235,-27),(243,-13.5),(285,-13.5),(285,13.4),(257,10.4),(170,6.7),(67,6.4)])
UPT=[smooth(a) for a in lines('up',UP.buffer(-1.2))]; LOT=[smooth(a) for a in lines('low',LOW.buffer(-1.2))]
PF=[(x['ref'],x['level'],shapely.Polygon(plan(x['p'])).buffer(0)) for x in D['platforms']]; UPF=[(r,g) for r,l,g in PF if l>0]; LPF=[(r,g.intersection(LOW)) for r,l,g in PF if l<0 and g.intersection(LOW).area>200]
# outlines
FRONT=[(-122.8,31.2),(-148,32.6),(-171.3,39.8),(-215.5,40.2),(-214,7.3),(-197,-2),(-138.5,-22),(-116.4,-22),(-116.4,29.3)]            # station building of 1932 with the grand concourse behind it
HALL=[(-116.4,-21.9),(-96.6,-21.9),(-96.6,29.3),(-116.4,29.3)]; BRIDGE=[(-96.6,-41.8),(-74.3,-41.8),(-74.3,110.3),(-96.6,110.3)]; LAND=[(-96.6,110.3),(-74.3,110.3),(-74,124),(-92.5,123)]
PLAZA=[(-156,-41.8),(-96.6,-41.8),(-96.6,-21.9),(-156,-21.9)]; HOUSE=[(-74.3,-41.8),(-45.6,-41.8),(-45.6,11.7),(-74.3,11.7)]; ROAD=[(-49.1,33.3),(-24,33.3),(-24,100.4),(-49.1,100.4)]; PARK=[(-45.6,-41.8),(66.6,-41.8),(66.6,33.3),(-45.6,33.3)]
NORTH=[(53.8,33.3),(88.1,33.3),(88.1,50.6),(53.8,50.6)]; NORTH2=[(53.8,50.6),(66.6,50.6),(66.6,93),(53.8,93)]; NORTH3=[(66.6,-17.6),(88.1,-17.6),(88.1,33.3),(66.6,33.3)]; GATE=[(6.2,93),(66.5,93),(66.3,112.6),(6.2,115)]; WEST=[(-55,100.4),(-12.7,100.4),(-12.7,115.3),(-55,115.3)]
LONG=[(66.6,-42),(234.6,-42),(234.6,-27.4),(105.7,-27.4),(105.7,-17.7),(88.1,-17.7),(66.6,-17.7)]; RAMP=[(-24,82),(-6,83.5),(0,87),(2.3,93),(2.3,116)]
OVER=[shapely.Polygon(a) for a in(BRIDGE,HOUSE,ROAD,PARK,NORTH,NORTH2,NORTH3,GATE,WEST)]
def own(): return shapely.union_all([UP,LOW,shapely.LineString(RAMP).buffer(3.5)]+[shapely.Polygon(a) for a in(FRONT,HALL,LAND,PLAZA,LONG)]+OVER)
def area():
    """polygons without photogrammetry and generated houses: a little more than our own buildings, but 2 m away from every house that stays"""
    o=own(); h=[shapely.Polygon(plan(p)).buffer(0) for p in D['houses']]; h=[x for x in h if x.area and x.intersection(o).area<.35*x.area]; a=o.buffer(3).buffer(-5).buffer(5).difference(shapely.union_all([x.buffer(2) for x in h if x.distance(o)<8]))
    return [W(*np.array(shapely.Polygon(g.exterior).simplify(.3).exterior.coords)[:-1].T) for g in G(a) if g.area>100]
def flats():
    """shaped ground below the yards, in steps where the tracks fall"""
    r=[]; u=UP.intersection(shapely.union_all([shapely.box(-165,40,90,120),shapely.box(90,12,285,120)])).buffer(-2)
    for a,b in((-165,100),(100,146),(146,192),(192,238),(238,285)):
        for x in G(u.intersection(shapely.box(a,-60,b,130)).simplify(.5)): x.area>60 and r.append((W(*np.array(x.exterior.coords)[:-1].T),JU-.45+float(DROP(b))))
    return r+[(W(*np.array(x.exterior.coords)[:-1].T),JL-.4) for x in G(LOW.buffer(-2.5).simplify(.5))]
# parts: name -> (s, y, height of the origin); one model each, no heading
PART={'Upper_1':(-180,75,JU),'Upper_2':(-25,60,JU),'Upper_3':(110,50,JU),'Upper_4':(225,45,JU),'Lower':(175,-8,JL),'Platforms_S':(-170,75,JU),'Platforms_M':(-5,55,JU),'Platforms_N':(180,35,JU),'Platforms_L':(175,-6,JL),
 'Front':(-165,10,GND),'Concourse':(-106,4,GND),'Panda':(-85,40,DK),'Plaza':(-125,-32,GND),'House':(-60,-15,DK),'Road':(-36,67,DK),'Parking':(10,-4,DK),'Hall_N':(70,35,DK),'Park_Gate':(36,103,DK),'West':(-34,108,DK),'Long':(150,-35,GND)}
def placed():
    """model name, longitude, latitude, height"""
    for n,(s,y,z) in PART.items(): g=T2G(W([s],[y]))[0]; yield 'TKD_Ueno_'+n,float(g[0]),float(g[1]),z
if __name__=='__main__':
    import sys,uuid,imodels_ids as ids
    U=lambda k:'{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s/ueno/'+k))+'}'; At=lambda n,g,t,v:f'        <Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>\n'; V=lambda P:''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%(b,a) for a,b in T2G(P)); x=[]
    for n,lo,la,h in placed(): x.append(f'    <SceneryObject instanceId="{U("obj/"+n)}" lat="{la:.9f}" lon="{lo:.9f}" alt="{h:.3f}" pitch="0" bank="0" heading="0.0000" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(n)}" scale="1.0"/>\n    </SceneryObject>\n')
    ID='359C73E8-06BE-4FB2-ABCB-EC942F7761D0'; FL='065E9D4D-6984-4D2A-91FD-3C33C4F53B22'
    for k,P in enumerate(area()): x.append('    <Polygon altitude="0">\n'+At('UniqueGUID',ID,'GUID',U(f'cut/{k}'))+''.join(At(n,g,'UINT8',1) for n,g in(('ExcludeDetectedBuildings','5C1A2387-1F07-47DF-A569-962CF6258E55'),('ExcludeOSMBuildings','F3C2635D-9F2F-458F-8663-90B3837BED09'),('ExcludeMSBuildings','F78A3074-8AD5-4B8B-92C4-C1C948BB7AA5'),('ExcludeTIN','18B58CBF-AE02-4A19-8AA9-3809E8E73400')))+At('FlattenMode',FL,'UINT8',0)+At('VegetationScale','6A043F59-E6F2-4117-A2E4-D510E7317C29','UINT32',0)+At('VegetationDensity','41EFF715-C392-4B31-A457-50A504353A90','UINT32',0)+V(P)+'    </Polygon>\n')
    for k,(P,h) in enumerate(flats()): x.append(f'    <Polygon altitude="{h:.2f}">\n'+At('UniqueGUID',ID,'GUID',U(f'flat/{k}'))+At('FlattenMode',FL,'UINT8',1)+At('FlattenFalloff','5548FDB5-2267-4328-8E6F-FD0A45ADEC8F','FLOAT32','2.000000')+V(P)+'    </Polygon>\n')
    open(sys.argv[1]+'/ueno.xml','w',newline='\n').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(x)+'</FSData>\n'); print(len(x),'entries')
