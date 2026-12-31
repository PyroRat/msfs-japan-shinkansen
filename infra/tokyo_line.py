"""Tokyo station: the real, curved track layout (tracks 14 to 23) from OpenStreetMap. Run once per change, before place.py:
tokyo_line.py SEGMENTS.parquet   Overture rail segments around the station -> data/tokyo.json (tracks 14 to 23) and the first nodes of line.pkl
The centre line of the Tokaido Shinkansen runs in the middle between tracks 17 and 18. The number of nodes and everything from node JOIN on stay as they are, so route and module keep their length."""
import sys,json,pickle,numpy as np,pyarrow.parquet as pq,shapely
from scipy.ndimage import gaussian_filter1d as gf
import section as sec
LA,LO=35.681,139.7675; E2=.00669438; _s=np.sin(np.radians(LA))**2; KY=np.radians(1)*6378137.*(1-E2)/(1-E2*_s)**1.5; KX=np.radians(1)*6378137./np.sqrt(1-E2*_s)*np.cos(np.radians(LA))
def loc(g): g=np.asarray(g,float); return np.stack([(g[...,0]-LO)*KX,(g[...,1]-LA)*KY],-1)      # true metres around the station; the grid of the section is 0.7 % off here
def geo(p): p=np.asarray(p,float); return np.stack([p[...,0]/KX+LO,p[...,1]/KY+LA],-1)
JOIN=78; ZT=10.8                                                                      # ZT: rail height, measured on a screenshot: from the width of the gauge the tracks of the photogrammetry beside ours lie at 11 m (+-1)
NORTH=-440.; SOUTH=760.; STEP=5.
def arc(p): return np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
def frame(p): t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; return t,np.c_[-t[:,1],t[:,0]]
def main():
    L=pickle.load(open('line.pkl','rb')); S={}
    for r in pq.read_table(sys.argv[1]).to_pylist():
        if r['class']=='standard_gauge': c=loc(shapely.get_coordinates(shapely.from_wkb(r['geometry']))); S[r['id'][:8]]=c if c[0,1]>c[-1,1] else c[::-1]      # north to south
    old=loc(L['g'][:160]) if 'g0' not in L else loc(L['g0']); L.setdefault('g0',L['g'][:160].copy())
    W=lambda *k:np.vstack([S[x][(1 if i else 0):] for i,x in enumerate(k)]); X=lambda k,y:float(np.interp(-y,-S[k][:,1],S[k][:,0]))
    mid=np.array([[(X('fbc82d28',y)+X('c6d82ba3',y))/2,y] for y in np.arange(200,-241,-4.)]); d=mid[0]-mid[10]; d/=np.hypot(*d)
    P=np.vstack([mid[0]+d*np.arange(520,0,-4)[:,None],mid,old[62:]]); s=arc(P); u=np.arange(0,s[-1],2.); C=np.c_[np.interp(u,s,P[:,0]),np.interp(u,s,P[:,1])]
    C=np.c_[gf(C[:,0],12,mode='nearest'),gf(C[:,1],12,mode='nearest')]
    # --- nodes: backwards from JOIN in the 10 m grid of the section, the older nodes behind it stay
    def back(C,j,node):
        """C fine line (north to south) in section metres, node = fixed node number j; -> nodes 0..j-1, 10 m apart"""
        s=arc(C); a=C[:-1]; b=C[1:]-a; x=np.clip(((node-a)*b).sum(1)/(b*b).sum(1),0,1); f=np.hypot(*(a+b*x[:,None]-node).T); k=int(f.argmin()); s0=s[k]+x[k]*(s[k+1]-s[k]); print('  side step at the join',f[k].round(3)); u=s0-10.*np.arange(j,0,-1); return np.c_[np.interp(u,s,C[:,0]),np.interp(u,s,C[:,1])]
    M=sec.loc(geo(C)); old2=sec.loc(L['g0']); w=np.clip((np.arange(160)-62)/(JOIN-62),0,1)
    p=L['p'].copy(); p[:JOIN]=back(M,JOIN,old2[JOIN]); p[JOIN:160]=old2[JOIN:]
    ang=np.degrees(np.unwrap(np.arctan2(*np.diff(p[:140],axis=0).T))); print('largest change of direction per 10 m, new',abs(np.diff(ang)).max().round(2),'at',int(abs(np.diff(ang)).argmax()),'moved',[(i*10,np.hypot(*(p[i]-old2[i])).round(1)) for i in range(0,JOIN+4,8)])
    q=L['q']; t,left=frame(p); L.update(p=p,t=t,left=left,g=sec.geo(p))
    z=L['z'].copy(); L.setdefault('z_old',z[:200].copy()); z[:200]=L['z_old']; w=np.clip((np.arange(200)-72)/53,0,1); w=w*w*(3-2*w); zo=z[:200].copy(); zo[:125]=np.maximum(zo[:125],zo[125]); z[:200]=ZT*(1-w)+zo*w; L['z']=z; L['br']=L['br'].copy(); L['br'][:125]=True; print('height',z[90:140:5].round(2),'steepest',abs(np.diff(z[:200])).max().round(3))
    # --- the two running tracks
    for d,k in enumerate(L['tr']):
        n=len(k['s']); F=p[:170]+left[:170]*2.15*(1 if d==0 else -1); s=arc(F); u=np.arange(0,s[-1],1.); F=np.c_[np.interp(u,s,F[:,0]),np.interp(u,s,F[:,1])]; P0=k['p'].copy(); j=90
        e=F[0]-F[5]; F=np.vstack([F[0]+e*np.arange(6,0,-1)[:,None],F])                 # a little further behind the first node
        N=back(F,j,P0[j if d==0 else n-1-j]); k['p']=P0.copy()
        if d==0: k['p'][:j]=N; I=slice(0,j)
        else: k['p'][n-j:]=N[::-1]; I=slice(n-j,n)
        k['g']=sec.geo(k['p']); a=p[:200]; b=p[1:201]-a; end=q[-1]
        for i in range(*I.indices(n)): x=((k['p'][i]-a)*b).sum(1)/(b*b).sum(1); x=np.clip(x,-3,1); x[1:]=np.clip(x[1:],0,1); f=np.hypot(*(a+b*x[:,None]-k['p'][i]).T); m=int(f.argmin()); c=(m+x[m])*10; k['c'][i]=c if d==0 else end-c
        k['z']=k['z'].copy(); i=np.arange(200) if d==0 else np.arange(n-200,n); k['z'][i]=np.interp(k['c'][i] if d==0 else end-k['c'][i],q,z); w=np.hypot(*np.diff(k['p'],axis=0).T)[max(0,I.start-1):I.stop+1]; print('track',d,'spacing',w.min().round(3),w.max().round(3),'stop at',[(a,round(float(k['c'][j]) if d==0 else float(end-k['c'][j]),1)) for a,j in k['stops'] if a=='Tokyo'])
    # --- all ten tracks as side offset (+ = east) from the centre line, every STEP m
    f=np.arange(-NORTH/STEP*-1,SOUTH/STEP+1)*STEP; c2=loc(L['g'][:120]); e=c2[0]-c2[1]; e/=np.hypot(*e); ext=np.vstack([c2[0]+e*(-NORTH+40),c2]); qe=np.r_[NORTH-40,np.arange(120)*10.]; A=np.c_[np.interp(f,qe,ext[:,0]),np.interp(f,qe,ext[:,1])]; T,LF=frame(A)
    WM=W('a92725de','4b3aec34'); TR={14:W('a041fa28','a92725de'),15:W('4a0a16b6','a92725de'),16:W('cf87ed1d'),19:W('014fd262','c394b5aa'),20:W('ad044ad8','434e7f64'),21:W('ad044ad8','c58a220a'),22:W('d79723fa','e6fe97d4','641d8de7','a52b33cf'),23:W('e60d03e9','1309f630','c607bc7a')}
    O={}
    for k,c in TR.items():
        o=np.full(len(f),np.nan); c=c[(c[:,1]<760)&(c[:,1]>-900)]; ln=shapely.LineString(c); ray=shapely.linestrings(np.stack([A-LF*200,A+LF*200],1))
        for i,g in enumerate(shapely.intersection(ray,ln)):
            if g.is_empty: continue
            v=(shapely.get_coordinates(g)-A[i])@LF[i]; o[i]=v[abs(v).argmin()]
        i=np.flatnonzero(np.isfinite(o)); r=np.interp(np.arange(len(f)),i,o[i]); x=np.arange(len(f)); m=8                                   # straight on at both ends, so that smoothing does not bend them
        for lo,hi,a0,s_ in((0,i[0],i[0],-1),(i[-1]+1,len(f),i[-1],1)): r[lo:hi]=r[a0]+(x[lo:hi]-a0)*(r[a0]-r[a0-s_*m])/m*s_
        r=gf(r,3.,mode='nearest'); r[(x<i[0])|(x>i[-1])]=np.nan; O[k]=r
    O[17]=np.full(len(f),-2.15); O[18]=np.full(len(f),2.15)
    for k in(14,15,16): j=np.flatnonzero(O[k]>-2.3); O[k][f>200]=np.minimum(O[k][f>200],-2.15)
    O[19]=np.maximum(O[19],2.15)
    for a,b in((15,16),(21,22),(23,14)):                                               # tracks side by side without a platform: 4.3 m apart
        g=O[b]-O[a]; m=(O[a]+O[b])/2; w=np.nan_to_num(np.clip((6.2-g)/1.2,0,1)); w=np.where((f>520)|(f<-20),0,w); w=gf(w,2); O[a]=np.where(np.isfinite(g),O[a]*(1-w)+(m-2.15)*w,O[a]); O[b]=np.where(np.isfinite(g),O[b]*(1-w)+(m+2.15)*w,O[b])
    m=(O[22]+O[23])/2; w=np.clip((-f-190)/40,0,1); O[22]=O[22]*(1-w)+(m-2.15)*w; O[23]=O[23]*(1-w)+(m+2.15)*w       # open line to the north
    for i in range(0,len(f),10): print(int(f[i]),[None if np.isnan(O[k][i]) else round(float(O[k][i]),1) for k in(20,21,22,23,14,15,16,17,18,19)])
    json.dump(dict(f=f.tolist(),line=A.round(3).tolist(),track={str(k):[None if np.isnan(x) else round(float(x),3) for x in O[k]] for k in sorted(O)}),open('data/tokyo.json','w'),separators=(',',':')); pickle.dump(L,open('line.pkl','wb'))
if __name__=='__main__': main()
