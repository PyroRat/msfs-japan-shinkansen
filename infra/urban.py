"""share of built-up ground beside the line from the GSI standard map (building colour), every 100 m -> urban.pkl"""
import io,os,math,pickle,urllib.request,concurrent.futures as cf,numpy as np
from PIL import Image
import section as sec
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,q=L['p'],L['q']; M=111195.;C0=sec.C0; Z=16; os.makedirs('gsimap',exist_ok=True)
s=np.arange(50.,q[-1],100); P=np.c_[np.interp(s,q,p[:,0]),np.interp(s,q,p[:,1])]
def px(P):
    lo=P[:,0]/C0/M+sec.LO; la=np.radians(P[:,1]/M+sec.LA); n=256*2**Z; return np.c_[(lo+180)/360*n,(1-np.log(np.tan(la)+1/np.cos(la))/math.pi)/2*n]
g=np.arange(-150,151,6.); gx,gy=np.meshgrid(g,g); r=gx**2+gy**2<150**2; off=np.c_[gx[r],gy[r]]
Q=np.concatenate([px(c+off) for c in P]).astype(int); T=sorted(set(map(tuple,np.unique(Q//256,axis=0)))); print(len(T),'tiles')
def get(t):
    f=f'gsimap/{t[0]}_{t[1]}.png'
    if not os.path.exists(f):
        for k in range(3):
            try: open(f,'wb').write(urllib.request.urlopen(f'https://cyberjapandata.gsi.go.jp/xyz/std/{Z}/{t[0]}/{t[1]}.png',timeout=15).read()); break
            except Exception as e: err=e
        else: return t,None
    return t,np.asarray(Image.open(f).convert('RGB'))
with cf.ThreadPoolExecutor(8) as ex: I=dict(ex.map(get,T))
print('missing',sum(v is None for v in I.values())); big={t:v for t,v in I.items() if v is not None}
C=np.zeros((len(Q),3),int)
for t in big: m=(Q[:,0]//256==t[0])&(Q[:,1]//256==t[1]) if 0 else None
key=(Q[:,0]//256)*100000+Q[:,1]//256; o=np.argsort(key,kind='stable'); ks,st=np.unique(key[o],return_index=True); st=np.r_[st,len(o)]
for k,a,b in zip(ks,st[:-1],st[1:]):
    v=big.get((k//100000,k%100000)); j=o[a:b]
    if v is not None: C[j]=v[Q[j,1]%256,Q[j,0]%256]
u,c=np.unique(C.reshape(-1,3),axis=0,return_counts=True); i=np.argsort(-c)[:14]; print([(tuple(u[k]),round(c[k]/len(C),3)) for k in i])
pickle.dump(dict(s=s,C=C.reshape(len(s),-1,3).astype(np.uint8)),open(sec.f('urban_raw.pkl'),'wb'))
R,G,B=[C[:,k].reshape(len(s),-1) for k in range(3)]; f=((R>235)&(R-B>45)&(G>110)&(G<245)&~((G>225)&(B<120))).mean(1); f=np.convolve(f,np.ones(7)/7,'same'); c=f>.12      # buildings are drawn in orange
def runs(m): e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); return zip(e[::2],e[1::2])
for a,b in list(runs(~c)):
    if b-a<6 and a>0 and b<len(c): c[a:b]=True                                          # no change of surface for short gaps or lone hamlets
for a,b in list(runs(c)):
    if b-a<8: c[a:b]=False
pickle.dump(dict(s=s,city=c),open(sec.f('urban.pkl'),'wb')); print('city km',c.sum()/10,'runs',len(list(runs(c)))); print(''.join('#' if x else '.' for x in c[::10]))
