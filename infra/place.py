"""line.pkl -> placed structures: place.pkl and PackageSources/scene/*.xml ; usage: place.py OUTDIR"""
import shapely
import sys,os,pickle,uuid,numpy as np
import section as sec,photo
if sec.NAME=='tokaido': import shinagawa as SG                                            # a station of its own, with the conventional lines beside it
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
L=pickle.load(open(sec.f('line.pkl'),'rb')); p,q,z,zg,gl,tun,br=[L[k] for k in('p','q','z','zg','gl','tun','br')]; M=111195.;C0=sec.C0; END=q[-1]
at=lambda s:np.array([np.interp(s,q,p[:,0]),np.interp(s,q,p[:,1])]); H=lambda s:float(np.interp(s,q,z)); G=lambda s:float(np.interp(s,q,zg)); z0c=lambda s:float(np.interp(s,q,L.get('z0',zg)))
SEAM=2.5; C40=sec.NAME!='sanyo'; obj=[]; spans=[]                                                                    # model,x,y,z,heading ; (s0,s1,kind)
def put(n,xy,h,d): obj.append((n,float(xy[0]),float(xy[1]),float(h),float(np.degrees(np.arctan2(d[0],d[1]))%360)))
U=pickle.load(open(sec.f('urban.pkl'),'rb')); city=lambda s:bool(U['city'][int(np.clip(s//100,0,len(U['s'])-1))])
def chord(n,s0,s1,rev=False,h=None,tuck=0):
    if n.startswith('TKD_Embankment_') and city((s0+s1)/2): n=n.replace('Embankment','EmbankmentC')
    a,b=at(s0),at(s1); m=at((s0+s1)/2); c=(a+b)/2; put(n,(c+m)/2 if s1-s0<=60 else c,(H(s0)+H(s1))/2 if h is None else h,(a-b) if rev else (b-a))
    if tuck:                                                                           # last piece of a run, partly inside its neighbour: a little smaller and lower, else the equal faces flicker
        o=obj[-1]; u=(b-a)/np.linalg.norm(b-a)*.19; obj[-1]=(o[0],o[1]+u[0],o[2]+u[1],o[3]-.015,o[4],.985)
def runs(m): e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); return [(q[a],q[min(b,len(q)-1)]) for a,b in zip(e[::2],e[1::2])]
intun=lambda s:bool(tun[int(np.clip(round(s/10),0,len(q)-1))])
# --- stations
occ=[]
for st in L['stn']:
    if st['name']=='Tokyo':                                                            # a model of its own, see tokyo.py
        import tokyo
        for n,lo,la,h,a in tokyo.placements(): x=sec.loc((lo,la)); obj.append((n,float(x[0]),float(x[1]),h,a))
        occ.append((0,tokyo.END)); continue
    c,n=st['c'],st['mod']; k=st.get('kind') or ('Near' if st['near'] else 'Far'); a=c-n*12.5
    own=st['name']=='Shinagawa'
    if own: k='Shinagawa'
    for i in range(n):
        chord(f'TKD_Station_{k}',a+25*i,a+25*i+25)
        if i%2==(n//2)%2: chord(f"TKD_Sign_{st['name'].replace('-','')}",a+25*i,a+25*i+25)
    lo,hi=a,a+n*25; lo0,hi0=lo,hi
    for sg in(1,-1):
        for j in range(0 if k=='Side' else SG.NT if own else 3):
            s0=(hi0 if sg>0 else lo0)+sg*50*j; s1=s0+sg*50; u,v=min(s0,s1),max(s0,s1)
            if u<0 or v>END or any(intun(x) for x in np.arange(u-60,v+61,10)): break
            chord(f'TKD_Throat_{k}_{"S" if sg>0 else "N"}{j}',u,v) if own else chord(f'TKD_Throat_{k}_{j}',u,v,rev=sg<0); lo,hi=min(lo,u),max(hi,v)
    occ.append((lo,hi)); spans.append((c-n*12.5,c+n*12.5,'station')); spans+= [(lo,c-n*12.5,'throat'),(c+n*12.5,hi,'throat')]
if sec.C['join'] and C40: occ.append((0,(sec.OVERLAP-1)*10.))                            # the older section reaches up to the last common node
elif sec.C['join']: chord('TKD_Throat_Near_2',SEAM,SEAM+50); occ.append((0,SEAM+50)); spans.append((SEAM,SEAM+50,'throat'))   # the older section ends inside the last piece of its station
lft=lambda d:np.array([-d[1],d[0]])/np.linalg.norm(d)
for k,t in enumerate(L['tr']):                                                        # gates follow the exact stopping position of the 16 cars
    pp,s=t['p'],t['s']; A=lambda x:np.array([np.interp(x,s,pp[:,0]),np.interp(x,s,pp[:,1])]); 
    for st in L['stn']:
        e=st['c'] if k==0 else END-st['c']; s0=round(float(np.interp(e+187.5,t['c'],t['s']))/10)*10.; side=0 if st['near'] else 4.6                      # 4.6 m: side track, left of the main track
        for i in range(16):
            x=s0-25*i; d=A(x+8.75)-A(x-8.75); put(f'TKD_Gate_Fixed_{i+1:02d}',(A(x+8.75)+A(x-8.75))/2+lft(d)*side,np.interp(x,s,t['z']),d)
        for sg in(1,-1):                                                                # the rest up to the end of the platform, never beyond it
            m0=s0-187.5; d=A(m0+sg*195.5+5)-A(m0+sg*195.5-5); d/=np.linalg.norm(d); hs=st['mod']*12.5; w=A(m0+sg*195.5); c1=at(st['c']+hs*sg*(1 if k==0 else -1)); left=int(np.floor((c1-w)@d*sg+.02)); y=195.5
            while left>0: g=left if left<=12 else 10; x=m0+sg*(y+g/2); d=A(x+5)-A(x-5); put(f'TKD_Gate_End_{g:02d}',A(x)+lft(d)*side,np.interp(x,s,t['z']),d); y+=g; left-=g
# --- tunnels
T=[]
for a,b in runs(tun):
    def wall(e,sg):                                                                   # e: mapped mouth, sg: direction into the hill; first place where the hill side is above the rails
        for d in np.arange(-60,121,5):
            s=e+sg*d
            if any(-st['mod']*12.5-36<(s-st['c'])*sg<0 or abs(s-sg*34-st['c'])<st['mod']*12.5 for st in L['stn']) and sec.NAME!='tokaido': continue      # not into the platforms
            if sg*(s-(a+b)/2)>-15: break
            if G(s)>H(s)+3: return s
        return e
    T.append([a,b] if sec.NAME=='tohoku' else [wall(a,1),wall(b,-1)])
fused=[T[0]]
for t in T[1:]:
    if t[0]-fused[-1][1]<22+22+25: fused[-1][1]=t[1]                                   # too short a gap to be drawn as open track
    else: fused.append(t)
LOW={}                                                                              # shallow tunnels below streets with photogrammetry: the streets themselves hide the train, so no earth cover, and a low portal (8 m deep) instead of the high one
if sec.NAME=='tohoku':                                                               # both tunnels lie below houses: low portals, and a closed box wherever the ground does not hide the train
    for a,b in fused: LOW[a]=LOW[b]=1
for i,(a,b) in enumerate(fused if sec.NAME!='tohoku' else []):
    ss=np.arange(a,b+.1,2.); d=np.array([G(x)-H(x) for x in ss])
    if photo.incity(sec.geo(at((a+b)/2)))[0] and d.max()<8 and d[len(d)//5:-len(d)//5].min()>4.5: u=ss[d>=5.2]; fused[i]=[float(u[0]),float(u[-1])]; LOW[fused[i][0]]=LOW[fused[i][1]]=1; print('low tunnel',fused[i])
bl=lambda w:8 if w in LOW else 22                                                      # from the face to the black wall
def portal(w,sg):
    f=w-bl(w)*sg; mid=(f+w)/2; gr=(H(w)-H(f))/bl(w)*1000; g=int(np.clip(round(gr/6)*6,-18,18)); chordv=at(w)-at(f)
    put(f'TKD_Tunnel_Portal{"Low" if w in LOW else ""}_{"N" if g<0 else "P"}{abs(g):02d}',at(f),H(f),chordv)
    return f
for a,b in fused:
    f0,f1=portal(a,1),portal(b,-1); k='lowportal' if a in LOW else 'portal'; occ.append((f0-12,f1+12)); spans+=[(f0-14,a+(3 if a in LOW else 0),k),(b-(1 if sec.NAME=='tohoku' and b<6000 else 3 if a in LOW else 0),f1+14,k)]
ns=nb=0; TUBE=sec.NAME=='hakata'
if sec.NAME=='tohoku':
    nd=0
    for a,b in fused:
        # below Nippori the ground just covers the train: no box that would stand in the platforms, and the footbridges and roofs stay
        n=int(np.ceil((b-a-1.2)/50)); S0=np.linspace(a+.6,b-50.6,n); low=[min(G(x)-H(x) for x in np.linspace(s0,s0+50,11))<(-99 if 4800<s0<5100 else 6.8) for s0 in S0]; print('box',a,b,'pieces',[round(float(s)) for s,l in zip(S0,low) if l][::4])
        for s0,l in zip(S0,low):
            if l: gr=int(np.clip(round((H(s0+50)-H(s0))/50*1000/6)*6,-24,24)); chord(f'TKD_Tunnel_Duct_{"N" if gr<0 else "P"}{abs(gr):02d}',s0,s0+50); spans.append((s0,s0+50,'duct')); nd+=1
    print('box pieces',nd)
for a,b in fused:                                                                     # (none on low tunnels) concrete shell wherever the hill does not hide the train
    if a in LOW: continue
    n=max(1,int(np.ceil((b-a-1.2)/50))); S0=[a+.6+(b-a-1.2-50)*(i/(n-1) if n>1 else .5) if b-a>=51.2 else (a+b)/2-25 for i in range(n)]            # the closed end of the cover stands behind the black wall of the portal (a, b), never in front of it: otherwise a grass wall fills the bore
    low=lambda s0,d,k:TUBE and sum(z0c(x)<H(x)+d for x in np.arange(max(s0,a+8)+2,min(s0+50,b-8),5))>=k; tube=[low(s0,1,4) for s0 in S0]      # a valley deeper than the track: concrete tube instead of an earth bank
    tube=[t or (any(tube[max(0,i-1):i+2]) and low(S0[i],6,3)) for i,t in enumerate(tube)]
    for i,s0 in enumerate(S0):
        if photo.incity(sec.geo(at(s0+25)))[0] and min(G(x)-H(x) for x in np.linspace(max(s0,a+4),min(s0+50,b-4),11))>8: continue       # deep enough below a city
        g=int(np.clip(round((H(s0+50)-H(s0))/50*1000/6)*6,-18,18)); g=f'{"N" if g<0 else "P"}{abs(g):02d}'
        if tube[i]: chord(f'TKD_Tunnel_Box_{g}',s0,s0+50); nb+=1
        elif min(G(x) for x in np.linspace(max(s0,a+4),min(s0+50,b-4),6))<max(H(s0),H(s0+50))+14: chord(f'TKD_Tunnel_Shell_{g}',s0,s0+50); ns+=1; obj[-1]=obj[-1]+(.975,) if b-a<51.2 else obj[-1]
print('shell pieces',ns,'tubes',nb)
# --- open line between stations and tunnels
ends=[f for w in fused for f in w]; ends=[x for a,b in fused for x in(a-bl(a)-12,b+bl(b)+12)]
if not sec.C['join'] and L['stn']: occ.append((0,L['stn'][0]['c']-L['stn'][0]['mod']*12.5))               # Tokyo: the line ends at the platforms, a tower stands right behind them
occ.sort(); gaps=[];e=0.
for a,b in occ:
    if a>e+1: gaps.append((e,a))
    e=max(e,b)
if e<END-1 and sec.C['next']!='sanyo': gaps.append((e,END))                                # the next section takes over behind the last station
nv=ne=0; hi=(z-zg>8)
# ground 15 m beside the line, left and right: higher than the rails = cutting
_s=open('line.py',encoding='utf-8').read(); _n=dict(); exec("import os,io,urllib.request,urllib.error,concurrent.futures as cf,numpy as np\nfrom PIL import Image\nSRC='gsi'\n"+_s[_s.index('# ---- terrain'):_s.index('z0=ground(g)')],_n)
_l=L['left']; rise=np.array([np.median([_n['ground'](sec.geo(L['p']+_l*o*sg)) for o in(12,15,18)],axis=0)-z for sg in(1,-1)]); deep=lambda x:np.array([np.interp(x,q,r) for r in rise])>.7
WALL=dict(tokaido=[(7700,25300)])                                                       # noise barriers: where the simulator pictures show them and the reports of the city of Tokyo name them, up to Shin-Yokohama
def wall(k,x,x1,ln,gq,rev,tk):
    if any(a<=x and x1<=b for a,b in WALL.get(sec.NAME,[])) and not photo.river((x+x1)/2) and not deep(np.array([x,(x+x1)/2,x1])).any(): chord(f'TKD_Noise{"V" if k=="Viaduct" else "B"}_{ln}_G{gq:02d}',max(x,0),x1,rev=rev,tuck=tk)
for a,b in gaps:
    n=max(1,int(np.ceil((b-a)/25))); st=(b-a)/n if b-a<25 else 25.; s=[a+25*i for i in range(n)]; s[-1]=max(a,b-25) if n>1 else (a+b)/2-12.5
    v=[(lambda i0,i1:(br[i0:i1].mean()>.4) or hi[i0:i1].mean()>.6)(int(x/10),int(x/10)+3) for x in s]
    v=np.array(v)
    for i0 in range(len(v)):                                                            # no isolated 25 m pieces
        if 0<i0<len(v)-1 and v[i0-1]==v[i0+1]!=v[i0]: v[i0]=v[i0-1]
    vall=np.array([(z-zg)[int(x/10):int(x/10)+3].max()>9 for x in s])&~v.astype(bool); v=v|(np.convolve(vall,np.ones(5),'same')[:len(v)]>0 if len(v)>=5 else vall)                   # a bank across a valley would show a bare wall of more than 5 m: bridge it
    e=np.flatnonzero(np.diff(np.r_[0,(~v.astype(bool)).astype(int),0]))
    for i0,i1 in zip(e[::2],e[1::2]):                                                   # banks shorter than 200 m between viaducts look like loose wedges
        if (i1-i0)*25<200 and (i0>0 or i1<len(v)): v[i0:i1]=True
    opn=lambda x:any(abs(x-t)<16 for t in ends)                                          # next to a tunnel the bank runs into the earth cover
    i=0
    while i<n:
        x=s[i]; tk=i>0 and i==n-1 and s[i]-s[i-1]<24.7; k='Viaduct' if v[i] else 'Embankment'; ln=25
        if not v[i] and x+25<=END and ((i+1<n and v[i+1]) or (i+1==n and not opn(b)) or (i>0 and v[i-1]) or (i==0 and not opn(a))):
            fw=(i+1<n and v[i+1]) or (i+1==n and not opn(b)); g=(H(x+25)-H(max(x,0)))/25*1000*(1 if fw else -1); gq=int(np.clip(round(g/3)*3,-18,18)); chord(f'TKD_Embankment_End_{"N" if gq<0 else "P"}{abs(gq):02d}',max(x,0),x+25,rev=not fw,tuck=tk); spans.append((x,x+25,k)); ne+=25; i+=1; continue
        nxe=i+1<n and not v[i+1] and ((i+2<n and v[i+2]) or (i+2>=n and not opn(b)))
        if i+1<n and v[i+1]==v[i] and not(nxe and not v[i]) and s[i+1]-x==25:
            m=at(x+25); c=(at(x)+at(x+50))/2
            if np.hypot(*(m-c))<.11: ln=50
        x1=min(x+ln,END); g=(H(x1)-H(max(x,0)))/ln*1000; gq=int(min(18,round(abs(g)/3)*3)); chord(f'TKD_{"Bridge" if v[i] and photo.river((x+x1)/2) else k}_{ln}_G{gq:02d}',max(x,0),x1,rev=g<0,tuck=tk); wall(k,x,x1,ln,gq,g<0,tk); spans.append((x,x1,k)); nv+=k=='Viaduct' and ln; ne+=k!='Viaduct' and ln; i+=ln//25
pickle.dump(dict(obj=obj,spans=spans,tunnels=fused),open(sec.f('place.pkl'),'wb'))
print('objects',len(obj),'viaduct km',nv/1e3,'embankment km',ne/1e3,'tunnels',len(fused),'km',sum(b-a for a,b in fused)/1e3)
# --- XML
import imodels_ids as ids
geo=lambda x,y:tuple(sec.geo((x,y))[::-1]); NS=uuid.NAMESPACE_URL
def so(k,o):
    la,lo=geo(o[1],o[2]); return f'    <SceneryObject instanceId="{{{uuid.uuid5(NS,sec.uid("obj/"+str(k)))}}}" lat="{la:.9f}" lon="{lo:.9f}" alt="{o[3]:.3f}" pitch="0" bank="0" heading="{(o[4]+sec.turn(o[1],o[2]))%360:.4f}" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(o[0])}" scale="{o[5] if len(o)>5 else 1.0}"/>\n    </SceneryObject>\n'
At=lambda n,g,t,v:f'        <Attribute name="{n}" guid="{{{g}}}" type="{t}" value="{v}"/>\n'
EX=lambda tin,rest:''.join(At(n,g,'UINT8',1) for n,g in(('ExcludeDetectedBuildings','5C1A2387-1F07-47DF-A569-962CF6258E55'),('ExcludeOSMBuildings','F3C2635D-9F2F-458F-8663-90B3837BED09'),('ExcludeMSBuildings','F78A3074-8AD5-4B8B-92C4-C1C948BB7AA5'),('ExcludeTIN','18B58CBF-AE02-4A19-8AA9-3809E8E73400')) if (tin if n=='ExcludeTIN' else rest))+At('FlattenMode','065E9D4D-6984-4D2A-91FD-3C33C4F53B22','UINT8',0)+('' if not rest else At('VegetationScale','6A043F59-E6F2-4117-A2E4-D510E7317C29','UINT32',0)+At('VegetationDensity','41EFF715-C392-4B31-A457-50A504353A90','UINT32',0))
GREEN=At('FlattenMode','065E9D4D-6984-4D2A-91FD-3C33C4F53B22','UINT8',0)+At('VegetationScale','6A043F59-E6F2-4117-A2E4-D510E7317C29','UINT32',0)+At('VegetationDensity','41EFF715-C392-4B31-A457-50A504353A90','UINT32',0)      # no trees
W={'station':19.9,'throat':19.8,'portal':16.,'lowportal':16.,'duct':8.,'Viaduct':9.,'Embankment':13.}
def poly(s0,s1,w):
    s0,s1=max(0,s0),min(END,s1); ss=np.linspace(s0,s1,max(2,int((s1-s0)/(18 if callable(w) else 40))+1)); w=np.array([w(x) for x in ss])[:,None] if callable(w) else w; P=np.array([at(x) for x in ss]); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; return np.vstack([P+l*w,(P-l*w)[::-1]])
sp=sorted([s for s in spans if s[1]-s[0]>1]); merged=[]
for a,b,k in sp:
    if merged and W[merged[-1][2]]==W[k] and a-merged[-1][1]<2 and b-merged[-1][0]<1500: merged[-1][1]=max(b,merged[-1][1])
    else: merged.append([a,b,k])
def taper(a,b):                                                                       # the cut follows the narrowing structure, so that houses beside it stay whole
    st=[s for s in spans if s[2]=='station']; right=any(abs(s[1]-a)<2 for s in st); f=lambda x:(lambda t:t*t*(3-2*t))(float(np.clip(((x-a) if right else (b-x))/150,0,1)))
    return lambda x:max(9.,4.5+13.6*(1-f(x))+1.8)
sgw=(SG.C-SG.HALFLEN-50*SG.NT,SG.C+SG.HALFLEN+50*SG.NT) if sec.NAME=='tokaido' else (-1,-1)      # Shinagawa: one area by hand for the whole station (shinagawa.py) instead of the strips along the line
merged=[m for m in merged if not(sgw[0]-1<m[0] and m[1]<sgw[1]+1)]; polys=[poly(a-1,b+1,taper(a,b) if k=='throat' else W[k]) for a,b,k in merged]
hill=0; kobe=[st for st in L['stn'] if st.get('kind')=='Side']                          # the real station is wider than ours and photogrammetry: its walls would remain as warped rests beside the platforms
for st in kobe:
    c=st['c']; ss=np.arange(c-202,c+223,12.); Q=np.array([at(x) for x in ss]); t=np.gradient(Q,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; wl=np.interp(ss,[c-90,c-40,c+190,c+205],[22.5,28.,28.,22.])[:,None]     # left: the forecourt, right: the hill with its trees
    hit=lambda P:min(np.hypot(*(P-at(c)).T))<260; polys=[P for (a,b,k),P in zip(merged,polys) if not(k=='station' and a<c<b)]+[np.vstack([Q+l*wl,(Q-l*24.)[::-1]])]
    for a,b in fused:
        for w,sg in((a,1),(b,-1)):
            if abs(w-c)<300: hill=14; u,v=sorted((w-1*sg,w+hill*sg)); polys.append(poly(u,v,13.))     # behind the black wall
for st in L['stn']:                                                                     # Hakata: the third platform of the real station stands right beside ours under the same roofs
    if st['name']=='Hakata': ss=np.linspace(st['c']-st['mod']*12.5,st['c']+st['mod']*12.5,12); Q=np.array([at(x) for x in ss]); t=np.gradient(Q,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; polys.append(np.vstack([Q-l*19.,(Q-l*34.)[::-1]]))
own=[P for P in polys[len(merged)-len([m for m in merged if kobe and m[2]=='station' and any(m[0]<st['c']<m[1] for st in kobe)]):]]      # hand-made ones (Shin-Kobe, Hakata) keep their full cut
HALL=[(5139.,5222.)] if sec.NAME=='tohoku' else []                                      # the station building of Nippori and the road bridge stand above the line: nothing is cut there
tin,over_=photo.cuts(spans,at,lambda a,b:(lambda f:lambda x:max(6.2,f(x)-1.2))(taper(a,b)),END,[(st['c']-202,st['c']+212) for st in kobe]+[sgw]+HALL,deep,(lambda x:H(x)-G(x)>4) if sec.NAME=='tohoku' else None); over_=over_+HALL; bridge=lambda s,m=0:any(a-m<s<b+m for a,b in over_)
if sec.NAME=='tokaido': import tokyo_west; _c,_w=tokyo_west.cutouts(.3); sga=sec.loc(SG.T2G(SG.area())); tin+=[sec.loc(P) for P in _c]+[sga]; polys+=[sec.loc(P) for P in _w]+[sga]
if sec.NAME=='tohoku':                                                                   # substation at Nishi-Nippori: steel frames across the line and up to the building; half of them would stay as curtains 15 m high
    def side(s0,s1,wl,wr): ss=np.linspace(s0,s1,8); P=np.array([at(x) for x in ss]); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; wl,wr=[np.linspace(*w,8)[:,None] for w in(wl,wr)]; return np.vstack([P+l*wl,(P-l*wr)[::-1]])
    tin+=[side(5878,5952,(17.,13.5),(24.5,36.))]
green=[poly(a-1,b+1,16.) for a,b,k in merged if k in('Viaduct','Embankment')]          # crowns of trees reach up to 8 m to the side
pickle.dump(polys,open(sec.f('polys.pkl'),'wb'))
# --- cuttings: the terrain mesh of the simulator is too coarse for them, so it is lowered to just below the track. FlattenMode 1 = on (the SDK documentation has it the wrong way round), altitude in m MSL
src=open('line.py',encoding='utf-8').read(); nt=dict(); exec("import os,io,urllib.request,urllib.error,concurrent.futures as cf,numpy as np\nfrom PIL import Image\nSRC='gsi'\n"+src[src.index('# ---- terrain'):src.index('z0=ground(g)')],nt)
cs=np.arange(5.,END-5,10); cp=np.array([at(s) for s in cs]); ct=np.array([at(s+4)-at(s-4) for s in cs]); ct/=np.linalg.norm(ct,axis=1)[:,None]; cl=np.c_[-ct[:,1],ct[:,0]]; ch=np.array([H(s) for s in cs])
gll=sec.geo; gd=lambda O:np.max([nt['ground'](gll(cp+cl*o))-ch for o in O],axis=0); over=(gd((-20,-15,15,20))>-.7)|(gd((-6,0,6))>.2)      # not where the line lies on a bank of its own
kind=np.full(len(cs),'',object)
for a,b,k in spans: kind[(cs>=a)&(cs<b)]=k
flats=[]
def flat(s0,s1,w): flats.append((poly(s0,s1,w),min(H(s0),H(s1),H((s0+s1)/2))-.8))
pit=lambda w:12 if any(abs(w-st['c'])<300 for st in kobe) else -3                       # Shin-Kobe: the ground behind the wall is steep and would reach into the bore, the earth cover hides the pit
fall={}
for a,b in fused:
    if a in LOW:
        for u,v in((a-20,a+2),(b-2,b+20)):
            if sec.NAME=='tohoku' and H((u+v)/2)-.8>G((u+v)/2):                            # the viaduct runs straight into the hill: lower only the hill, from the place where it reaches the rails to 12 m into the closed box
                sg=1 if u<a<=v else -1; w=a if sg>0 else b; x=next((x for x in np.arange(w-sg*12,w+sg*12,sg*1.) if G(x)>H(x)-1.5),w); u,v=sorted((x-sg*1.,w+sg*12))
            fall[len(flats)]=2.; flat(u,v,6.2)
    else: flat(a-22-12,a+pit(a),8.6); flat(b-pit(b),b+22+12,8.6)                             # portal: from the approach walls to the black wall in the tunnel
need=over&np.isin(kind,['Embankment','Viaduct','station','throat']); need=need|(np.r_[False,need[:-1]]|np.r_[need[1:],False])&(kind=='Embankment'); i=0
while i<len(cs):
    if not need[i]: i+=1; continue
    j=i
    while j+1<len(cs) and need[j+1] and kind[j+1]==kind[i] and j-i<29 and np.ptp(ch[i:j+2])<.45: j+=1
    flat(cs[i]-5.5,cs[j]+5.5,{'Embankment':7.5,'Viaduct':7.5,'station':18.,'throat':7.5}[kind[i]]); i=j+1
if sec.NAME=='hakata':                                                                    # from Yoshizuka to Hakata the terrain of the simulator contains the bank and the elevated tracks of the lines beside ours, up to rail level: down to street level below our viaduct
    def strip(s0,s1,wl,wr): ss=np.array([s0,(s0+s1)/2,s1]); P=np.array([at(x) for x in ss]); t=np.array([at(min(END,x+4))-at(x-4) for x in ss]); t/=np.linalg.norm(t,axis=1)[:,None]; l=np.c_[-t[:,1],t[:,0]]; return np.vstack([P+l*wl,(P-l*wr)[::-1]])
    ka=[(a,b,k) for a,b,k in spans if b>389700]; x=389700.; nl=0
    while x<END-1:
        k=next((k for a,b,k in ka if a<=x+1<b),'Viaduct'); e=min(x+50,END,*[v for a,b,_ in ka for v in(a,b) if v>x+5]); wl,wr={'station':(23.,14.),'throat':(23.,24.)}.get(k,(9.5,11.))   # left = east; station: right edge hidden below the platforms, the city buildings of an add-on stand on the ground 30 m to the right
        if not 391615<(x+e)/2<391735: i=np.unique(np.searchsorted(cs,np.linspace(x,e,6)).clip(0,len(cs)-1)); flats.append((strip(x-.5,min(END,e+.5),wl,wr),float(np.median([nt['ground'](gll(cp[i]+cl[i]*o)) for o in(-10,0,10)])))); nl+=1          # not across the river
        x=e
    print('street level',nl,'pieces')
if sec.NAME=='hakata':                                                                    # the terrain of the simulator holds banks and viaducts that the survey does not have, up to rail level (km 203.3-203.5: track hidden for 170 m). Nothing tells where, so the ground is set to the surveyed level below every open viaduct and bank, except over water and deep valleys
    og=np.array([nt['ground'](gll(cp+cl*o)) for o in(-7,0,7)]); g5=np.array([[np.isnan(v) for v in nt['tiles'](15,lambda k:nt['gsi'](k,'dem5a',15),gll(cp+cl*o))] for o in(-7,0,7)]); wet=g5.any(0); e=np.flatnonzero(np.diff(np.r_[0,wet.astype(int),0]))
    for a,b in zip(e[::2],e[1::2]): wet[a:b]=b-a>4                                             # brooks up to 40 m are lowered too, otherwise a wall would stay between the pieces
    wet=wet|np.r_[False,wet[:-1]]|np.r_[wet[1:],False]
    done=need|(cs>389700); gm=np.minimum(np.median(og,axis=0),ch-.8)
    for a,b in fused: done|=(cs>a-36)&(cs<b+36)
    todo=~done&~wet&np.isin(kind,['Embankment','Viaduct'])&(ch-og.min(0)<15); i=n0=0
    while i<len(cs):
        if not todo[i]: i+=1; continue
        j=i
        while j+1<len(cs) and todo[j+1] and kind[j+1]==kind[i] and j-i<9 and np.ptp(gm[i:j+2])<.8: j+=1
        flats.append((poly(cs[i]-5.5,cs[j]+5.5,{'Embankment':7.5,'Viaduct':9.5}[kind[i]]),float(min(np.median(gm[i:j+1]),ch[i:j+1].min()-.8)))); n0+=1; i=j+1
    print('surveyed ground',n0,'pieces,',todo.sum()/100,'km, water',(wet&np.isin(kind,['Embankment','Viaduct'])).sum()/100,'km')
ic=photo.incity(gll(cp)); nk=0                                                    # cities with photogrammetry: shaping the terrain also bends the houses and bridges on it. So only below our own track, with a short run-out, and not at all below bridges
if ic.any():
    cc=np.array([P.mean(0) for P,_ in flats]); near=np.array([int(np.argmin(((cp-c)**2).sum(1))) for c in cc]); K=[]
    for j,(F,i) in enumerate(zip(flats,near)):
        if not ic[i] or kind[i] in('portal','lowportal') or intun(cs[i]) or j in fall: K.append((F,j))
        else: nk+=1
    fall={n:fall[j] for n,(_,j) in enumerate(K) if j in fall}; flats=[F for F,_ in K]
    print('photogrammetry cities:',ic.sum()/100,'km, terrain pieces dropped',nk)
# where the track lies less than 4 m above the ground, the ground is held at the surveyed level or 0.8 m below the rail, whichever is lower. Cut photogrammetry lies on this ground, and the terrain of the simulator is up to 1.5 m off: without this the scanned ballast covered our track (km 33.4, km 65.5), and ground raised above the survey did the same (km 29.2). Everywhere, because the limits of the photogrammetry are not known
gm=np.median([nt['ground'](gll(cp+cl*o)) for o in(-5,-2,2,5)],axis=0); water=np.array([[np.isnan(v) for v in nt['tiles'](15,lambda k:nt['gsi'](k,'dem5a',15),gll(cp+cl*o))] for o in(-5,0,5)]).all(0); water=water&(kind=='Viaduct')
HIGH=(sec.NAME=='tohoku')&(kind=='Viaduct')&(ch-gm>=4)&(ch-gm<17)&ic                      # the terrain of the simulator holds banks that the survey does not have, up to rail level (north of Nippori): down to the surveyed level, as on the Hakata section
todo=np.isin(kind,['Embankment','Viaduct','station','throat'])&~water&((ch-gm<4)|HIGH)&((sec.NAME!='tokaido')|(cs>1300))&(ic|~need)&((sec.NAME!='hakata')|ic)       # Tokyo stands high enough above the streets
todo&=~np.array([bridge(x) for x in cs])                                                  # FlattenMode pulls the photogrammetry down like ExcludeTIN: a bridge above it would be cut through (Hamamatsucho)
todo&=~((cs>sgw[0])&(cs<sgw[1])); CUT=shapely.unary_union([shapely.make_valid(shapely.Polygon(P)) for P in tin])
for a,b in fused:
    if not photo.incity(gll(at((a+b)/2)[None]))[0]: todo&=~((cs>a-36)&(cs<b+36))
i=nn=0
while i<len(cs):
    if not todo[i]: i+=1; continue
    j=i
    while j+1<len(cs) and todo[j+1] and kind[j+1]==kind[i] and j-i<29 and HIGH[j+1]==HIGH[i] and ((np.ptp(ch[i:j+2])<.45 and np.ptp(gm[i:j+2])<.6) or (HIGH[i] and j-i<9 and np.ptp(gm[i:j+2])<1.)): j+=1
    u,v=max(0,cs[i]-6.),min(END,cs[j]+6.); alt=min(H(u)-.8,H(v)-.8,H((u+v)/2)-.8,float(np.median(gm[i:j+1]))); F=shapely.make_valid(shapely.Polygon(poly(u,v,8.5 if HIGH[i] else {'station':17.,'throat':6.}.get(kind[i],5.6)))).intersection(CUT)
    F=F.intersection(shapely.union(CUT.intersection(F.buffer(9)).buffer(-2.),shapely.make_valid(shapely.Polygon(poly(u,v,4.)))))                       # with its run-out inside the cut, so that houses and bridges beside it are not pulled down
    for G_ in getattr(F,'geoms',[F]):
        if G_.geom_type=='Polygon' and G_.area>20: fall[len(flats)]=2.; flats.append((np.array(G_.simplify(.1).exterior.coords)[:-1],alt)); nn+=1
    i=j+1
if sec.NAME=='tokaido':
    for P,h in SG.flats(): fall[len(flats)]=2.; flats.append((sec.loc(SG.T2G(P)),h))
    for a in np.arange(-436.,-200.,40.):                                                  # Tohoku tracks north of Tokyo station: ground at the surveyed level, with its run-out inside the cut
        P=sec.loc(tokyo_west.geo(np.array(tokyo_west.approach(.4,2.3,a,min(a+40.5,-196.)).exterior.coords)[:-1])); fall[len(flats)]=2.; flats.append((P,float(np.median(nt['ground'](gll(P))))))
opn=np.isin(kind,['Embankment','Viaduct','station','throat'])&(ch-gm<4)&~water&~todo&~need; print('ground held at the survey',nn,'pieces',todo.sum()/100,'km, low track without',opn.sum()/100,'km')
print('flattened',len(flats),'pieces,',round(need.sum()/100,1),'km', {k:int((need&(kind==k)).sum()*10) for k in('Embankment','Viaduct','station','throat')}); pickle.dump(flats,open(sec.f('flats.pkl'),'wb'))
NF=sec.C['files']; X0,X1=min(o[1] for o in obj),max(o[1] for o in obj)+1; f=[[] for _ in range(NF)]; key=lambda x:NF-1-int((x-X0)/(X1-X0)*NF)
SO,S_=None,at(END if sec.NAME!='sanyo' else 0)                                          # Shin-Osaka (on the seam of two sections) and Hakata are made for their places: nothing of ours stays between their ends
if sec.NAME in('tokaido','sanyo'): import shinosaka as SO
if sec.NAME=='hakata': import hakata as SO
ours=lambda o:SO and abs(S_-np.array(o[1:3])).max()<1500 and SO.mine(*sec.geo(np.array(o[1:3])))
def rest(P):
    """what is left of a polygon outside these stations"""
    if SO is None or abs(P.mean(0)-S_).max()>2500: return [P]
    q=SO.outside(sec.geo(P),sec.loc); return [P] if q is None else q
for k,o in enumerate(obj): ours(o) or f[key(o[1])].append(so(k,o))
if sec.NAME=='tokaido':
    for n,lo,la,h in SG.placed(): x=sec.loc((lo,la)); f[key(x[0])].append(so('shinagawa/'+n,(n,float(x[0]),float(x[1]),h,0.)))
handm={id(P) for P in own}
for k,Q,x,u in [(k,P,EX(id(P) in handm,True),'poly/') for k,P in enumerate(polys)]+[(k,P,EX(True,False),'tin/') for k,P in enumerate(tin)]+[(k,P,GREEN,'green/') for k,P in enumerate(green)]:
    for m,P in enumerate(rest(Q)): f[key(P[:,0].mean())].append(f'    <Polygon altitude="0">\n'+At('UniqueGUID','359C73E8-06BE-4FB2-ABCB-EC942F7761D0','GUID','{'+str(uuid.uuid5(NS,sec.uid(u+str(k)+(f'/{m}' if m else ''))))+'}')+x+''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%geo(*v) for v in P)+'    </Polygon>\n')
for k,(Q,h) in enumerate(flats):
    for m,P in enumerate(rest(Q)): f[key(P[:,0].mean())].append(f'    <Polygon altitude="{h:.2f}">\n'+At('UniqueGUID','359C73E8-06BE-4FB2-ABCB-EC942F7761D0','GUID','{'+str(uuid.uuid5(NS,sec.uid('flat/'+str(k)+(f'/{m}' if m else ''))))+'}')+At('FlattenMode','065E9D4D-6984-4D2A-91FD-3C33C4F53B22','UINT8',1)+At('FlattenFalloff','5548FDB5-2267-4328-8E6F-FD0A45ADEC8F','FLOAT32','%.6f'%fall.get(k,8.))+''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%geo(*v) for v in P)+'    </Polygon>\n')
if os.path.exists(sec.f('huegel.pkl')):                                                       # banks beside the viaducts, see huegel.py
    for P,h,(a,b) in pickle.load(open(sec.f('huegel.pkl'),'rb')):
        if photo.incity(sec.geo(P.mean(0)))[0]: continue                                       # with photogrammetry these are no lumps but the real railways
        f[key(P[:,0].mean())].append(f'    <Polygon altitude="{h:.2f}">\n'+At('UniqueGUID','359C73E8-06BE-4FB2-ABCB-EC942F7761D0','GUID','{'+str(uuid.uuid5(NS,sec.uid(f'huegel/{a:.0f}')))+'}')+At('FlattenMode','065E9D4D-6984-4D2A-91FD-3C33C4F53B22','UINT8',1)+At('FlattenFalloff','5548FDB5-2267-4328-8E6F-FD0A45ADEC8F','FLOAT32','8.000000')+''.join('        <Vertex lat="%.9f" lon="%.9f"/>\n'%geo(*v) for v in P)+'    </Polygon>\n')
for k,x in enumerate(f): open(f'{OUT}/{sec.C["xml"]}_{k+1:02d}.xml','w').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(x)+'</FSData>\n')
print('polygons',len(polys),'per file',[len(x) for x in f])
