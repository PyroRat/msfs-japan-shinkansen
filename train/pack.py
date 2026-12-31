"""New trains into a copy of the finished package: cars, open cars, leaves, rooms, gate leaves, textures, module.  pack.py SRC OUT VERSION TEX [WASM]
SRC: community/japan-shinkansen-trains, also an already updated one. Example, from the folder train: python pack.py ../community/japan-shinkansen-trains ../out/japan-shinkansen-trains 1.1.0 tex"""
import sys,os,json,shutil,time,struct,re
import tueren as NT,asobo as A,numpy as np
import build as B
from ktx import *
SRC,P,VER,TEX=sys.argv[1:5]; WASM=sys.argv[5] if len(sys.argv)>5 else None; shutil.rmtree(P,ignore_errors=True); shutil.copytree(SRC,P); D=P+'/SimObjects/Misc/N700S_Zug_A'; rep={}
def put(d,q,prims,L=()): assert os.path.exists(f'{D}/{d}/{q}.gltf'),q; A.write(f'{D}/{d}/{q}',q,prims,L); rep[d+'/'+q]=len(prims[0][0][3])
cfg=open(D+'/sim.cfg',newline='').read(); nl='\r\n' if '\r\n' in cfg else '\n'; n0=0; extra=''
for d in os.listdir(D):                                                       # made anew below
    if d.endswith(('_h','_k')) or d=='model.leaf_head_r': shutil.rmtree(f'{D}/{d}')
cfg=re.sub(r'\[fltsim\.\d+\]\s+title=N700S_A_(?:\w+_[HK]|Leaf_Head_R)\s+model=\S+\s+texture=\s*','',cfg); n0=len(re.findall(r'\[fltsim',cfg))
for s in('','_K','_H'):
    B.SERVICE=(s or '_n')[1].lower()
    for t,(kind,_) in NT.KIND.items():
        L=NT.lamps(t) if t in('Head','Tail') else []; n=B.NAMES[kind]
        for pre in('','door_'):
            d=f'model.{pre}{t.lower()}'
            if s:
                shutil.copytree(f'{D}/{d}',f'{D}/{d}{s.lower()}'); d+=s.lower(); extra+=f'[fltsim.{n0}]{nl}title=N700S_A_{"Door_" if pre else ""}{t}{s}{nl}model={d[6:]}{nl}texture={nl}{nl}'; n0+=1
            for k in range(5):
                if s and k>=3: continue                                       # too far away for the display
                if pre and k<3: put(d,f'N700S_Door_{t}_LOD{k:02d}',NT.car(t,k)[0],L)
                else: put(d,f'{n}_LOD{k:02d}',NT.shell(t,k),L)
        if t!='Pantograph' and not s:
            if t=='Head': shutil.copytree(f'{D}/model.leaf_head',f'{D}/model.leaf_head_r'); extra+=f'[fltsim.{n0}]{nl}title=N700S_A_Leaf_Head_R{nl}model=leaf_head_r{nl}texture={nl}{nl}'; n0+=1
            for k in(0,1):
                put('model.leaf_'+t.lower(),f'N700S_Leaf_{t}_LOD{k:02d}',NT.leaf(t,k,0 if t=='Head' else None))
                if t=='Head': put('model.leaf_head_r',f'N700S_Leaf_{t}_LOD{k:02d}',NT.leaf(t,k,1))
            put('model.room_'+t.lower(),f'N700S_Room_{t}_LOD00',NT.room(t))
cfg=cfg.replace('[General]',extra+'[General]',1); open(D+'/sim.cfg','w',newline='').write(cfg)
for q,new in(('Head',(5.68,-11.68)),('Mid',(9.665,-11.69)),('Tail',(-5.68,9.665))):                 # gate leaves in front of the car doors
    for e in'FB':
        f=f'{D}/model.gate_{q.lower()}_{e.lower()}/N700S_Gate_{q}_{e}_LOD00'; g=json.load(open(f+'.gltf')); a=g['accessors'][0]; b=bytearray(open(f+'.bin','rb').read()); Z=[]
        zs=[struct.unpack_from('<f',b,36*i+8)[0] for i in range(a['count'])]; mid=(min(zs)+max(zs))/2; pick=min if e=='F' else max; old={s:pick(z for z in zs if (z>mid)==s) for s in(True,False)}
        for z,i in zip(zs,range(a['count'])):
            s=z>mid; z+=(max(new) if s else min(new))-old[s]; struct.pack_into('<f',b,36*i+8,z); Z.append(struct.unpack('<f',struct.pack('<f',z))[0])
        bb=g['asset']['extensions']['ASOBO_asset_optimized']; a['min'][2]=bb['BoundingBoxMin'][2]=min(Z); a['max'][2]=bb['BoundingBoxMax'][2]=max(Z); open(f+'.bin','wb').write(b); json.dump(g,open(f+'.gltf','w'))
for t in('ALBD','COMP','EMIS','NORM'):
    f=f'{D}/texture/N700S_{t}.PNG.KTX2'; b=bytearray(open(f,'rb').read()); lv=levels(b); im=Image.open(f'{TEX}/N700S_{t}.png').convert('RGB'); w=next(s for s in(4096,2048,1024,512) if ((s+3)//4)**2*16==lv[0][1])
    if im.size[0]!=w: im=im.resize((w,w),Image.BOX)
    im=np.asarray(im); print(t,w,flush=True)
    if t=='NORM': v=im/127.5-1; v=v/np.linalg.norm(v,axis=-1,keepdims=True); M=[(np.sign(q)*np.sqrt(abs(q)))[...,:2] for q in mips(v,len(lv),nrm=True)]; E=snorm_enc
    else: M=mips(im,len(lv),srgb=t!='COMP'); E=bc7enc
    for (o,n),m in zip(lv,M): e=E(m); assert len(e)==n,(t,len(e),n); b[o:o+n]=e
    open(f,'wb').write(b)
if WASM: shutil.copy(WASM,P+'/modules/japan-shinkansen.wasm')
now=int((time.time()+11644473600)*1e7); F=[]
for r,_,fs in os.walk(P):
    for f in fs:
        q=os.path.join(r,f); n=os.path.relpath(q,P).replace(os.sep,'/')
        if n not in('layout.json','manifest.json'): F.append({'path':n,'size':os.path.getsize(q),'date':now})
F.sort(key=lambda x:x['path'].lower()); open(P+'/layout.json','w',newline='\r\n').write(json.dumps({'content':F},indent=2))
m=json.load(open(P+'/manifest.json')); m['package_version']=VER; m['total_package_size']=str(sum(x['size'] for x in F)).zfill(len(m['total_package_size'])); open(P+'/manifest.json','w',newline='\r\n').write(json.dumps(m,indent=2))
print(len(F),n0,'Titel',rep)
