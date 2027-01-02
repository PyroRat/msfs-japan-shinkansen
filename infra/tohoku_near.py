"""tohoku_near.py DIR: what stands beside and above the Tohoku line, from Overpass answers (way*.json: highway and railway, house*.json: building; out tags geom)
-> tohoku_buildings.pkl, tohoku_over.pkl, tohoku_adj.pkl, the same as houses.py, overpass.py and neighbours.py make from Overture files for the other sections"""
import sys,glob,json,pickle,numpy as np,shapely,section as sec
from overpass_hw import HW
L=pickle.load(open('tohoku_line.pkl','rb')); p,l,q,tun=L['p'],L['left'],L['q'],L['tun']; ln=shapely.LineString(p); E={}
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    for e in json.load(open(f,encoding='utf-8'))['elements']: E[e['type'],e['id']]=e
xy=lambda g:sec.loc(np.array([(a['lon'],a['lat']) for a in g])); B,R=[],[]
for (k,_),e in sorted(E.items()):
    t=e['tags']
    if 'building' in t:
        if t['building'] in('roof','no') or t.get('location')=='underground' or t.get('layer','0').startswith('-'): continue
        for g in([e['geometry']] if k=='way' else [m['geometry'] for m in e.get('members',()) if m.get('role')=='outer' and 'geometry' in m]):
            if len(g)>3 and g[0]==g[-1]: B.append(xy(g)[:-1].round(1))
    elif k=='way': R.append((t,shapely.LineString(xy(e['geometry']))))
d=shapely.distance(shapely.polygons([shapely.linearrings(b) for b in B]),ln); B=[b for b,x in zip(B,d) if x<55]; pickle.dump(B,open('tohoku_buildings.pkl','wb'))
# foreign tracks beside ours
raised=lambda t:bool(t.get('bridge')) or t.get('layer','0')[:1] in '123' or t.get('embankment')=='yes'
# Beside a high viaduct only tracks at the same height count: those on the ground lie in the cut anyway, and a cut that spares them leaves the edge, the barrier and the masts of the real viaduct as curtains
T=[(t,g) for t,g in R if t.get('railway') in('rail','light_rail') and '新幹線' not in t.get('name','') and not t.get('tunnel')]; X=np.array([g for _,g in T],object); S=shapely.STRtree(X); A=np.full((len(p),2),99.)
for e,sg in((0,1),(1,-1)):
    i,k=S.query(shapely.linestrings(np.stack([p+l*sg*5.6,p+l*sg*20],1)),predicate='intersects')
    for a,o,x in zip(i,k,shapely.intersection(shapely.linestrings(np.stack([p[i]+l[i]*sg*5.6,p[i]+l[i]*sg*20],1)),X[k])):
        if x.is_empty: continue
        d=min(sg*float((c-p[a])@l[a]) for c in shapely.get_coordinates(x))
        if L['z'][a]-L['zg'][a]>4: d=max(d+.7,9.4) if raised(T[o][0]) else 99.
        A[a,e]=min(A[a,e],d)
pickle.dump(A.round(1).astype('f4'),open('tohoku_adj.pkl','wb'))
# crossings above the line: map level higher than ours
def num(t):
    try: return int(float(t.get('layer','0').split(';')[0]))
    except ValueError: return 0
O=[]; W=json.load(open('data/tohoku.json',encoding='utf-8'))['tracks']; from overpass_hw import OWN; own=OWN(p,sec)
for t,g in R:
    c=t.get('highway') or t.get('railway'); c={'rail':'narrow_gauge'}.get(c,c)
    if c not in HW or '新幹線' in t.get('name','') or t.get('tunnel') or not t.get('bridge'): continue
    i=g.intersection(ln)
    for P in getattr(i,'geoms',[i]):
        if P.geom_type!='Point': continue
        s=ln.project(P); k=int(np.clip(round(s/10),1,len(p)-2)); lv=num(t)
        if tun[max(0,k-2):k+3].any() or lv<=own[k]: continue
        d=g.project(P); u=np.subtract(g.interpolate(min(g.length,d+4)).coords[0],g.interpolate(max(0,d-4)).coords[0]); v=p[k+1]-p[k-1]; co=abs(u@v)/np.linalg.norm(u)/np.linalg.norm(v); sn=max(.2,np.sqrt(max(0,1-co*co))); h=(9.5*co+HW[c])/sn+(16 if c in('pedestrian','footway','steps','path') else 10); O.append((s-h,s+h,c,lv,HW[c]))
O=[o for o in O if not 5130<(o[0]+o[1])/2<5250]+[(5203.,5222.,'unclassified',5,4)]                       # the road bridge north of Nippori crosses at a right angle; the station building beside it: HALL in place.py
O=[((a+b)/2-13,(a+b)/2+13,c,v,w) if a<0 else (a,b,c,v,w) for a,b,c,v,w in O]                # the city motorway right behind Tokyo: with the full margin it began before 0 and was ignored, so it was cut in two
O.sort(); pickle.dump(O,open('tohoku_over.pkl','wb')); print(len(B),'houses,',len(O),'bridges above the line',[(round((a+b)/2),c,v) for a,b,c,v,_ in O],'track beside',(A<14).any(1).mean().round(2))
