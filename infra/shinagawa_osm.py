"""Tracks and platforms of the conventional lines at Shinagawa from Overture Maps (OpenStreetMap, ODbL) -> data/shinagawa.json   (needs pyarrow and shapely; run only for new map data)"""
import json,numpy as np,shapely,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.fs as fs
from shapely.ops import linemerge
REL='overturemaps-us-west-2/release/2026-12-16.0/'; B=(139.7330,35.6215,139.7455,35.6375); f=pc.field; S=fs.S3FileSystem(anonymous=True,region='us-west-2')
q=(f('bbox','xmax')>B[0])&(f('bbox','xmin')<B[2])&(f('bbox','ymax')>B[1])&(f('bbox','ymin')<B[3])
get=lambda t,c:ds.dataset(REL+t,filesystem=S,format='parquet').to_table(columns=c,filter=q).to_pylist(); name=lambda r:(r['names'] or {}).get('primary') or ''
jr,kk=[],[]
for r in get('theme=transportation/type=segment/',['subtype','class','names','geometry','rail_flags']):
    n=name(r); fl={a for z in(r['rail_flags'] or []) for a in z['values']}
    if r['subtype']!='rail' or r['class']!='standard_gauge' or '新幹線' in n or 'Shinkansen' in n or '連続立体' in n or fl&{'is_under_construction','is_abandoned','is_disused'}: continue
    (kk if '京浜急行' in n or 'Keihin Kyuuko' in n else jr).append(shapely.from_wkb(r['geometry']))
box=shapely.box(*B); out=lambda L:[np.round(np.array(g.coords)[:,:2],7).tolist() for g in getattr(linemerge(shapely.union_all(L)),'geoms',[linemerge(shapely.union_all(L))]) for g in getattr(g.intersection(box),'geoms',[g.intersection(box)]) if g.length>0]
P=[]
for r in get('theme=base/type=infrastructure/',['class','names','geometry','source_tags']):
    t=dict(r['source_tags'] or [])
    if r['class']=='platform' and t.get('railway')=='platform' and t.get('ref') and not name(r): P.append(dict(ref=t['ref'],p=np.round(np.array(shapely.from_wkb(r['geometry']).exterior.coords)[:,:2],7).tolist()))
P=[x for x in P if x['ref'] not in('21;22','23;24')]
json.dump(dict(source='Overture Maps 2026-12-16.0, © OpenStreetMap contributors, ODbL 1.0',jr=out(jr),keikyu=out(kk),platforms=P),open('data/shinagawa.json','w'),ensure_ascii=False,separators=(',',':')); print(len(jr),len(kk),[x['ref'] for x in P])
