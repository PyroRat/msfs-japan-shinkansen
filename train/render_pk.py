import bpy,sys,math,os,json
from mathutils import Vector
A=json.loads(sys.argv[1]); R=A['root']; T=A['tex']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('m'); mat.use_nodes=True; nt=mat.node_tree; N=nt.nodes; b=N['Principled BSDF']; b.inputs['Coat Weight'].default_value=.0
def img(f,cs):
    n=N.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f'{T}/{f}'); n.image.colorspace_settings.name=cs; return n
l=nt.links.new; al=img('N700S_ALBD.png','sRGB'); l(al.outputs[0],b.inputs['Base Color'])
co=img('N700S_COMP.png','Non-Color'); sp=N.new('ShaderNodeSeparateColor'); l(co.outputs[0],sp.inputs[0]); l(sp.outputs[1],b.inputs['Roughness']); l(sp.outputs[2],b.inputs['Metallic'])
no=img('N700S_NORM.png','Non-Color'); s2=N.new('ShaderNodeSeparateColor'); l(no.outputs[0],s2.inputs[0]); iv=N.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; l(s2.outputs[1],iv.inputs[1])
cm=N.new('ShaderNodeCombineColor'); l(s2.outputs[0],cm.inputs[0]); l(iv.outputs[0],cm.inputs[1]); l(s2.outputs[2],cm.inputs[2]); nm=N.new('ShaderNodeNormalMap'); l(cm.outputs[0],nm.inputs['Color']); l(nm.outputs[0],b.inputs['Normal'])
em=img('N700S_EMIS.png','sRGB'); l(em.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=A.get('emit',0)
if A.get('clay'):
    for k in('Base Color','Roughness','Metallic','Normal'): [nt.links.remove(x) for x in list(b.inputs[k].links)]
    b.inputs['Base Color'].default_value=(.55,.55,.57,1); b.inputs['Roughness'].default_value=.35
if A.get('cull'):
    ge=N.new('ShaderNodeNewGeometry'); mx=N.new('ShaderNodeMixShader'); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,0,1,1); e.inputs[1].default_value=3
    l(ge.outputs['Backfacing'],mx.inputs[0]); l(b.outputs[0],mx.inputs[1]); l(e.outputs[0],mx.inputs[2]); l(mx.outputs[0],N['Material Output'].inputs[0])
import numpy as np
VT=np.dtype([('p','<f4',3),('t','i1',4),('n','i1',4),('u','<f2',2),('u2','<f2',2),('c','<u2',4)])
ROOM=bpy.data.materials.new('room'); ROOM.use_nodes=True; ROOM.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.79,.76,1)
if A.get('cull'): ROOM=mat
for f,x,y,rot in A['cars']:
    g=json.load(open(f'{R}/{f}.gltf')); d=open(f'{R}/{f}.bin','rb').read(); a=g['accessors']; k=[q['count'] for q in a]; v=np.frombuffer(d,VT,k[0]); ix=np.frombuffer(d,'<u2',k[6],g['bufferViews'][1]['byteOffset']).reshape(-1,3)[:,::-1]
    P=v['p'][:,[2,0,1]].astype(float); n=v['n'][:,[2,0,1]]/127.; me=bpy.data.meshes.new(f); me.from_pydata(P.tolist(),[],ix.tolist()); u=me.uv_layers.new(); w=v['u'][ix.reshape(-1)].astype(np.float32); w[:,1]=1-w[:,1]; u.data.foreach_set('uv',w.reshape(-1))
    me.normals_split_custom_set_from_vertices((n/np.linalg.norm(n,axis=1,keepdims=True)).tolist()); o=bpy.data.objects.new(f,me); sc.collection.objects.link(o); me.materials.append(ROOM if 'Room' in f else mat); o.rotation_euler=(0,0,math.radians(rot)); o.location=(x,y,0)
def add(name,col,rough,verts,faces):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); o=bpy.data.objects.new(name,me); me.materials.append(m); sc.collection.objects.link(o)
def slab(n,c,r,x0,x1,y0,y1,z): add(n,c,r,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)])
slab('g',(.16,.17,.13),1,-900,900,-900,900,-.62); slab('bed',(.33,.32,.31),.95,-500,120,-2.6,2.6,-.35)
for q in(-.76,.76): 
    slab('r',(.35,.32,.3),.35,-500,120,q-.035,q+.035,0); add('rs',(.12,.08,.06),.8,[(-500,q-.035,-.35),(120,q-.035,-.35),(120,q-.035,0),(-500,q-.035,0)],[(0,1,2,3)]); add('rs',(.12,.08,.06),.8,[(-500,q+.035,-.35),(120,q+.035,-.35),(120,q+.035,0),(-500,q+.035,0)],[(0,1,2,3)])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']
night=A.get('night'); bg.inputs[0].default_value=(.012,.018,.04,1) if night else (.50,.66,.92,1); bg.inputs[1].default_value=1 if night else .9
su=bpy.data.lights.new('s','SUN'); su.energy=.05 if night else 3.6; su.angle=.02; so=bpy.data.objects.new('s',su); so.rotation_euler=[math.radians(q) for q in A.get('sun',(48,8,25))]; sc.collection.objects.link(so)
cd=bpy.data.cameras.new('c'); co_=bpy.data.objects.new('c',cd); sc.collection.objects.link(co_); sc.camera=co_
sc.render.engine='CYCLES'; sc.cycles.samples=A.get('spp',24); sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.view_settings.view_transform='AgX' if not A.get('std') else 'Standard'
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=92
for v in A['views']:
    co_.location=v['pos']; co_.rotation_euler=(Vector(v['at'])-Vector(v['pos'])).to_track_quat('-Z','Y').to_euler(); 
    if 'ortho' in v: cd.type='ORTHO'; cd.ortho_scale=v['ortho']
    else: cd.type='PERSP'; cd.lens=v.get('lens',40)
    cd.clip_end=3000; sc.render.resolution_x,sc.render.resolution_y=v.get('res',(1280,640)); sc.render.filepath=v['out']; bpy.ops.render.render(write_still=True)
