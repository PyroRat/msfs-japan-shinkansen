"""houses.py BUILDINGS.parquet: outlines of the houses within 55 m of the open line -> buildings.pkl (metres of the section grid). Needs Overture buildings (geometry, is_underground, class); roofs without walls are left out"""
import sys,pyarrow.parquet as pq,pickle,numpy as np,shapely,section as sec
L=pickle.load(open(sec.f('line.pkl'),'rb')); ln=[shapely.LineString(L['p'][i:i+11]) for i in range(0,len(L['p'])-1,10)]
t=pq.read_table(sys.argv[1],columns=['geometry','is_underground','class']); u=np.array([x is True or y=='roof' for x,y in zip(t['is_underground'].to_pylist(),t['class'].to_pylist())]); g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))[~u]
c=shapely.bounds(g); lo,hi=L['g'].min(0)-.01,L['g'].max(0)+.01; g=g[(c[:,0]>lo[0])&(c[:,2]<hi[0])&(c[:,1]>lo[1])&(c[:,3]<hi[1])]; g=shapely.transform(g,sec.loc); T=shapely.STRtree(g); k=np.unique(T.query(ln,predicate='dwithin',distance=55.)[1])
g=[np.array(p.exterior.coords)[:-1].round(1) for x in g[k] for p in(x.geoms if x.geom_type=='MultiPolygon' else [x]) if p.geom_type=='Polygon']; pickle.dump(g,open(sec.f('buildings.pkl'),'wb')); print(sec.NAME,len(g))
