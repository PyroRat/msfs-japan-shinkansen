"""Writes the door cars and door leaves into an existing japan-shinkansen-trains package again and renews layout and manifest."""
import sys,os,json,nacht_tueren as NT,asobo as A
P=sys.argv[1]; D=P+'/SimObjects/Misc/N700S_Zug_A'
for t in('Head','Tail','Standard','Pantograph','Green'):
    L=NT.lamps(t) if t in('Head','Tail') else []
    for k in range(3): q=f'N700S_Door_{t}_LOD{k:02d}'; f=f'{D}/model.door_{t.lower()}/{q}'; assert os.path.exists(f+'.gltf'); A.write(f,q,NT.car(t,k)[0],L)
    if t!='Pantograph':
        for k in(0,1): q=f'N700S_Leaf_{t}_LOD{k:02d}'; f=f'{D}/model.leaf_{t.lower()}/{q}'; assert os.path.exists(f+'.gltf'); A.write(f,q,NT.leaf(t,k))
import re,shutil                                                                # entrance rooms: own objects, one part per file
C=open(D+'/sim.cfg',newline='').read(); nl='\r\n' if '\r\n' in C else '\n'
for t in('Head','Tail','Standard','Green'):
    M=f'{D}/model.room_{t.lower()}'; os.makedirs(M,exist_ok=True); q=f'N700S_Room_{t}_LOD00'; A.write(f'{M}/{q}',q,NT.room(t))
    x=f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo>\n\t<LODS>\n\t\t<LOD minSize="6" ModelFile="{q}.gltf"/>\n\t</LODS>\n</ModelInfo>\n'
    for n in('exterior.xml','interior.xml'): open(f'{M}/{n}','w',newline='\r\n').write(x)
    shutil.copy(f'{D}/model.leaf_{t.lower()}/model.CFG',M+'/model.CFG')
    if f'N700S_A_Room_{t}' not in C: n=max(map(int,re.findall(r'\[fltsim\.(\d+)\]',C)))+1; C=C.replace('[General]',f'[fltsim.{n}]{nl}title=N700S_A_Room_{t}{nl}model=room_{t.lower()}{nl}texture={nl}{nl}[General]',1)
open(D+'/sim.cfg','w',newline='').write(C)
F=[]
for r,_,fs in os.walk(P):
    for f in fs:
        q=os.path.join(r,f); n=os.path.relpath(q,P).replace(os.sep,'/')
        if n not in('layout.json','manifest.json'): F.append({'path':n,'size':os.path.getsize(q),'date':134428824610000000})
F.sort(key=lambda x:x['path'].lower()); open(P+'/layout.json','w',newline='\r\n').write(json.dumps({'content':F},indent=2))
m=json.load(open(P+'/manifest.json')); m['package_version']='0.4.3'; m['total_package_size']=str(sum(x['size'] for x in F)); open(P+'/manifest.json','w',newline='\r\n').write(json.dumps(m,indent=2)); print(len(F),m['total_package_size'])
