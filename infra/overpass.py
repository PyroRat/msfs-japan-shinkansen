"""overpass.py: everything that crosses ABOVE the open line (roads, footbridges, railways). Where the simulator has photogrammetry these bridges stay whole, see place.py. -> over.pkl [(s0,s1,class,name level)]
usage: overpass.py ROADS.parquet = Overture segments along the line (class, geometry, road_flags, rail_flags, level_rules, subtype)"""
import pyarrow.parquet as pq,pickle,os,sys,numpy as np
import section as sec
import shapely; from shapely import from_wkb; from shapely.geometry import LineString; from shapely.strtree import STRtree
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,q,tun=L['p'],L['q'],L['tun']; END=q[-1]
HW=dict(motorway=10,trunk=9,primary=9,secondary=7,tertiary=5,residential=4,unclassified=4,living_street=4,service=3,standard_gauge=3,narrow_gauge=3,monorail=3,light_rail=3,tram=3,subway=3,pedestrian=7,footway=5,steps=4,path=4); CORE,MARGIN,FOOT=9.5,10.,16.   # footbridges beside stations are roofed and much wider than their line on the map (Hamamatsucho, Tamachi), and the map is up to 13 m off (Hamamatsucho)
F=pq.read_table(sys.argv[1]).to_pylist(); X=[LineString(sec.loc(np.array(from_wkb(r['geometry']).coords)[:,:2])) for r in F]
val=lambda R,a,d:next((x['value'] for x in(R or []) if not x['between'] or x['between'][0]-1e-9<=a<=x['between'][1]+1e-9),d)
flags=lambda r,a:{v for x in(r['road_flags'] or [])+(r['rail_flags'] or []) if not x['between'] or x['between'][0]-1e-9<=a<=x['between'][1]+1e-9 for v in x['values']}
ch=[LineString(p[i:i+11]) for i in range(0,len(p)-1,10)]; T=STRtree(ch); ln=LineString(p); ch=np.array(ch); shapely.prepare(ch)
def foot(A):                                                                          # points -> (distance to the line, place along it)
    A=shapely.points(A); i,k=T.query_nearest(A,all_matches=False); s=np.zeros(len(A)); d=np.zeros(len(A)); s[i]=k*100+shapely.line_locate_point(ch[k],A[i]); d[i]=shapely.distance(ch[k],A[i]); return d,s
near=sorted(set(T.query(X,predicate='dwithin',distance=5.)[0].tolist())); F=[F[i] for i in near]; X=[X[i] for i in near]; print(len(F),'features at the line')
# level of our own line in the map: the railway that lies on it
own=np.full(len(q),np.nan)
for r,x in zip(F,X):
    if r['subtype']!='rail' or r['class']!='standard_gauge': continue
    D=np.arange(0,x.length,10.); d,S=foot(shapely.get_coordinates(shapely.line_interpolate_point(x,D))); D=D[d<4]
    if not len(D): continue
    A=shapely.get_coordinates(shapely.line_interpolate_point(x,D)); B=shapely.get_coordinates(shapely.line_interpolate_point(x,np.minimum(D+5,x.length))); I=np.clip(np.round(S[d<4]/10).astype(int),1,len(p)-2)
    for d,a,b,i in zip(D,A,B,I):
        u=b-a; t=p[i+1]-p[i-1]
        if u@u>0 and abs(u@t)/np.linalg.norm(u)/np.linalg.norm(t)>.985: own[i]=max(val(r['level_rules'],d/x.length,0),own[i] if own[i]==own[i] else -9)
ok=np.isfinite(own); print('own level known',ok.mean().round(3)); own=np.interp(q,q[ok],own[ok]) if ok.any() else np.zeros(len(q))
R=[]
for r,x in zip(F,X):
    if r['subtype'] not in('road','rail') or r['class']=='funicular': continue
    # a road bridge on the same map level can only be above: there are no level crossings on this line
    hw=HW.get(r['class'],2.); 
    for c in T.query(x,predicate='intersects'):
        I=x.intersection(ch[c])
        for P in getattr(I,'geoms',[I]):
            if P.geom_type!='Point': continue
            s=c*100+ch[c].project(P); i=int(round(s/10)); d=x.project(P); a=d/x.length; lv=val(r['level_rules'],a,0); fl=flags(r,a); j=slice(max(0,i-2),i+3)
            if tun[j].any() or (lv<=own[j].max() and not(r['subtype']=='road' and 'is_bridge' in fl and lv==own[j].max())) or 'is_tunnel' in fl or 'is_indoor' in fl or 'is_under_construction' in fl: continue
            u=np.subtract(x.interpolate(min(x.length,d+4)).coords[0],x.interpolate(max(0,d-4)).coords[0]); t=p[min(i+1,len(p)-1)]-p[max(i-1,0)]; k=abs(u@t)/np.linalg.norm(u)/np.linalg.norm(t); sn=max(.2,np.sqrt(max(0,1-k*k)))
            h=(CORE*k+hw)/sn+(FOOT if r['class'] in('pedestrian','footway','steps','path') else MARGIN); R.append((s-h,s+h,r['class'],lv,hw))
R.sort(); pickle.dump(R,open(sec.f('over.pkl'),'wb')); print(sec.NAME,len(R),'bridges above the line')
