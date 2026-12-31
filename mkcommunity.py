"""Ready-made SimObject package for the Community folder. Input: the models that the SDK has compiled (Packages/... of the project)."""
import os,sys,shutil,json,glob
import nacht_tueren as NT, asobo as A
SRC,OUT=sys.argv[1],sys.argv[2]; P=OUT+'/japan-shinkansen-trains'; shutil.rmtree(P,ignore_errors=True)
def w(f,t): os.makedirs(os.path.dirname(f),exist_ok=True); open(f,'w',encoding='utf-8',newline='\r\n').write(t)
CARS=[('Head','head','N700S_EndCar_Head'),('Tail','tail','N700S_EndCar_Tail'),('Standard','standard','N700S_MidCar_Standard'),('Pantograph','pantograph','N700S_MidCar_Pantograph'),('Green','green','N700S_MidCar_Green')]
SIZE=[45,22,9,2.5,0]
VEH='''
[General]
category=GroundVehicle

[contact_points]
wheel_radius=0.5
static_pitch=0.0
static_cg_height=0

[DesignSpecs]
max_speed_mph = 200
acceleration_constants = 0.3, 0.4
deceleration_constants = 0.2, 0.4
'''
def lods(names): return '\t<LODS>\n'+''.join(f'\t\t<LOD minSize="{s:g}" ModelFile="{n}.gltf"/>\n' for n,s in names)+'\t</LODS>\n'
def sizes(srcdir,n):
    import xml.dom.minidom as M
    return [float(x.getAttribute('minSize')) for x in M.parse(f'{srcdir}/{n}.xml').getElementsByTagName('LOD')]
def built(src,name,d,lights=(),night=None):
    """take over a model from the SDK build, brighter night texture and lights added"""
    shutil.copy(f'{src}/{name}.bin',d); g=json.load(open(f'{src}/{name}.gltf'))
    if night:
        for m in g['materials']: m['emissiveFactor']=[night]*3
    A.add_lights(g,list(lights)); json.dump(g,open(f'{d}/{name}.gltf','w'),separators=(',',':'))
S=SRC+'/SimObjects/Misc'; D=P+'/SimObjects/Misc/N700S_Zug_A'; cfg='[VERSION]\nMajor=1\nMinor=0\n'; count=0
def model(title,names,sz,make):
    global cfg,count
    sub=title.lower(); m=f'{D}/model.{sub}'; os.makedirs(m); make(m); x='<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo>\n'+lods(list(zip(names,sz)))+'</ModelInfo>\n'
    w(m+'/exterior.xml',x); w(m+'/interior.xml',x); w(m+'/model.CFG','[models]\nexterior = exterior.xml\ninterior = interior.xml\n'); cfg+=f'\n[fltsim.{count}]\ntitle=N700S_A_{title}\nmodel={sub}\ntexture=\n'; count+=1
for t,sub,n in CARS:
    src=f'{S}/N700S/model.{sub}'; sz=sizes(os.environ['XMLDIR']+f'/N700S/model.{sub}',n); L=NT.lamps(t) if t in('Head','Tail') else []
    names=[f'{n}_LOD{k:02d}' for k in range(5)]; model(t,names,sz,lambda m:[built(src,q,m,L,NT.NIGHT) for q in names])
    o=[f'N700S_Door_{t}_LOD{k:02d}' for k in range(3)]                       # same car with open door ways, shown only while the train stands at a platform
    def make(m): [A.write(f'{m}/{q}',q,NT.car(t,k)[0],L) for k,q in enumerate(o)]; [built(src,q,m,L,NT.NIGHT) for q in names[3:]]
    model('Door_'+t,o+names[3:],sz,make)
for t in('Head','Tail','Standard','Green'):
    o=[f'N700S_Leaf_{t}_LOD{k:02d}' for k in(0,1)]; model('Leaf_'+t,o,[12,1.5],lambda m:[A.write(f'{m}/{q}',q,NT.leaf(t,k)) for k,q in enumerate(o)])
for c in('Head','Mid','Tail'):
    for k in 'FB': n=f'N700S_Gate_{c}_{k}_LOD00'; model(f'Gate_{c}_{k}',[n],[1],lambda m:built(f'{S}/N700S_Gate/model.{c}{k}',n,m))
for t in('Near','Far'):
    o=[f'N700S_Light_{t}_LOD{k:02d}' for k in(0,1)]; model('Light_'+t,o,[8,0],lambda m:[A.write(f'{m}/{q}',q,*NT.stationlight(t,k)) for k,q in enumerate(o)])
w(D+'/sim.cfg',cfg+VEH); os.makedirs(D+'/texture')
for t in('N700S','N700S_Gate'):
    for f in glob.glob(f'{S}/{t}/texture/*.KTX2*'): shutil.copy(f,D+'/texture')
files=[]; total=0
for r,_,fs in os.walk(P):
    for f in fs: q=os.path.join(r,f); n=os.path.getsize(q); total+=n; files.append({'path':os.path.relpath(q,P).replace(os.sep,'/'),'size':n,'date':134428824610000000})
files.sort(key=lambda x:x['path'].lower())
w(P+'/layout.json',json.dumps({'content':files},indent=2))
w(P+'/manifest.json',json.dumps({'dependencies':[],'content_type':'MISC','title':'Japan Shinkansen Trains','manufacturer':'','creator':'Japan Shinkansen Project','package_version':'0.4.0','minimum_game_version':'1.9.37','minimum_compatibility_version':'9.35.0.265','export_type':'Community','builder':'Microsoft Flight Simulator 2024','package_order_hint':'CUSTOM_SIMOBJECTS','release_notes':{'neutral':{'LastUpdate':'','OlderHistory':''}},'total_package_size':str(total)},indent=2))
print(len(files),total)
