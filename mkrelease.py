"""Release: one package (V1.0 without EFB app). mkrelease.py <built SDK package> <simobjects packages, separated by commas: N700S,Tohoku,Sound> <outdir> <version> <japan-shinkansen.wasm>"""
import os,sys,shutil,json,glob
SDK,SO,OUT,V,WASM=sys.argv[1:6]; N='japan-shinkansen'; P=f'{OUT}/{N}'; shutil.rmtree(P,ignore_errors=True); os.makedirs(P+'/modules')
shutil.copytree(SDK+'/scenery',P+'/scenery'); shutil.copy(SDK+'/bglIndex.bout',P); [shutil.copytree(o+'/SimObjects',P+'/SimObjects',dirs_exist_ok=True) for o in SO.split(',')]; shutil.copy(WASM,P+'/modules/japan-shinkansen.wasm')
C=f'{P}/ContentInfo/{N}'; os.makedirs(C); shutil.copy(glob.glob(SDK+'/ContentInfo/*/Thumbnail.jpg')[0],C); w=lambda f,d:open(f,'w',newline='\r\n').write(json.dumps(d,indent=2)); w(C+'/ContentHistory.json',{'package-name':N,'items':[]})
F=sorted(os.path.relpath(os.path.join(r,f),P).replace(os.sep,'/') for r,_,fs in os.walk(P) for f in fs)
L=[dict(path=f,size=os.path.getsize(f'{P}/{f}'),date=134429680000000000) for f in F]; w(P+'/layout.json',dict(content=L))
w(P+'/manifest.json',{'dependencies':[],'content_type':'SCENERY','title':'Japan Shinkansen','manufacturer':'','creator':'Japan Shinkansen Project','package_version':V,'minimum_game_version':'1.9.37','minimum_compatibility_version':'9.35.0.265','export_type':'Community','builder':'Microsoft Flight Simulator 2024','package_order_hint':'CUSTOM_LOCAL_SCENERY','release_notes':{'neutral':{'LastUpdate':'','OlderHistory':''}},'total_package_size':str(sum(x['size'] for x in L)).zfill(20)})
# checks
bg=[f for f in F if f.lower().endswith('.bgl')]; assert len(bg)==len(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/sdk-project/PackageSources/scene/*.xml'))+1,bg; idx=open(P+'/bglIndex.bout','rb').read()
for f in bg: assert f.replace('/','\\').lower().encode() in idx.lower(),f
bad=[f for f in F if any(k in f.lower() for k in('test','.wav'))]; assert not bad,bad
assert all('/JST_Ton_' in f for f in F if 'soundai' in f.lower() or f.lower().endswith('.pck')); assert any(f.endswith('.PCK') for f in F),'sound package missing'
import re
for g in glob.glob(P+'/SimObjects/**/*.gltf',recursive=True):
    d=json.load(open(g)); 
    for b in d.get('buffers',[]): assert os.path.exists(os.path.join(os.path.dirname(g),b['uri'])),g
    for i in d.get('images',[]): assert glob.glob(P+'/SimObjects/Misc/*/texture*/'+os.path.basename(i['uri'])+'*') or glob.glob(P+'/SimObjects/Misc/*/texture*/'+os.path.basename(i['uri']).upper()+'*'),(g,i)
print(len(F),'Dateien',round(sum(x['size'] for x in L)/1e6,1),'MB, in Ordnung')
