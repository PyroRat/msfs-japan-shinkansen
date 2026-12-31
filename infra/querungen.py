"""Checks that nothing pulls down a bridge above the line: no cut-out (ExcludeTIN) and no shaped terrain (FlattenMode 1) below a known crossing.
usage: SECTION=tokaido python querungen.py [scene directory]   (needs over.pkl, place.pkl: data.py unpack, place.py); exit code 1 if a crossing in a photogrammetry city is hit"""
import re,sys,glob,pickle,numpy as np,shapely
import section as sec,photo
D=sys.argv[1] if len(sys.argv)>1 else '../sdk-project/PackageSources/scene'
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,q=L['p'],L['q']; at=lambda s:np.array([np.interp(s,q,p[:,0]),np.interp(s,q,p[:,1])]).T
sp=pickle.load(open(sec.f('place.pkl'),'rb'))['spans']; O=pickle.load(open(sec.f('over.pkl'),'rb')); keep=photo.bridges(sp,q[-1]); C,F=[],[]
for f in sorted(glob.glob(f'{D}/{sec.NAME}_*.xml')):
    for m in re.findall(r'<Polygon.*?</Polygon>',open(f,encoding='utf-8').read(),re.S):
        P=shapely.make_valid(shapely.Polygon(sec.loc(np.array([(float(b),float(a)) for a,b in re.findall(r'lat="([-\d.]+)" lon="([-\d.]+)"',m)]))))
        if 'ExcludeTIN' in m: C.append(P)
        elif re.search(r'name="FlattenMode"[^>]*value="1"',m): F.append(P.buffer(float(re.search(r'name="FlattenFalloff"[^>]*value="([\d.]+)',m)[1])))
C,F=map(shapely.unary_union,(C,F)); shapely.prepare(C); shapely.prepare(F); hit={}; n=0
for a,b,c,lv,hw in O:
    if not any(x<=a+1 and y>=b-1 for x,y in keep): continue                               # beside a portal or inside a station: ours replaces it
    n+=1; s=np.arange(a+6,b-6,2.); t=at(s+3)-at(s-3); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; X=np.vstack([at(s)+l*o for o in(-7,0,7)]); city=photo.incity(sec.geo(at(np.array([(a+b)/2]))))[0]
    for k,G in(('cut-out',C),('terrain',F)):
        if shapely.contains_xy(G,X[:,0],X[:,1]).any(): hit.setdefault((k,bool(city)),[]).append((round((a+b)/2),c))
for k,v in hit.items(): print('ERROR' if k[1] or k[0]=='cut-out' else 'note',k[0],'below',len(v),'crossings','in a photogrammetry city' if k[1] else 'outside the known cities',v[:12])
bad=sum(len(v) for k,v in hit.items() if k[1] or k[0]=='cut-out'); print(sec.NAME,n,'crossings checked,',bad,'hit'); sys.exit(bool(bad))
