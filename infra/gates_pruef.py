"""Does every moving pair of gate leaves of the module have its fixed part at the same place, and the other way round? python infra/gates_pruef.py FILE.json ...   (files from TORE=FILE.json node modul/fahrplan_test.mjs ..., one per station)
--setzen: first moves the fixed parts of Shin-Osaka and Hakata, which stand on the axis of the model, exactly to the leaves (after shinosaka.py and hakata.py)"""
import os,re,sys,glob,json,numpy as np,xml.etree.ElementTree as E
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); P='sdk-project/PackageSources/'
name={re.search(r'guid="\{?([^"}]+)',t)[1].lower():os.path.basename(f)[:-4] for f in glob.glob(P+'modelLib/TKD_Gate_*.xml') for t in[open(f,encoding='utf-8').read()]}
def pairs(f):
    L=json.load(open(f)); B=[x for x in L if x[0].endswith('_B')]
    for t,la,lo,z,_,_,h in(x for x in L if x[0].endswith('_F')):
        b=min((x for x in B if x[0][:-1]==t[:-1]),key=lambda x:np.hypot(x[1]-la,(x[2]-lo)*.8)+abs((x[6]-h+180)%360-180)); yield t,(la+b[1])/2,(lo+b[2])/2,z,h      # middle between both leaves, open or closed
if '--setzen' in sys.argv:
    sys.argv.remove('--setzen'); Q=[x for f in sys.argv[1:] for x in pairs(f) if 'Gate_C' in x[0]]
    for f in('shinosaka','hakata'):
        def move(m):
            g=re.search(r'LibraryObject name="\{?([^"}]+)',m[0])[1].lower()
            if 'Fixed' not in name.get(g,''): return m[0]
            la,lo=(float(re.search(k+r'="([^"]+)',m[0])[1]) for k in('lat','lon')); q=[x for x in Q if x[0][14:16]==name[g][-2:] and np.hypot(x[1]-la,(x[2]-lo)*.83)*111195<.6]; assert len(q)==1,(f,name[g],la,lo,len(q)); q=q[0]
            return re.sub(r'heading="[^"]+"',f'heading="{q[4]%360:.4f}"',re.sub(r'lon="[^"]+"',f'lon="{q[2]:.9f}"',re.sub(r'lat="[^"]+"',f'lat="{q[1]:.9f}"',m[0],count=1),count=1),count=1)
        p=P+f'scene/{f}.xml'; s=open(p,encoding='utf-8',newline='').read(); open(p,'w',encoding='utf-8',newline='').write(re.sub(r'<SceneryObject .*?</SceneryObject>',move,s,flags=re.S))
S=[(name[g],float(o.get('lat')),float(o.get('lon')),float(o.get('alt')),float(o.get('heading')),os.path.basename(f)) for f in sorted(glob.glob(P+'scene/*.xml')) for o in E.parse(f).getroot() if o.tag=='SceneryObject' for g in[o.find('LibraryObject').get('name').strip('{}').lower()] if g in name]
A=np.array([x[1:5] for x in S]); bad=[]; hit=set(); worst=np.zeros(3); n=0; seen=set()
for f in sys.argv[1:]:
    for t,la,lo,z,h in pairs(f):
        k=re.match(r'(N700S_A|E5)_Gate_([COT])(\d\d)_F',t); want='TKD_Gate_Fixed_'+('' if k[2]=='C' else k[2])+k[3]; key=(want,round(la,5),round(lo,5))
        if key in seen: continue
        seen.add(key); n+=1; c=np.cos(np.radians(la)); d=np.hypot((A[:,0]-la)*111195,(A[:,1]-lo)*111195*c); near=np.flatnonzero(d<6); own=[i for i in near if S[i][0]==want and d[i]<1]
        if len(own)!=1: bad.append(f'{os.path.basename(f)} {t} {la:.6f} {lo:.6f}: {len(own)} fixed parts'); continue
        i=own[0]; hit.add(i); e=np.array([d[i],abs(A[i,2]-z),abs((A[i,3]-h+180)%360-180)]); worst=np.maximum(worst,e)
        if e[0]>.15 or e[1]>.15 or e[2]>.3: bad.append(f'{os.path.basename(f)} {t}: {e.round(2)} {S[i][5]}')
        r=np.radians(h); x,y=(A[near,1]-lo)*111195*c,(A[near,0]-la)*111195; side=abs(x*np.cos(r)-y*np.sin(r))
        if any(s<1.5 and j!=i for s,j in zip(side,near)): bad.append(f'{t} {la:.6f} {lo:.6f}: a second fence at the same place {[S[j][0] for j in near if j!=i]}')
free=[S[i] for i in range(len(S)) if 'Fixed' in S[i][0] and i not in hit]
print(n,'moving gates,',sum('Fixed' in s[0] for s in S),'fixed parts; largest difference',worst[0].round(3),'m,',worst[1].round(3),'m height,',worst[2].round(3),'degrees'); print(len(free),'fixed parts without moving gates in these files:',sorted({f'{s[5]} {s[1]:.2f} {s[2]:.2f}' for s in free}))
for b in bad[:25]: print('ERROR',b)
print(len(bad),'errors'); sys.exit(bool(bad))
