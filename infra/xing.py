"""xing.py: roads that pass under the open line although our rails lie on the ground there -> the elevation data lack the real bank. Needs road_SECTION.parquet, the Overture road segments along the line (id, class, geometry, road_flags, level_rules)"""
import pyarrow.parquet as pq,sys,pickle,os,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__))); import section as sec
from shapely import from_wkb; from shapely.geometry import LineString; from shapely.strtree import STRtree
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,q,z,zg,tun=L['p'],L['q'],L['z'],L['zg'],L['tun']
t=pq.read_table(f'road_{sec.NAME}.parquet').to_pylist(); T=STRtree([LineString(p[i:i+11]) for i in range(0,len(p)-1,10)]); ln=LineString(p); R=[]
for r in t:
    if r['class'] in('footway','path','steps','cycleway','pedestrian','track','bridleway','unknown'): continue
    G=np.array(from_wkb(r['geometry']).coords); X=LineString(sec.loc(G))
    if not len(T.query(X,predicate='intersects')): continue
    I=X.intersection(ln)
    for P in(getattr(I,'geoms',[I]) if not I.is_empty else []):
        if P.geom_type!='Point': continue
        s=ln.project(P); a=X.project(P)/X.length; i=int(round(s/10))
        if tun[max(0,i-6):i+7].any(): continue
        fl=set(v for x in(r['road_flags'] or []) if not x['between'] or x['between'][0]-.0<=a<=x['between'][1] for v in x['values']); lv=[x['value'] for x in(r['level_rules'] or []) if not x['between'] or x['between'][0]<=a<=x['between'][1]]
        R.append((s,r['class'],'B' if 'is_bridge' in fl else 'T' if 'is_tunnel' in fl else '-',lv[0] if lv else 0,z[min(i,len(z)-1)]-zg[min(i,len(z)-1)]))
R.sort(); pickle.dump(R,open(f'xing_{sec.NAME}.pkl','wb')); U=[r for r in R if r[2]!='B' and r[3]<=0]
print(len(R),'crossings, under the line',len(U),'of these with rails <4 m above ground',sum(r[4]<4 for r in U)); 
g=[]
for r in U:
    if r[4]<4:
        if g and r[0]-g[-1][-1][0]<400: g[-1].append(r)
        else: g.append([r])
for k in g:
    a,b=k[0][0],k[-1][0]; ov=sum(1 for r in R if r[2]=='B' and a-200<r[0]<b+200)
    print(f'{a:.0f}-{b:.0f} n={len(k)} over={ov}',[(r[1][:5],r[2],r[3],round(r[4],1)) for r in k][:6],np.round(sec.geo(p[int(a/10)]),4))
