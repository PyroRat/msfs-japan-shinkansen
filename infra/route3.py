"""line.pkl + sanyo_line.pkl + hakata_line.pkl -> ../drive/run/n700s_route.bin (N7R4), n700s_bahnhof.txt and ../efb/strecke.json. Run it after place.py of every section.
Track: position, height, speed limit, tunnel flag every 10 m. Stations: stopping node, flags (1 every train stops, 2 stopping trains use the side track), platform range along the track.
The nodes of the older section are taken over as they are, because the platform gates stand at them; the new one goes on in the same 10 m grid."""
import sys,pickle,struct,json,numpy as np
sys.setrecursionlimit(20000)
STEP=10.; SEC=[pickle.load(open(f,'rb')) for f in('line.pkl','sanyo_line.pkl','hakata_line.pkl')]; T=[]
def part(L,d):
    k=L['tr'][d]; END=L['q'][-1]; at=lambda e:float(np.interp(e,k['c'],k['s'])); S=[]; old=dict(k['stops'])
    for x in(L['stn'] if d==0 else L['stn'][::-1]):
        e=x['c'] if d==0 else END-x['c']; node=int(round(at(e+187.5)/STEP)); assert old.get(x['name'],node)==node; S.append((x['name'],node,(x['type']=='S')|(0 if x['near'] else 2),at(e-x['mod']*12.5),at(e+x['mod']*12.5)))
    return k,S
for d in(0,1):
    P=[part(L,d) for L in(SEC if d==0 else SEC[::-1])]; N=np.cumsum([0]+[len(k['s']) for k,_ in P]); g,z,v,tun=[np.concatenate([k[c] for k,_ in P]) for c in('g','z','v','tun')]
    S=[(a,n+n0,f,lo+n0*STEP,hi+n0*STEP) for (_,Q),n0 in zip(P,N) for a,n,f,lo,hi in Q]; v=v.astype(float)
    for i in range(1,len(v)): v[i]=min(v[i],np.sqrt(v[i-1]**2+2*max(.65*(1-(v[i-1]/95)**1.5),.12)*STEP))              # speeding up and braking across the seam
    for i in range(len(v)-2,-1,-1): v[i]=min(v[i],np.sqrt(v[i+1]**2+2*.6*STEP))
    w=np.hypot(np.diff(g[:,0])*np.cos(np.radians(g[:-1,1])),np.diff(g[:,1]))*111195.; J=[slice(n-20,n+20) for n in N[1:-1]]; print('track',d,len(z),'nodes, seams',N[1:-1],'spacing there',[(w[j].min().round(2),w[j].max().round(2)) for j in J],'height steps',[abs(np.diff(z))[j].max().round(3) for j in J],'all',w.min().round(2),w.max().round(2)); assert 9.7<w.min() and w.max()<10.3
    T.append((g,z,v,tun,S))
# tracks 3 and 4: Tohoku Shinkansen, to Omiya and to Tokyo. They run on into both stations, every train stops everywhere
for k in pickle.load(open('tohoku_line.pkl','rb'))['tr']:
    v=k['v'].astype(float); S=[(a,n,1,float(lo*STEP),float(hi*STEP)) for (a,n),(lo,hi) in zip(k['stops'],k['plat'])]; T.append((k['g'],k['z'],v,k['tun'],S))
with open('../drive/run/n700s_route.bin','wb') as f:
    f.write(b'N7R4'+struct.pack('<i',len(T)))
    for g,z,v,tun,S in T:
        f.write(struct.pack('<ifi',len(z),STEP,len(S)))
        for a,n,b,lo,hi in S: f.write(struct.pack('<24siiff',(a.encode(),len(a)<24 or 1/0)[0],n,int(b),lo,hi))
        f.write(np.round(g[:,1]*1e7).astype('<i4').tobytes()+np.round(g[:,0]*1e7).astype('<i4').tobytes()+z.astype('<f4').tobytes()+v.astype('<f4').tobytes()+tun.astype('u1').tobytes()); print([(a,n,int(b)) for a,n,b,_,_ in S])
# --- platform pieces for lamps and station sound: name, type, position, heading. The Side type has the same lamps as Near.
F='../drive/run/n700s_bahnhof.txt'; import os,importlib,section as sec; new=[]; X=[]
for name,Lk in zip(('sanyo','hakata'),SEC[1:]):
    os.environ['SECTION']=name; importlib.reload(sec); O=pickle.load(open(sec.f('place.pkl'),'rb'))['obj']; X+=Lk['stn']
    for n,x,y,z,h,*_ in O:
        if n.startswith('TKD_Station_'): st=min(Lk['stn'],key=lambda a:np.hypot(*(Lk['p'][int(a['c']/STEP)]-(x,y)))); o,a=sec.geo((x,y)); new.append(f"{st['name']} {'Far' if n.endswith('Far') else 'Near'} {a:.8f} {o:.8f} {z:.3f} {(h+sec.turn(x,y))%360:.4f}")
own={x['name'] for x in X}; old=[l for l in open(F,encoding='utf-8').read().splitlines() if l.split(' ')[0] not in own|{'Tokyo','Shinagawa'}]; os.environ['SECTION']='tokaido'; importlib.reload(sec); import tokyo,shinagawa; old=old[:1]+tokyo.lamps()+shinagawa.lamps()+old[1:]; short=lambda l:l if l[0]=='#' else '%s %s %.7f %.7f %.2f %.2f'%(*l.split()[:2],*map(float,l.split()[2:])); old,new=[[short(l) for l in x] for x in(old,new)]; open(F,'w',encoding='utf-8',newline='\n').write('\n'.join(old+new)+'\n'); print(len(old)-1,'+',len(new),'platform pieces')
# --- map of the EFB app: the older section stays, the new one is added with as few points as 12 m of error allow
F='../efb/strecke.json'; R=json.load(open(F)); g,_,_,_,S=T[0]; k=[a for a,*_ in S].index('Shin-Osaka'); a,b=S[k][1],S[-1][1]; G=g[a:b+1]; Q=np.c_[(G[:,0]-G[0,0])*np.cos(np.radians(34.3)),G[:,1]-G[0,1]]*sec.M
def thin(i,j):
    if j-i<2: return []
    d=Q[j]-Q[i]; e=abs((Q[i+1:j,0]-Q[i,0])*d[1]-(Q[i+1:j,1]-Q[i,1])*d[0])/max(np.hypot(*d),1e-9); m=int(e.argmax())+i+1; return thin(i,m)+[m]+thin(m,j) if e.max()>12 else []
r=lambda p:[round(float(p[1]),5),round(float(p[0]),5)]; i=next(i for i,x in enumerate(R['s']) if x[0]=='Shin-Osaka'); end=R['s'][i][1:]; R['p']=R['p'][:R['p'].index(end)+1]+[r(G[m]) for m in thin(0,len(G)-1)+[len(G)-1]]; R['s']=R['s'][:i+1]+[[n,*r(g[m])] for n,m,*_ in S[k+1:]]
# the Tohoku line is a line of its own ('q'), its stations follow after Hakata
g,_,_,_,S=T[2]; a,b=S[0][1],S[-1][1]; G=g[a:b+1]; Q=np.c_[(G[:,0]-G[0,0])*np.cos(np.radians(35.8)),G[:,1]-G[0,1]]*sec.M; R['q']=[r(G[m]) for m in [0]+thin(0,len(G)-1)+[len(G)-1]]; R['s']+=[[n,*r(g[m])] for n,m,*_ in S[1:]]
open(F,'w',newline='\n').write(json.dumps(R,separators=(',',':'))); print('map',len(R['p']),'+',len(R['q']),'points',len(R['s']),'stations')
