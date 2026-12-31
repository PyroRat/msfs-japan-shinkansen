"""neighbours.py RAILS.parquet: side offset of the nearest foreign track, left and right, every 10 m (99 = none) -> adj.pkl. Overture segments of class standard_gauge, narrow_gauge, light_rail.
nearest foreign track per side: offsets every 10 m"""
import sys,pickle,numpy as np,shapely,pyarrow.parquet as pq,section as sec
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,l=L['p'],L['left']; n=len(p)
F=pq.read_table(sys.argv[1],filters=[('class','in',['standard_gauge','narrow_gauge','light_rail'])]).to_pylist(); print(len(F))
X=np.array([shapely.LineString(sec.loc(shapely.get_coordinates(shapely.from_wkb(r['geometry'])))) for r in F],object); T=shapely.STRtree(X); R=np.full((n,2),99.)
for e,sg in((0,1),(1,-1)):
    ray=shapely.linestrings(np.stack([p+l*sg*5.6,p+l*sg*20],1)); i,k=T.query(ray,predicate='intersects'); g=shapely.intersection(ray[i],X[k])
    for a,x in zip(i,g):
        for c in shapely.get_coordinates(x): R[a,e]=min(R[a,e],sg*float((c-p[a])@l[a]))
print(R[:800:50].round(1).tolist(),'share with a track beside',(R<14).any(1).mean()); pickle.dump(R.round(1).astype('f4'),open(sec.f('adj.pkl'),'wb'))
