"""renders the finished package with Blender as Python module (bpy): shot.py PACKAGE OUTDIR VIEW...   views: see V"""
import sys,os,json,subprocess
DIR=os.path.dirname(os.path.abspath(__file__)); PKG,O=sys.argv[1:3]
V={'zug':dict(pos=(27,10,3.6),at=(8,0,1.8),lens=36,res=(1600,800)),'tuer':dict(pos=(13,9.5,3.4),at=(6.2,1.3,2.2),lens=44,res=(1000,660)),'nah':dict(pos=(8.3,6.2,2.7),at=(5.8,1.4,2.3),lens=46,res=(900,700)),'hin':dict(pos=(-6,9,3.2),at=(-12,1.3,2.3),lens=36,res=(1000,660)),'nacht':dict(pos=(26,9,3.4),at=(8,0,1.8),lens=38,res=(1000,660)),'cull':dict(pos=(10,9,3.4),at=(3,1,2),lens=36,res=(900,600)),'lod':dict(pos=(48,34,10),at=(4,-7,1),lens=48,res=(1500,900)),'ziel':dict(pos=(-8.4,7,3.2),at=(-9.4,1.5,2.9),lens=60,res=(900,600)),'ende':dict(pos=(-35,8,3.2),at=(-41.5,0,2.1),lens=30,res=(1000,660))}
H=lambda x,o,s='':[(f'model.door_head{s}/N700S_Door_Head_LOD00',x,0,0),('model.leaf_head/N700S_Leaf_Head_LOD00',x-o,0,0),('model.leaf_head_r/N700S_Leaf_Head_LOD00',x+o,0,0),('model.room_head/N700S_Room_Head_LOD00',x,0,0)]
M=lambda t,x,o=0.,s='',r=0:[(f'model.door_{t.lower()}{s}/N700S_Door_{t}_LOD00',x,0,r),(f'model.leaf_{t.lower()}/N700S_Leaf_{t}_LOD00',x+o,0,r),(f'model.room_{t.lower()}/N700S_Room_{t}_LOD00',x,0,r)]
for v in sys.argv[3:]:
    s={'nah':'_h','tuer':'','hin':'_k'}.get(v,''); cars=H(0,.84,s)+M('Standard',-25,.84,s)
    if v=='zug': cars=H(0,0)+M('Standard',-25)
    if v=='ende': cars=M('Standard',-25,.7)+M('Tail',-50,.7,'_k',180)
    if v=='lod': cars=[(f'model.head/N700S_EndCar_Head_LOD0{k}',0,-6*k,0) for k in range(5)]+[(f'model.standard/N700S_MidCar_Standard_LOD0{k}',-25,-6*k,0) for k in range(5)]
    a=dict(root=PKG+'/SimObjects/Misc/N700S_Zug_A',tex=DIR+'/tex',cars=cars,views=[dict(V[v],out=f'{O}/{v}.jpg')],spp=8,sun=(42,0,115),cull='cull' in v,night=v=='nacht',emit=5 if v=='nacht' else 1.2 if v=='nah' else 0)
    r=subprocess.run([sys.executable,DIR+'/render_pk.py',json.dumps(a)],capture_output=True,text=True); print(v,r.stderr[-600:])
