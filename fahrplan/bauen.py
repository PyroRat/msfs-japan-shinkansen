"""zuege.json + route -> ../drive/run/n700s_fahrplan.txt: the trains of a weekday (0) and of a Saturday, Sunday (1), to the second.
The public timetable only knows minutes. Within them a linear programme chooses the seconds, and the times at stations without a stop, so that trains keep their distance, overtake only in stations and never share a platform or a crossing.
Then arrivals are tied to departures: a train that arrives at the platform from which the next one leaves stays and turns round. Otherwise it leaves the station empty, and the departing train comes in empty.
Line of the file: T day direction kind number from to | stop: station:arrival:departure:platform:track | passing: station:time | then '>direction:index' or '<direction:index' = the same train set goes on as / comes from
track: 1 side track, 2 main track of the line to Hakata or Omiya, 3 main track, 4 side track of the other line, 5 track 24 of Shinagawa, 14 to 23 platform of Tokyo, 30 to 37 platform 20 to 27 of Shin-Osaka, 40 to 45 platform 11 to 16 of Hakata. Station -1 = place on the open line (arrival field: node) where empty trains come and go."""
import json,sys,os,re,collections,numpy as np
from scipy.optimize import linprog
from scipy import sparse as sp
import gleise; H=gleise.H; T=gleise.T; STEP=10.; ACC,BRK,VLOOP,THROAT=.65,.6,20.,150.
KINDS='Nozomi Hikari Kodama Mizuho Sakura Tsubame Hayabusa Yamabiko Nasuno Empty'.split(); ST=[[s[0] for s in t['st']] for t in T]; NODE=[[s[1] for s in t['st']] for t in T]; FLAG=[[s[2] for s in t['st']] for t in T]
far=lambda d,j:bool(FLAG[d][j]&2)
# real platform -> track of the scenery. Large stations have four tracks here, the real ones more; Shin-Osaka and Hakata have all of them (infra/shinosaka.py, infra/hakata.py)
NR={'Shinagawa':{23:2,24:5,21:3,22:3},'Shin-Yokohama':{1:4,2:3,3:2,4:1},'Nagoya':{14:4,15:3,16:2,17:1},'Kyoto':{11:4,12:3,13:2,14:1},'Shin-Osaka':{p:p+10 for p in range(20,28)},'Okayama':{24:4,23:3,22:2,21:1},'Hiroshima':{14:4,13:3,12:2,11:1},'Kokura':{11:1,12:2,13:3,14:4},'Hakata':{p:p+29 for p in range(11,17)},'Atami':{6:2,7:3},'Mishima':{5:2,6:3}}
def main(name,d): return (34,35)[d%2] if name=='Shin-Osaka' else (44,43)[d%2] if name=='Hakata' else 2+d%2                   # running track
def track(d,name,p,j):
    if name=='Tokyo': return int(p) if p else {0:18,1:17,2:21,3:22}[d]
    if name in('Ueno','Omiya','Shin-Kobe'): return 2+d%2
    if far(d,j): return 1 if d%2==0 else 4
    return NR.get(name,{}).get(int(p) if p else -1,main(name,d))
# ---- running times. base: speed limits without the stops that every train makes, as in drive/fahrplan.h
def accel(v,up=True):
    v=v.tolist()
    for i in range(1,len(v)): u=v[i-1]; w=(u*u+2*max(ACC*(1-(u/95)**1.5),.12)*STEP)**.5; v[i]=min(v[i],w)
    for i in range(len(v)-2,-1,-1): w=(v[i+1]**2+2*BRK*STEP)**.5; v[i]=min(v[i],w)
    return np.array(v)
BASE=[]
for d,t in enumerate(T):
    v=t['v'].copy(); x=t['lo']*np.cos(np.radians(t['la'])); y=t['la']; w=10; n=t['n']; i=np.arange(n); a,b=np.clip(i-w,0,n-1),np.clip(i+w,0,n-1); x1,y1,x2,y2=x-x[a],y-y[a],x[b]-x,y[b]-y; bend=abs(np.arctan2(x1*y2-y1*x2,x1*x2+y1*y2))/((b-a)*STEP/2); cap=np.minimum(110/3.6,np.sqrt(1.2/np.maximum(bend,1e-5)))
    for nd,f in zip(NODE[d][1:-1],FLAG[d][1:-1]):
        if f&1:
            for s in(-1,1):
                k=nd+(s>0)
                while 0<k<n-1 and v[k]<110/3.6: v[k]=max(v[k],cap[k]); k+=s
    for nd in(NODE[d][0],NODE[d][-1]):                                                # also at both ends, the legs brake by themselves
        for k in range(max(0,nd-320),min(n,nd+320)): v[k]=max(v[k],min(cap[k],110/3.6))
    BASE.append(v)
LEG={}; MORE=(0,0,55,15,30)                                                               # nodes that a slow way is longer than the usual side track: 2 Tokyo, 3 swing of Shin-Osaka, 4 with the crossing behind it
def leg(d,a,b,la,lb,sa=True,sb=True):
    """running time from node a to every node up to b; la, lb: the train uses a side track there; sa, sb: it stands there"""
    k=(d,a,b,la,lb,sa,sb)
    if k not in LEG:
        v=BASE[d][a:b+1].copy(); m=int((THROAT+50)/STEP)
        if la: v[:m+(40 if d<2 else 25)+MORE[la]]=np.minimum(v[:m+(40 if d<2 else 25)+MORE[la]],VLOOP)
        if lb: q=m+41+MORE[lb]; v[-q:]=np.minimum(v[-q:],VLOOP)
        if sa: v[0]=0
        if sb: v[-1]=0
        v=accel(v); LEG[k]=np.r_[0,np.cumsum(2*STEP/np.maximum(.5,v[1:]+v[:-1]))]
    return LEG[k]
def slow(d,j,k):
    n=ST[d][j]
    if k>=30: return 0 if k==main(n,d) else 3 if DNSIDE(k)==(d==0) else 4
    return 2 if n=='Tokyo' and k not in(17,18,21,22) else int(k not in(2,3,17,18,21,22))
WAY={}
def ways():
    import struct; b=open(H+'/../drive/run/n700s_gleise.bin','rb').read(); o=8
    for _ in range(struct.unpack_from('<i',b,4)[0]): d,g,f,k=struct.unpack_from('<4i',b,o); o+=16; WAY[d,g]=(f,np.frombuffer(b,'<i4',k,o)*1e-7,np.frombuffer(b,'<i4',k,o+4*k)*1e-7); o+=12*k
SOS={30:45.,31:38.5,32:23.2,33:19.,34:2.15,35:-2.15,36:-16.,37:-21.,40:-28.2,41:-15.75,42:-11.25,43:-2.15,44:2.15,45:11.25}      # Shin-Osaka and Hakata, the numbers of infra/shinosaka.py and infra/hakata.py
DNSIDE=lambda k:k<35 if k<40 else k>43                                                    # leaves the running track away from Tokyo
OFF={1:15.75,2:2.15,3:-2.15,4:-15.75,5:23.7}
def path(d,name,k,out):
    """-> node numbers, x, y of the way a train takes out of (into) a station"""
    t=T[d]; j=ST[d].index(name); nd=NODE[d][j]; i=np.arange(nd,min(t['n'],nd+400)) if out else np.arange(max(0,nd-400),nd+1); la,lo=t['la'].copy(),t['lo'].copy()
    if (d,k) in WAY and name=='Tokyo': f,a,b=WAY[d,k]; la[f:f+len(a)]=a; lo[f:f+len(a)]=b
    c=np.cos(np.radians(T[d//2*2]['la'][NODE[d//2*2][ST[d//2*2].index(name)]]));      # the same scale for both directions
    x,y=lo*111195.*c,la*111195.
    if k>=30:
        own=2.15 if d==0 else -2.15; m=2.15 if DNSIDE(k) else -2.15; s=np.arange(t['n'])*10.; r=np.maximum(np.maximum(t['st'][j][3]-s,s-t['st'][j][4]),0); sm=lambda x:(lambda x:x*x*(3-2*x))(np.clip(x,0,1)); o=(SOS[k]-m)*(1-sm(r/300))+(m-own)*(1-sm((r-315)/120)); o=o if d==0 else -o
        h=np.arctan2(np.gradient(y[max(0,i[0]-2):i[-1]+3]),np.gradient(x[max(0,i[0]-2):i[-1]+3])); q=i-max(0,i[0]-2); return i,x[i]-o[i]*np.sin(h[q]),y[i]+o[i]*np.cos(h[q])
    if k<14 and d<2:
        o=(4.6 if k in(1,4) else 0.) if far(d,j) else (OFF[k] if d==0 else -OFF[k])-2.15; s=np.arange(t['n']); g=np.clip(np.maximum(nd-39-s,s-nd-2)/(19.5 if k==5 else 15.),0,1); o=o*(1-g*g*(3-2*g)); h=np.arctan2(np.gradient(y[max(0,i[0]-2):i[-1]+3]),np.gradient(x[max(0,i[0]-2):i[-1]+3])); q=i-max(0,i[0]-2); x,y=x[i]-o[i]*np.sin(h[q]),y[i]+o[i]*np.cos(h[q]); return i,x,y
    return i,x[i],y[i]
CROSS={}
def cross(name,d,kd,ka,fd=1.04,fa=1.04):
    """a train leaves in direction d from track kd, another one arrives from there on track ka: (lo, hi), they meet if lo < arrival - departure < hi; None: their ways do not touch. fd, fa: how much slower than the fastest run they are near the station"""
    K=(name,d,kd,ka)
    if K not in CROSS:
        e=d^1; i,x,y=path(d,name,kd,True); j,u,v=path(e,name,ka,False); n=40 if d<2 else 25; nd,ne=NODE[d][ST[d].index(name)],NODE[e][ST[e].index(name)]
        # nodes are 10 m apart: also count the distance to the line between them
        seg=lambda px,py,qx,qy:np.array([min(np.hypot(px[m]-qx-np.clip(((px[m]-qx)*(r:=np.gradient(qx))+(py[m]-qy)*(w:=np.gradient(qy)))/(r*r+w*w),-.5,.5)*r,py[m]-qy-np.clip(((px[m]-qx)*r+(py[m]-qy)*w)/(r*r+w*w),-.5,.5)*w)) for m in range(len(px))])
        a=i[seg(x,y,u,v)<3.9]; b=j[seg(u,v,x,y)<3.9]
        if not len(a) or not len(b): CROSS[K]=None
        else:
            sd,sa=slow(d,ST[d].index(name),kd),slow(e,ST[e].index(name),ka)
            L=leg(d,nd,i[-1],sd,0,True,False); M=leg(e,j[0],ne,0,sa,False,True); R=M[-1]-M; at=lambda Q,m:float(Q[int(np.clip(m,0,len(Q)-1))]); CROSS[K]=(at(L,a[0]-nd),at(R,b[-1]+n-j[0]),at(L,a[-1]+n-nd),at(R,b[0]-j[0]))
    c=CROSS[K]; return c and (c[0]*fd+c[1]*fa-10.,c[2]*fd+c[3]*fa+10.)
class Z: pass
def pace(z,s,out):
    """real running time / shortest time on the first (last) kilometres beside the station s"""
    if z.kind=='Empty': return 1.04
    u=s if out else s-1
    return float(np.clip((z.a[u+1]-z.b[u])/z.run[u],1.,2.5)) if u in z.run and z.a.get(u+1) is not None and z.b.get(u) is not None else 1.04
NM=lambda z:f'{z.kind} {z.no}'
def beside(R):
    """stations with four tracks where the timetable names no platform: who waits for a faster train, or meets another one, takes the side track"""
    for d in(0,1):
        for s,name in enumerate(ST[d]):
            if far(d,s):                                                              # two trains stop here at the same time, but there is only one platform: the one with the short stop halts on the main track
                q=[(z.pub[i][0] or (min(z.pub[i][1]-60,z.pub[i-1][1]+(z.nd[i]-z.nd[i-1])/6.5+70) if i else z.pub[i][1]-170),z.pub[i][1] or z.pub[i][0]+60,z,i) for z in R if z.d==d and s in z.j for i in(z.j.index(s),)]
                for a,b,z,i in q:
                    if any(y is not z and u<b+50 and v>a-50 and v-u>b-a for u,v,y,_ in q): z.k[i]=2+d; print('   halts on the main track:',name,NM(z))
                continue
            if name in('Tokyo','Shinagawa','Shin-Kobe','Shin-Osaka','Hakata'): continue
            q=[]
            for z in R:
                if z.d!=d or not z.j[0]<=s<=z.j[-1]: continue
                if s in z.j: i=z.j.index(s); a,b=z.pub[i]; a=b-60 if a is None else a; b=a+60 if b is None else b; q.append((a,b,z,i))
                else:
                    i=next(i for i in range(len(z.j)) if z.j[i]>s); t0=z.pub[i-1][1]; t1=z.pub[i][0] or z.pub[i][1]-60; x=t0+(t1-t0)*(NODE[d][s]-z.nd[i-1])/(z.nd[i]-z.nd[i-1]); q.append((x,x,z,None))
            q.sort(key=lambda x:x[:2]); m,l=(2,1) if d==0 else (3,4)
            for a,b,z,i in sorted((x for x in q if x[3] is not None and (not x[2].p[x[3]] or name in('Mishima','Atami'))),key=lambda x:x[0]-x[1]):
                hit=lambda k:sum(1 for u,v,y,n in q if y is not z and (m if n is None else y.k[n])==k and u<b+110 and v>a-110)
                if hit(m)>hit(l) or (name in('Mishima','Atami') and b-a>=170): z.k[i]=l
def load(w):
    R=[]
    for kind,no,st in json.load(open(H+'/zuege.json'))[w]:
        toh=kind in('Hayabusa','Yamabiko','Nasuno'); st=[s for s in st if s[0] in ST[2 if toh else 0]]; d=(2 if toh else 0)+(0 if ST[2 if toh else 0].index(st[0][0])<ST[2 if toh else 0].index(st[-1][0]) else 1) if len(st)>1 else None
        if d is None: continue
        z=Z(); z.d,z.kind,z.no=d,kind,no; z.real=len(R); z.j=[ST[d].index(s[0]) for s in st]; z.p=[s[3] for s in st]; z.k=[track(d,s[0],s[3],j) for s,j in zip(st,z.j)]; z.pub=[[None if x is None else x*60. for x in s[1:3]] for s in st]; z.nd=[NODE[d][j] for j in z.j]
        if d in(2,3): z.pub[0 if d==3 else -1][0 if d==3 else 1]=None                                 # the line ends at Omiya
        R.append(z)
    beside(R)
    for z in R:
        d=z.d; st=z.j
        z.L=[leg(d,a,b,slow(d,ja,ka),slow(d,jb,kb)) for a,b,ja,jb,ka,kb in zip(z.nd,z.nd[1:],z.j,z.j[1:],z.k,z.k[1:])]
        for i in range(1,len(st)):                                                     # arrivals that the table of the whole line does not give
            a=z.pub[i][0]; c=z.pub[i-1][1]
            if a is None: z.pub[i][0]=max(c+z.L[i-1][-1]*.97,min(c+z.L[i-1][-1]*1.05,z.pub[i][1]-60)) if z.pub[i][1] is not None else c+z.L[i-1][-1]*1.04; z.est=getattr(z,'est',set())|{i}
    return R
def spread(R):
    for z in R:
        z.S=list(range(z.j[0],z.j[-1]+1)); z.a={}; z.b={}; z.run={}; z.at=dict(zip(z.j,range(len(z.j))))
        for i in range(len(z.L)):
            d0,a1=z.pub[i][1],z.pub[i+1][0]; L=z.L[i]; f=(a1-d0)/L[-1]; z.b[z.j[i]]=d0; z.a[z.j[i+1]]=a1
            for s in range(z.j[i]+1,z.j[i+1]): z.a[s]=z.b[s]=d0+L[NODE[z.d][s]-z.nd[i]]*f
            for s in range(z.j[i],z.j[i+1]): z.run[s]=L[NODE[z.d][s+1]-z.nd[i]]-L[NODE[z.d][s]-z.nd[i]]
        z.a[z.j[0]]=None; z.b[z.j[-1]]=None
def solve(R,rounds=3):
    """variables: arrival and departure of every train at every station"""
    for rd in range(rounds):
        V={}; lo=[]; hi=[]; c=[]; A=[];b=[]; n=0; I=[];J=[];X=[]; cost=[]
        def var(w=0.): nonlocal n; cost.append(w); n+=1; return n-1
        def le(terms,rhs,w=None,lab=''):
            """sum(c*x) <= rhs, with w a violation costs w per second"""
            r=len(b); b.append(rhs)
            for v,k in terms: I.append(r);J.append(v);X.append(k)
            if w: s=var(w); free.append(s); I.append(r);J.append(s);X.append(-1.); tag.append((s,lab,w))
        free=[]; tag=[]; base={}
        def near(v,x,w0,l,h,w1):
            """stay close to x (cost w0), within l..h (cost w1)"""
            e=var(w0); le([(v,1.),(e,-1.)],x); le([(v,-1.),(e,-1.)],-x); le([(v,1.)],h,w1); le([(v,-1.)],-l,w1)
        for z in R:
            z.va={};z.vb={}
            for s in z.S:
                i=z.at.get(s)
                if i is None: z.va[s]=z.vb[s]=var(); near(z.va[s],z.a[s],.02,z.a[s]-400,z.a[s]+400,.3); continue
                a,q=z.pub[i]
                if a is not None: z.va[s]=var(); g=i in getattr(z,'est',()); near(z.va[s],a+10,.03,a-(200 if g else 25),a+(45 if not g else 400),.5 if g else 3.)
                if q is not None: z.vb[s]=var(); near(z.vb[s],q+12,.03,q,q+50,4.)
                if a is not None and q is not None: le([(z.va[s],1.),(z.vb[s],-1.)],-50.,12.,('short stop',ST[z.d][s],NM(z),''))
            for s in z.S[:-1]: r=z.run[s]; le([(z.vb[s],1.),(z.va[s+1],-1.)],-r*.985,40.,('too fast',ST[z.d][s],NM(z),''))
            for i in range(len(z.L)):                                                 # an even speed between two stops
                S=range(z.j[i],z.j[i+1]); tot=z.L[i][-1]
                for s in S: e=var(.15); r=z.run[s]/tot; u=z.vb[z.j[i]]; v=z.va[z.j[i+1]]; w=collections.Counter(); w[z.va[s+1]]+=1; w[z.vb[s]]-=1; w[v]-=r; w[u]+=r; le(list(w.items())+[(e,-1.)],0.); le([(k,-x) for k,x in w.items()]+[(e,-1.)],0.)
        pairs=0
        for d in range(4):
            Q=[z for z in R if z.d==d]
            for s in range(len(ST[d])-1):                                              # the same order from station to station
                q=sorted((z for z in Q if s in z.vb and s+1 in z.va),key=lambda z:z.b[s]+z.a[s+1])
                for x,y in zip(q,q[1:]):
                    if y.b[s]-x.b[s]<900 or y.a[s+1]-x.a[s+1]<900: g=105. if d<2 else 130.; le([(x.vb[s],1.),(y.vb[s],-1.)],-g,40.,('distance',ST[d][s],NM(x),NM(y))); le([(x.va[s+1],1.),(y.va[s+1],-1.)],-g,40.,('distance',ST[d][s+1],NM(x),NM(y))); pairs+=1
        occ=collections.defaultdict(list)
        for z in R:
            for s,i in z.at.items():
                a,q=z.a[s],z.b[s]; occ[(z.d//2,ST[z.d][s],z.k[i])].append((a if a is not None else q-90,q if q is not None else a+75,z,s))
            for s in z.S:
                if s not in z.at: occ[(z.d//2,ST[z.d][s],main(ST[z.d][s],z.d))].append((z.a[s],z.a[s],z,s))
        for (ln,name,k),q in occ.items():                                              # one train after the other at a platform
            q.sort(key=lambda x:x[0]+x[1])
            for x,y in zip(q,q[1:]):
                if y[0]-x[1]>900: continue
                xe=(x[2].vb[x[3]],0.) if x[3] in x[2].vb else (x[2].va[x[3]],75.); ys=(y[2].va[y[3]],0.) if y[3] in y[2].va else (y[2].vb[y[3]],-90.); le([(xe[0],1.),(ys[0],-1.)],-(12.+36*pace(x[2],x[3],True)+38*pace(y[2],y[3],False)+xe[1]-ys[1])+(0 if name not in('Ueno',) else 30.),40.,('platform',name+f' track {k}',NM(x[2]),NM(y[2]))); pairs+=1
        for ln in(0,1):                                                                # crossings north and south of the stations where trains begin or end
            names=ST[2*ln]
            for sj,name in enumerate(names):
                E=[z for z in R if z.d//2==ln and name in(ST[z.d][z.j[0]],ST[z.d][z.j[-1]]) ]
                if not E or name=='Omiya': continue
                for side in((1,) if name=='Tokyo' else (1,-1) if name!='Hakata' else (-1,)):       # 1: the end towards Hakata
                    ev=[]
                    for z in R:
                        if z.d//2!=ln: continue
                        s=ST[z.d].index(name)
                        if s not in z.S: continue
                        y=z.k[z.at[s]] if s in z.at else main(name,z.d)
                        leaves=(z.d%2==0)==(side==1)
                        if leaves and s in z.vb: ev.append((z.b[s],'d',y,z.vb[s],z.d,z))
                        if not leaves and s in z.va: ev.append((z.a[s],'a',y,z.va[s],z.d,z))
                    ev.sort(key=lambda e:e[0]+(30 if e[1]=='d' else -30))
                    for m,x in enumerate(ev):
                        for y in ev[m+1:m+7]:
                            if y[0]-x[0]>500: break
                            if x[4]==y[4]: continue
                            if x[1]==y[1]: continue
                            p,q=(x,y) if x[1]=='d' else (y,x); k=cross(name,p[4],p[2],q[2],pace(p[5],ST[p[4]].index(name),True),pace(q[5],ST[q[4]].index(name),False))
                            if k is None: continue
                            le([(q[3],1.),(p[3],-1.)],k[0],30.,('crossing',name,NM(q[5]),NM(p[5]))) if 2*(q[0]-p[0])<k[0]+k[1] else le([(p[3],1.),(q[3],-1.)],-k[1],30.,('crossing',name,NM(p[5]),NM(q[5]))); pairs+=1
        r=linprog(np.array(cost),A_ub=sp.csr_matrix((X,(I,J)),(len(b),n)),b_ub=b,bounds=[(0,None)]*n,method='highs'); assert r.status==0,r.message
        bad=sorted(((r.x[s],w) for s,_,w in tag if r.x[s]>1.),reverse=True); L_=sorted(((round(float(r.x[s])),l) for s,l,w in tag if l and r.x[s]>5),key=lambda x:-x[0]); rd==rounds-1 and print('   ',len(L_),collections.Counter((l[0],l[1]) for _,l in L_).most_common(22),'\n   ',L_[:14]); print(f'  round {rd}: {n} variables, {pairs} pairs, cost {r.fun:.0f}, rules bent by more than 1 s: {dict(collections.Counter(w for _,w in bad))}, worst',[(round(float(x)),w) for x,w in bad[:8]],flush=True)
        for z in R: z.a={s:float(r.x[v]) for s,v in z.va.items()}; z.b={s:float(r.x[v]) for s,v in z.vb.items()}; z.a.setdefault(z.j[0],None); z.b.setdefault(z.j[-1],None)
    return R
def turn(R,w):
    """what becomes of a train that ends, where does one come from that begins"""
    use=collections.defaultdict(list); oth=collections.defaultdict(list); N=collections.Counter(); wait=collections.Counter()
    for p,dep_,t in json.load(open(H+'/zuege.json'))['other_'+w]: oth[int(p)].append((t*60.,dep_))
    for z in R:
        z.arr0=z.end1=None; z.next=z.prev=None
        for s,i in z.at.items(): use[(z.d//2,ST[z.d][s],z.k[i])].append((z.a[s] if z.a[s] is not None else z.b[s],z,s))
    E=[]; SH={}
    def way(d,name,out):
        """empty run away from (out) or to a station: node where the train disappears or appears, running time to the next station, whole time"""
        if (d,name,out) not in SH:
            s=ST[d].index(name); nd=NODE[d][s]; on=name=='Tokyo' and d<2; g=GONE[d] if name=='Tokyo' else nd+(300 if out else -300); n=s+(1 if out else -1); q=NODE[d][n]; L=leg(d,nd,g,2,0,True,False) if out else leg(d,g,nd,0,2,False,True); k=min(q,g)-nd if out else max(q,g)-g; SH[d,name,out]=(g,(float(L[k]) if out else float(L[-1]-L[k]))*1.04,float(L[-1])*1.04,on,n)
        return SH[d,name,out]
    def free(d,name,out,t0,tk):
        """may an empty train leave (arrive) at t0 on this track? Distances on the way and at the crossings"""
        s=ST[d].index(name); _,R1,_,on,n=way(d,name,out)
        for z in R+E:
            if z.d//2!=d//2: continue
            u=ST[z.d].index(name)
            if u not in z.S: continue
            if z.d==d:
                o=(z.b if out else z.a).get(u)
                if o is None or abs(o-t0)>1500: continue
                if abs(o-t0)<(112 if d<2 else 130): return False
                if on and n in z.S:
                    me=t0+R1*(1 if out else -1); x=z.a[n],z.b[n]
                    if x[0] is not None and x[1] is not None and ((me-x[0])*(t0-o)<0 or min(abs(me-x[0]),abs(me-x[1]))<85): return False
            else:
                o=(z.a if out else z.b).get(u)
                if o is None or abs(o-t0)>300: continue
                k=z.k[z.at[u]] if u in z.at else main(name,z.d); (td,dk),(ta,ak)=((t0,tk),(o,k)) if out else ((o,k),(t0,tk)); x=cross(name,d if out else z.d,dk,ak,*((1.04,pace(z,u,False)) if out else (pace(z,u,True),1.04)))
                if x and x[0]<ta-td<x[1]: return False
        return True
    GONE={0:770,1:106130,2:285,3:2900}                                                  # Tokyo: the tunnels behind Shinagawa and Akihabara
    def empty(d,name,out,t0,tk,z):
        e=Z(); s=ST[d].index(name); g,R1,Rg,on,n=way(d,name,out); e.d,e.kind,e.no,e.k,e.p,e.j,e.at,e.S,e.a,e.b,e.next,e.prev,e.on,e.n,e.t0,e.out,e.g=d,'Empty',z.no,[tk],[z.p[z.at[ST[z.d].index(name)]]],[s],{s:0},[s],{s:None},{s:None},None,None,on,n,t0,out,g; sg=1 if out else -1
        if on: e.S=sorted([s,n]); e.a[n]=e.b[n]=t0+sg*R1
        (e.b if out else e.a)[s]=t0; e.far=t0+sg*Rg; E.append(e); return e
    for (ln,name,k),q in use.items():
        q.sort(key=lambda x:x[0])
        for m,(t,z,s) in enumerate(q):
            nx=q[m+1] if m+1<len(q) else None; pv=q[m-1] if m else None
            if z.b[s] is None:                                                          # ends here
                o=[x for x in oth[k] if t<x[0]<t+5400] if name=='Tokyo' and ln else []; stop=min([x[0]-(150 if x[1] else 60) for x in o]+[1e9]); same=nx and nx[1].a[nx[2]] is None and nx[1].p[nx[1].at[nx[2]]]==z.p[z.at[s]]
                if same and nx[1].prev is None and 330<=nx[1].b[nx[2]]-t<=3900 and nx[1].b[nx[2]]<stop+150: z.next=nx[1]; nx[1].prev=z; h=nx[1].b[nx[2]]-min(240.,(nx[1].b[nx[2]]-t)/2); z.end1=nx[1].arr0=h; N['turns at the platform',name]+=1; wait[name]+=nx[1].b[nx[2]]-t; continue
                lim=min(stop,(nx[1].a[nx[2]] if nx and nx[1].a[nx[2]] is not None else nx[1].b[nx[2]]-170 if nx else 1e9)); z.end1=min(t+150.,max(t+60.,lim-65)); 
                if name!='Omiya':
                    od=z.d^1 if name in('Tokyo','Hakata') else z.d; c=next((x for x in np.arange(t+(200 if name=='Tokyo' else 130),min(t+1500,lim-88),10) if free(od,name,True,x,k)),None)
                    if c is None: N['no free path out',name]+=1; continue
                    e=empty(od,name,True,float(c),k,z); z.next=e; e.prev=z; z.end1=e.arr0=c-45.; N['leaves empty',name]+=1
                else: N['ends here, goes on in reality',name]+=1
            elif z.a[s] is None and z.prev is None:
                t=z.b[s]; before=max([pv[1].b[pv[2]] if pv[1].b[pv[2]] is not None else pv[1].next.b[pv[1].next.j[0]] if pv[1].next and pv[1].next.kind=='Empty' else pv[1].end1 or pv[0]+75] if pv else [0]); z.arr0=min(t-20.,max(t-170.,before+62))
                if name!='Omiya':
                    o=[x for x in oth[k] if t-5400<x[0]<t] if ln and name=='Tokyo' else []; before=max([before]+[x[0]+(0 if x[1] else 240) for x in o]); inn=z.d^1 if name in('Tokyo','Hakata') else z.d; c=next((x for x in np.arange(t-(240 if name=='Tokyo' else 180),max(t-1500,before+88),-10) if free(inn,name,False,x,k)),None)
                    if c is None: N['no free path in',name]+=1; continue
                    e=empty(inn,name,False,float(c),k,z); e.next=z; z.prev=e; z.arr0=e.end1=min(c+3.,t-130.); N['comes in empty',name]+=1      # the run with passengers takes over as soon as the train stands, so its doors open at once
                else: N['begins here, comes from the north in reality',name]+=1
    for a,b in sorted(N.items()): print('   ',a[1],a[0],b,f'(on average {wait[a[1]]/b/60:.0f} min)' if 'turns' in a[0] else '')
    return R+E
def write(f,w,Q):
    for d in range(4):
        q=sorted((z for z in Q if z.d==d),key=lambda z:z.begin)
        for i,z in enumerate(q): z.idx=i
    for d in range(4):
        for z in sorted((z for z in Q if z.d==d),key=lambda z:z.idx):
            r=lambda x:str(int(round(x))); o=[]
            if z.kind=='Empty':
                g=[f'-1:{z.g}:{r(z.far)}']; n=[f'{z.n}:{r(z.a[z.n])}'] if z.on else []; s=f'{z.j[0]}:{r(z.arr0 if z.out else z.t0)}:{r(z.t0 if z.out else z.end1)}:{z.p[0] or 0}:{z.k[0]}'; o=[s]+n+g if z.out else g+n+[s]
            else:
                for s in z.S:
                    i=z.at.get(s)
                    if i is None: o.append(f'{s}:{r(z.a[s])}'); continue
                    a=z.a[s] if z.a[s] is not None else z.arr0; b=z.b[s] if z.b[s] is not None else z.end1; o.append(f'{s}:{r(a)}:{r(b)}:{z.p[i] or 0}:{z.k[i]}')
            if z.next: o.append(f'>{z.next.d}:{z.next.idx}')
            if z.prev: o.append(f'<{z.prev.d}:{z.prev.idx}')
            f.append(f'T {0 if w=="wk" else 1} {d} {KINDS.index(z.kind)} {z.no} '+' '.join(o))
def day(w):
    import io,contextlib; out=io.StringIO()
    with contextlib.redirect_stdout(out):
        ways(); R=load(w); spread(R); f=np.array([(z.pub[i+1][0]-z.pub[i][1])/z.L[i][-1] for z in R for i in range(len(z.L))]); print(w,len(R),'trains; real running time / shortest time of the model, pct 1 5 50 95 99:',np.percentile(f,[1,5,50,95,99]).round(2),'legs',len(LEG),'nodes',sum(len(x) for x in LEG.values())); solve(R); 
        dv=np.array([abs(z.b[s]-z.pub[i][1]-22) for z in R for s,i in z.at.items() if z.b[s] is not None]); print('  departures outside their minute by more than 30 s:',int((dv>60).sum()),'of',len(dv)); Q=turn(R,w)
        for z in Q: z.begin=(z.arr0 if z.out else z.far) if z.kind=='Empty' else z.arr0
        L=[]; write(L,w,Q)
    return L,out.getvalue()
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as Pool
    with Pool(2) as X: R=list(X.map(day,('wk','we')))
    for _,t in R: print(t)
    open(H+'/../drive/run/n700s_fahrplan.txt','w',newline='\n').write('\n'.join(l for L,_ in R for l in L)+'\n'); print(os.path.getsize(H+'/../drive/run/n700s_fahrplan.txt'),'bytes',sum(len(L) for L,_ in R),'trains')
