"""Overture/OSM rail segments -> two directed track centre lines with tunnel / bridge flags"""
import sys,os,pyarrow.parquet as pq,shapely,numpy as np,heapq,collections,pickle
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../infra")); import section as sec; onmain=lambda n:any(x in n for x in sec.C["osm"])
from shapely.ops import substring
R=6371008.8
t=pq.read_table(sys.argv[1]).to_pylist(); nm=lambda r:(r['names'] or {}).get('primary') or ''
near=shapely.union_all([shapely.from_wkb(r['geometry']) for r in t if onmain(nm(r))]).buffer(.0012).union(shapely.Point(135.4985,34.7332).buffer(.006))
G=collections.defaultdict(list); n=0
for r in t:
    if r['class']!='standard_gauge': continue
    g=shapely.from_wkb(r['geometry']); main=onmain(nm(r))
    if not main and not ('新幹線' in nm(r) and g.within(near)): 
        if nm(r) or not g.within(near): continue
    P=np.array(g.coords); dP=np.diff(P,axis=0); seg=np.r_[0,np.cumsum(np.hypot(dP[:,0]*np.cos(np.radians(P[:-1,1])),dP[:,1]))]; L=seg[-1]   # connector 'at' is a length share
    fl=[(b['between'] or [0,1],v) for b in (r['rail_flags'] or []) for v in b['values'] if v in('is_tunnel','is_bridge')]
    C=sorted(r['connectors'],key=lambda c:c['at']); n+=1
    for a,b in zip(C[:-1],C[1:]):
        G[a['connector_id']].append((b['connector_id'],P,seg,a['at'],b['at'],fl,main))
for k in list(G):
    for b,P,seg,a0,a1,fl,m,*z in list(G[k]):
        if z: continue
        if a1>a0: G[b].append((k,P,seg,a0,a1,fl,m,1))
print(n,'segments',len(G),'nodes')
pos={}
for k,v in G.items():
    for b,P,seg,a0,a1,*z in v:
        if len(z)>2: continue
        f=lambda q:(np.interp(q*seg[-1],seg,P[:,0]),np.interp(q*seg[-1],seg,P[:,1])); pos[k]=f(a0); pos[b]=f(a1)
def path(src,dst):
    D={s:0 for s in src}; prev={}; Q=[(0,s) for s in src]; heapq.heapify(Q); dst=set(dst)
    while Q:
        d,k=heapq.heappop(Q)
        if d>D[k]: continue
        if k in dst: 
            o=[]
            while k in prev: k,e=prev[k]; o.append(e)
            return o[::-1]
        for e in G.get(k,[]):
            w=(e[4]-e[3])*e[2][-1]*(1 if e[6] else 6)*(40 if len(e)>7 else 1)
            if d+w<D.get(e[0],9e9): D[e[0]]=d+w; prev[e[0]]=(k,e); heapq.heappush(Q,(d+w,e[0]))
    print('no path; furthest',min((pos[k] for k in D),key=lambda p:p[0]),max((pos[k] for k in D),key=lambda p:p[0]))
nr=lambda lon,lat,r:[k for k,p in pos.items() if np.hypot(p[0]-lon,p[1]-lat)<r]
if sec.NAME=='tokaido': A=nr(139.7690,35.6828,.0018); B=nr(135.4955,34.7330,.0022)
else: x0,x1,y0,y1=sec.C['b']; mn={k for k,v in G.items() for e in v if e[6]}; A=[k for k in nr(*sec.C['a']) if k in mn]; B=[k for k in mn if x0<pos[k][0]<x1 and y0<pos[k][1]<y1]
print(len(A),len(B))
out={}
for name,s,d in(('down',A,B),('up',B,A)):
    e=path(s,d)
    if not e: continue
    P=[];F=[]
    revd=0
    for _,Q,seg,a0,a1,fl,*z in e:
        m=seg/seg[-1]; q=np.unique(np.r_[a0,m[(m>a0)&(m<a1)],a1]+0)
        c=np.c_[np.interp(q,m,Q[:,0]),np.interp(q,m,Q[:,1])]; 
        ff=[sum((1 if v=='is_tunnel' else 2) for (x,y),v in fl if x-1e-9<=(q[i]+q[i+1])/2<=y+1e-9) for i in range(len(q)-1)]
        if len(z)>1: c=c[::-1]; ff=ff[::-1]; revd+=(a1-a0)*seg[-1]*100; print('  reversed',c[0],c[-1])
        P+=list(c[:-1]); F+=ff; last=c[-1]
    P.append(last); F.append(0); P=np.array(P); F=np.array(F)
    k=np.r_[True,np.hypot(*np.diff(P,axis=0).T)>1e-8]; P,F=P[k],F[k]
    la=np.radians(P[:,1]); ds=np.hypot(np.diff(P[:,0])*np.cos(la[:-1]),np.diff(P[:,1]))*np.pi/180*R
    print(name,len(P),'km',ds.sum()/1e3,'max gap m',ds.max(),'tunnel km',ds[(F[:-1]&1)>0].sum()/1e3,'bridge km',ds[(F[:-1]&2)>0].sum()/1e3, P[0],P[-1]); out[name]=(P,F)
pickle.dump(out,open(os.path.basename(sec.C['route']),'wb'))
