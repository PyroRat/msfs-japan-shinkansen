"""Ways into the platforms of Tokyo: for every platform and direction the nodes of the route that differ from the usual track -> ../drive/run/n700s_gleise.bin (N7G1). Needs infra/data/tokyo.json and the route file.
Tokaido: track 0 (to Hakata) usually leaves platform 18, track 1 arrives at 17. Tohoku: track 2 leaves platform 21, track 3 arrives at 22. All other platforms get a way of their own."""
import struct,json,os,numpy as np
from scipy.ndimage import gaussian_filter1d as gf
H=os.path.dirname(os.path.abspath(__file__)); STEP=10.
def route(f=H+'/../drive/run/n700s_route.bin'):
    b=open(f,'rb').read(); o=8; T=[]
    for _ in range(struct.unpack_from('<i',b,4)[0]):
        n,_,ns=struct.unpack_from('<ifi',b,o); o+=12; st=[]
        for i in range(ns): a=struct.unpack_from('<24siiff',b,o); o+=40; st.append((a[0].rstrip(b'\0').decode(),)+a[1:])
        r=lambda t,k:np.frombuffer(b,t,n,o+k*n); T.append(dict(st=st,n=n,la=r('<i4',0)*1e-7,lo=r('<i4',4)*1e-7,z=r('<f4',8).astype(float),v=r('<f4',12).astype(float),tun=r('u1',16))); o+=17*n
    return T
T=route(); LA,LO=35.681,139.7675; _e=.00669438; _s=np.sin(np.radians(LA))**2; KY=np.radians(1)*6378137.*(1-_e)/(1-_e*_s)**1.5; KX=np.radians(1)*6378137./np.sqrt(1-_e*_s)*np.cos(np.radians(LA))
xy=lambda t,i:np.c_[(t['lo'][i]-LO)*KX,(t['la'][i]-LA)*KY]; arc=lambda p:np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; sm=lambda u:(lambda u:u*u*(3-2*u))(np.clip(u,0,1))
D=json.load(open(H+'/../infra/data/tokyo.json')); F=np.array(D['f']); A=np.array(D['line']); _t=np.gradient(A,axis=0); _t/=np.hypot(*_t.T)[:,None]; LF=np.c_[-_t[:,1],_t[:,0]]; O={int(k):np.array([np.nan if x is None else x for x in v]) for k,v in D['track'].items()}
def off(k,end,sign):
    """side offset of track k; where it ends it runs over into the track it joins"""
    o=O[k].copy(); i=np.flatnonzero(np.isfinite(o)); j=i[-1] if sign>0 else i[0]; e=O[end]; x=np.arange(len(F)); g=o[j]-e[j]; w=1-sm((F-F[j])*sign/60.); m=(x-j)*sign>0; o[m]=e[m]+g*w[m]; k0=i[0] if sign>0 else i[-1]; m=(x-k0)*sign<0; o[m]=o[k0]; return o
fine=lambda P,d=1.:(lambda s:(lambda u:np.c_[np.interp(u,s,P[:,0]),np.interp(u,s,P[:,1])])(np.arange(0,s[-1],d)))(arc(P))
def way(d,g):
    """points from behind the platform to the open line, and the place on it where the middle of a train stands"""
    so=d<2
    if so:
        # both running tracks from node to node, from north to south; behind f = 690 the platform tracks have joined the western or the eastern one
        dn,up=fine(xy(T[0],slice(0,600))),fine(xy(T[1],slice(None,-600,-1))); own,to=(dn,dn if d==0 else up) if g>=18 else (up,dn if d==0 else up)
        m=(F>=20)&(F<=690); P=A[m]+LF[m]*off(g,17 if g<18 else 18,1)[m][:,None]; a=own[np.hypot(*(own-P[-1]).T).argmin()+3:]; near=to[np.array([np.hypot(*(to-q).T).argmin() for q in a[:400]])]; w=sm(np.arange(400)/110.)[:,None]; a=np.vstack([a[:400]*(1-w)+near*w,to[np.hypot(*(to-near[-1]).T).argmin()+1:]])
    else:
        m=(F<=520)&(F>=-430); o=off(g,22 if g<23 else 23,-1); w=sm((-232-F)/69.); tgt=O[22 if d==2 else 23]; o=o*(1-w)+tgt*w; P=(A+LF*o[:,None])[m][::-1]; ln=fine(xy(T[2],slice(0,700)) if d==2 else xy(T[3],slice(None,-700,-1))); a=ln[np.hypot(*(ln-P[-1]).T).argmin()+3:]
    P=fine(np.vstack([P,a])); P=np.c_[gf(P[:,0],6,mode='nearest'),gf(P[:,1],6,mode='nearest')]; return fine(P,.05)
def middle(d,g,P):
    """gates stand at 17, 18, 21 and 22 already, the neighbouring tracks stop beside them"""
    k={14:246.5,15:246.5}.get(g)
    if k is None:
        r={16:1,17:1,18:0,19:0,20:2,21:2,22:3,23:3}[g]; t=T[r]; s=next(s for s in t['st'] if s[0]=='Tokyo'); c=(15 if r<2 else 9)*12.5; x=(s[1]*STEP-c)/STEP; i=int(x); q=xy(t,[i,i+1]); q=q[0]+(q[1]-q[0])*(x-i)
    else: q=A[np.abs(F-k).argmin()]+LF[np.abs(F-k).argmin()]*O[g][np.abs(F-k).argmin()]
    return arc(P)[np.hypot(*(P-q).T).argmin()]
def nodes(d,g):
    P=way(d,g); s=arc(P); t=T[d]; n=t['n']; nd=next(x[1] for x in t['st'] if x[0]=='Tokyo'); half=(15 if d<2 else 9)*12.5; out=d in(0,2); B=arc(P)
    idx=(lambda j:j) if out else (lambda j:n-1-j); k=nd if out else n-1-nd; head=middle(d,g,P)+(half if out else -half)        # k: nodes between the end of the track and the head of the train; P runs away from the station
    J=345; join=xy(t,[idx(J)])[0]; u=s[np.hypot(*(P-join).T).argmin()]; e=float(np.hypot(*(P-join).T).min()); assert e<.6,(d,g,e)
    x0=k if out else k+2*int(half/5); uf=head+(x0-k)*STEP; r=(u-uf)/((J-x0)*STEP)                                       # beside the platform exactly 10 m, the difference in length is spread over the next kilometres
    j=np.arange(J); w=np.where(j<=x0,head+(j-k)*STEP,uf+(j-x0)*STEP*r); lo=w<0; Q=np.c_[np.interp(w,s,P[:,0]),np.interp(w,s,P[:,1])]; dirv=P[0]-P[100]; dirv/=np.hypot(*dirv); Q[lo]=P[0]+dirv*(-w[lo])[:,None]
    print(f'track {d} platform {g}: step side ways at the join {e:.2f} m, spacing x{r:.4f}, middle {head-half*(1 if out else -1):.0f} m'); i=np.array([idx(a) for a in j]); z=t['z'][i]; o=np.argsort(i); return int(i[o][0]),Q[o],z[o]
if __name__=='__main__':
    R=[]
    for d,G in((0,(14,15,16,17,19)),(1,(14,15,16,18,19)),(2,(20,22,23)),(3,(20,21,23))):
        for g in G: R.append((d,g)+nodes(d,g))
    with open(H+'/../drive/run/n700s_gleise.bin','wb') as f:
        f.write(b'N7G1'+struct.pack('<i',len(R)))
        for d,g,a,Q,z in R: f.write(struct.pack('<iiii',d,g,a,len(Q))+np.round((Q[:,1]/KY+LA)*1e7).astype('<i4').tobytes()+np.round((Q[:,0]/KX+LO)*1e7).astype('<i4').tobytes()+z.astype('<f4').tobytes())
        print(f.tell(),'bytes')
    # trains that leave and trains that arrive at the same platform have to stand at the same place
    for g in range(14,24):
        C=[]
        for d in((0,1) if g<20 else (2,3)):
            e=next((x for x in R if x[:2]==(d,g)),None); t=T[d]; nd=next(x[1] for x in t['st'] if x[0]=='Tokyo'); m=nd-(15 if d<2 else 9)*1.25; X=xy(t,slice(None)).copy()
            if e: X[e[2]:e[2]+len(e[3])]=e[3]
            i=int(np.floor(m)); C.append(X[i]+(X[i+1]-X[i])*(m-i)); w=np.hypot(*np.diff(X,axis=0).T); hd=np.unwrap(np.arctan2(*np.diff(X,axis=0).T)); s=slice(0,500) if d in(0,2) else slice(-500,None); print(g,d,'spacing',w[s].min().round(3),w[s].max().round(3),'bend per 10 m, degrees',np.degrees(np.abs(np.diff(hd))[s][2:-2]).max().round(2),end='  ')
        print('apart',np.hypot(*(C[0]-C[1])).round(2))
