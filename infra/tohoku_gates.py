"""Platform gates for the 10 cars of E5 and H5 at Omiya and at tracks 22 and 23 of Tokyo. Fixed parts -> models TKD_Gate_Fixed_O01 .. T10 and scene/tohoku_gates.xml; moving leaves -> E5_Gates in the train package, the module moves them (drive/engine.cpp).
O = to Omiya (car 10 in front), T = to Tokyo (car 1 in front), 01 = place in the running train. The platforms of Ueno are below the ground and not modelled, so there are no gates.
SECTION=tohoku python tohoku_gates.py MODELDIR SCENEDIR TRAINPACKAGE   (after tohoku_line.py)"""
import sys,os,json,shutil,uuid,time,pickle,types,numpy as np
import imodels as im,imodels_ids as ids,tokyo as T,omiya as S
from tokyo_line import loc
OUT,SC,PK=sys.argv[1:4]; BACK=225.                                                       # from the middle of the first car to the middle of the last one
# --- scene: every car has its fixed part, plain fence goes on to both ends of the platform
L=pickle.load(open('tohoku_line.pkl','rb')); X=[]; _f=np.arange(T.F[0],T.F[-1],1.)
def on(name,g,d):                                                                       # is this point of the track beside the platform
    if name=='Omiya': s=S.plan([g])[0][0]; e=next(x for r,x in S.SPF if r==('17;18' if d==0 else '13;14')).bounds; return e[0]+2<s<e[2]-2
    k=23 if d==0 else 22; q=T.pts(_f,T.off(k,_f)); f=_f[np.hypot(*(q-loc(g)).T).argmin()]; p=next(x for x in T.PLAT if x[0]==22); return p[2]+1<f<p[3]-1
def put(name,t,x,half):
    g=lambda x:np.array([np.interp(x/10,np.arange(len(t['z'])),t['g'][:,j]) for j in(0,1)]); a,b=g(x+half),g(x-half); lo,la=(a+b)/2; h=np.degrees(np.arctan2((a[0]-b[0])*np.cos(np.radians(la)),a[1]-b[1]))%360; n=len(X)
    X.append(f'    <SceneryObject instanceId="{{{uuid.uuid5(uuid.NAMESPACE_URL,f"n700s/tohoku/gate/{n}")}}}" lat="{la:.9f}" lon="{lo:.9f}" alt="{np.interp(x/10,np.arange(len(t["z"])),t["z"]):.3f}" pitch="0" bank="0" heading="{h:.4f}" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(name)}" scale="1.0"/>\n    </SceneryObject>\n')
for d,t in enumerate(L['tr']):
    at=lambda x:np.array([np.interp(x/10,np.arange(len(t['z'])),t['g'][:,j]) for j in(0,1)])
    for name,node in t['stops']:
        if name=='Ueno': continue
        s0=node*10.; END=(len(t['z'])-1)*10.; assert on(name,at(s0+8),d) and on(name,at(s0-BACK-8),d),(name,d)
        for c in range(10): put(f'TKD_Gate_Fixed_{"OT"[d]}{c+1:02d}',t,s0-25*c,8.75)
        for x,sg in((s0+8,1),(s0-BACK-8,-1)):
            while True:
                g=next((g for g in range(12,0,-1) if 6<x+sg*g<END-6 and on(name,at(x+sg*g),d)),0) if not(16<x+sg*10<END-16 and on(name,at(x+sg*10),d)) else 10
                if not g: break
                put(f'TKD_Gate_End_{g:02d}',t,x+sg*g/2,5.); x+=sg*g
        print(name,'OT'[d],'fence ends',round(x))
open(SC+'/tohoku_gates.xml','w',newline='\n').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(X)+'</FSData>\n'); print(len(X),'pieces')
# --- fixed parts
C=[f'{o}{i:02d}' for o in 'OT' for i in range(1,11)]
for c in C: im.export(f'TKD_Gate_Fixed_{c}',lambda d:im.gatefix(c,d),[25,8,3,1],out=OUT)
# --- moving leaves, their small texture is the one of the other gates
sys.path.insert(0,'../train'); import asobo as A
D=PK+'/SimObjects/Misc/E5_Gates'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+'/texture'); src='../community/japan-shinkansen-trains/SimObjects/Misc/N700S_Zug_A/texture'; [shutil.copy(f'{src}/{f}',D+'/texture') for f in os.listdir(src) if f.startswith('GATE_')]
g=types.SimpleNamespace(TILES={'gate':(0,0,512,256),'white':(0,256,128,128),'black':(128,256,64,64)}); g.tile_uv=lambda n,a,b:((g.TILES[n][0]+3+a*(g.TILES[n][2]-6))/512,(g.TILES[n][1]+3+b*(g.TILES[n][3]-6))/512); im.at=im.B.at=g; cfg='[VERSION]\nMajor=1\nMinor=0\n\n'; k=0
for c in C:
    for sg,e in((1,'F'),(-1,'B')):
        m=f'model.gate_{c}_{e}'.lower(); n=f'E5_Gate_{c}_{e}_LOD00'; os.makedirs(f'{D}/{m}'); A.write(f'{D}/{m}/{n}',n,[(im.leaves(c,sg,2).done(),A.body(1.))]); s=open(f'{D}/{m}/{n}.gltf').read().replace('N700S_Body','GATE').replace('N700S_','GATE_'); open(f'{D}/{m}/{n}.gltf','w').write(s)
        for f in('exterior','interior'): open(f'{D}/{m}/{f}.xml','w').write(f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo>\n\t<LODS>\n\t\t<LOD minSize="1" ModelFile="{n}.gltf"/>\n\t</LODS>\n</ModelInfo>\n')
        open(f'{D}/{m}/model.CFG','w').write('[models]\nexterior = exterior.xml\ninterior = interior.xml\n'); cfg+=f'[fltsim.{k}]\ntitle=E5_Gate_{c}_{e}\nmodel={m[6:]}\ntexture=\n\n'; k+=1
q=open(PK+'/SimObjects/Misc/E5_Shinkansen/sim.cfg',encoding='utf-8').read(); open(D+'/sim.cfg','w').write(cfg+q[q.index('[General]'):].replace('\r','') if '[General]' in q else cfg)
old={x['path']:x['date'] for x in json.load(open(PK+'/layout.json'))['content']}; now=int((time.time()+11644473600)*1e7)
F=sorted((os.path.relpath(os.path.join(r,f),PK).replace(os.sep,'/') for r,_,fs in os.walk(PK) for f in fs if f not in('layout.json','manifest.json')),key=str.lower); F=[dict(path=f,size=os.path.getsize(f'{PK}/{f}'),date=old.get(f,now)) for f in F]
open(PK+'/layout.json','w',newline='\n').write(json.dumps(dict(content=F),indent=2)); m=json.load(open(PK+'/manifest.json')); m['total_package_size']=str(sum(x['size'] for x in F)).zfill(20); open(PK+'/manifest.json','w',newline='\n').write(json.dumps(m,indent=2)); print(k,'moving leaves,',len(F),'files in the package')
