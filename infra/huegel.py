"""banks of neighbouring railways and roads beside the viaducts: the simulator shows them as bare lumps. -> huegel.pkl [(polygon, ground height)]
Only narrow banks that run along the line and have low ground on both sides; they are lowered to that ground, so houses beside them keep their height."""
import pickle,os,numpy as np
from scipy.ndimage import median_filter
import section as sec
L=pickle.load(open(sec.f('line.pkl'),'rb')); PL=pickle.load(open(sec.f('place.pkl'),'rb')); p,q=L['p'],L['q']; M=111195.;C0=sec.C0; END=q[-1]
at=lambda s:np.c_[np.interp(s,q,p[:,0]),np.interp(s,q,p[:,1])]
src=open('line.py',encoding='utf-8').read(); nt={}; exec("import os,io,urllib.request,urllib.error,concurrent.futures as cf,numpy as np\nfrom PIL import Image\nSRC='gsi'\n"+src[src.index('# ---- terrain'):src.index('z0=ground(g)')],nt)
s=np.arange(5.,END-5,10); c=at(s); t=at(s+4)-at(s-4); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]
via=np.zeros(len(s),bool)
for a,b,k in PL['spans']:
    if k=='Viaduct': via[(s>=a)&(s<b)]=True
O=np.arange(-105.,106,3); I=np.flatnonzero(via); Q=(c[I][:,None]+l[I][:,None]*O[None,:,None]).reshape(-1,2)
if os.path.exists(sec.f('quer.npy')) and np.load(sec.f('quer.npy'),mmap_mode='r').shape==(len(I),len(O)): D=np.load(sec.f('quer.npy'))
else: D=nt['ground'](np.c_[Q[:,0]/C0/M+sec.LO,Q[:,1]/M+sec.LA]).reshape(len(I),len(O)); np.save(sec.f('quer.npy'),D)
base=np.percentile(D,35,axis=1); base=median_filter(base,5); B=(D-base[:,None])>1.5
Z=np.full((len(s),3),np.nan); Z[I,2]=base
for r,i in enumerate(I):                                                               # narrow bank closest to the line in each cross-section
    e=np.flatnonzero(np.diff(np.r_[0,B[r].astype(int),0])); best=None
    for a,b in zip(e[::2],e[1::2]):
        if a==0 or b==len(O): continue                                                 # no low ground on one of the sides
        if (b-a)*3>75 or O[a]>36 or O[b-1]<-36 or D[r][a:b].max()-base[r]>11: continue
        lo=min(D[r][max(0,a-4):a]) ; hi=min(D[r][b:b+4])
        if abs(lo-hi)>1.5 or D[r][a:b].max()-max(lo,hi)<1.8: continue
        d=max(0,O[a],-O[b-1])
        if best is None or d<best[0]: best=(d,O[a],O[b-1],max(lo,hi))
    if best: Z[i]=best[1:]
F=[];i=0;km=0
while i<len(s):
    if np.isnan(Z[i,0]): i+=1; continue
    j=i
    while j+1<len(s) and not np.isnan(Z[j+1,0]) and min(Z[j+1,1],Z[j,1])-max(Z[j+1,0],Z[j,0])>=0 and abs(Z[j+1,0]-Z[j,0])<16 and abs(Z[j+1,1]-Z[j,1])<16: j+=1
    if j-i>=9:                                                                         # at least 100 m along the line, so no levees or roads that only cross it
        km+=(j-i+1)/100; a=i
        while a<=j:
            b=a
            while b<j and b-a<9 and np.ptp(Z[a:b+2,2])<.5: b+=1
            k=np.arange(a,b+1); lo=np.maximum(Z[k,0]-3,-66);hi=np.minimum(Z[k,1]+3,66); ss=np.r_[s[a]-5.5,s[k],s[b]+5.5]; lo=np.r_[lo[0],lo,lo[-1]];hi=np.r_[hi[0],hi,hi[-1]]
            C=at(ss); T=at(ss+4)-at(ss-4); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.c_[-T[:,1],T[:,0]]; F.append((np.vstack([C+N*hi[:,None],(C+N*lo[:,None])[::-1]]),float(np.median(Z[k,2])),(float(s[a]),float(s[b])))); a=b+1
    i=j+1
pickle.dump(F,open(sec.f('huegel.pkl'),'wb')); print(len(I)/100,'km Viadukt,',len(F),'Flaechen,',round(km,1),'km')
x=np.array([(136.87412-sec.LO)*C0*M,(35.18244-sec.LA)*M]); k=int(np.argmin(np.hypot(*(c-x).T))); print('Stelle s',s[k],'Abstand',np.hypot(*(c[k]-x)))
for m in range(k-30,k+31,6):
    r=np.searchsorted(I,m); print(int(s[m]),via[m],Z[m].round(1),D[r].round(0).astype(int)[::2] if via[m] else '')
S0=[(a/1000,b/1000) for _,_,(a,b) in F]; print('je 25 km',np.histogram([a for a,b in S0],np.arange(0,540,25))[0]); print('Hoehe ueber Grund, Breite:',np.nanpercentile((Z[:,1]-Z[:,0]),[5,50,95]))
from shapely.geometry import Polygon,Point                                           # nothing that touches the banks, stations or tunnels of our own line
from shapely.strtree import STRtree
t=STRtree([Point(o[1],o[2]).buffer(20) for o in PL['obj'] if not any(k in o[0] for k in('Viaduct','Gate','Sign'))]); K=[f for f in F if not len(t.query(Polygon(f[0]),predicate='intersects'))]; pickle.dump(K,open(sec.f('huegel.pkl'),'wb')); print('bleiben',len(K))
