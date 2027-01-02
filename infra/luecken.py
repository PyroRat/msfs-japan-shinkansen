"""Every metre of the Tohoku tracks that runs in the open must lie in a cut of the photogrammetry or below a known bridge, else the scanned tracks cover ours (north of Tokyo station, 170 m).
usage: SECTION=tohoku python luecken.py [scene directory]   exit code 1 if there is a gap"""
import re,sys,glob,pickle,numpy as np,shapely
import section as sec
D=sys.argv[1] if len(sys.argv)>1 else '../sdk-project/PackageSources/scene'; C,F=[],[]
for f in glob.glob(f'{D}/*.xml'):
    for alt,m in re.findall(r'<Polygon altitude="([^"]*)">(.*?)</Polygon>',open(f,encoding='utf-8').read(),re.S):
        g=np.array([(float(b),float(a)) for a,b in re.findall(r'lat="([-\d.]+)" lon="([-\d.]+)"',m)])
        if abs(g[0]-[139.7,35.79]).max()>.2: continue
        P=shapely.make_valid(shapely.Polygon(sec.loc(g)))
        if 'ExcludeTIN' in m: C.append(P)
        elif re.search(r'name="FlattenMode"[^>]*value="1"',m): F.append((P,float(alt)))
U=shapely.unary_union(C); shapely.prepare(U); L=pickle.load(open('tohoku_line.pkl','rb')); O=pickle.load(open('tohoku_over.pkl','rb'))+[(5139.,5222.,'HALL',0,0)]; bad=0
for d,k in zip('OT',L['tr']):
    p=k['p']; s=k['s']; q=np.arange(0,s[-1],.25); X=np.c_[np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])]; c=np.interp(q,s,k['c']); tun=k['tun'][np.clip((q/10).round().astype(int),0,len(s)-1)].astype(bool)
    t=np.gradient(X,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; miss=~np.all([shapely.contains_xy(U,*(X+l*o).T) for o in(-1.7,0,1.7)],axis=0)&~tun
    under=np.any([(c>=a-2)&(c<=b+2)&(c>0) for a,b,*_ in O],axis=0); e=np.flatnonzero(np.diff(np.r_[0,(miss&~under).astype(int),0]))
    for a,b in zip(e[::2],e[1::2]):
        if q[b-1]-q[a]<10 and abs(c[a]-5118)<15: continue                                                                # a few metres at the edge of a tunnel portal
        bad+=1; g=sec.geo(X[a:a+1])[0]; print('GAP track',d,f'{q[a]:.0f} - {q[b-1]+.25:.1f} m, line {c[a]:.0f}, {g[1]:.5f} {g[0]:.5f}')
    print('track',d,'open',round((~tun).sum()/4),'m, below known bridges',(miss&under).sum()/4,'m')
print(bad,'gaps'); sys.exit(bool(bad))
