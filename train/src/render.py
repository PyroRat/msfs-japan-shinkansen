import bpy,sys,math,os,json
from mathutils import Vector
A=json.loads(sys.argv[1]); R=A['root']; T=A['tex']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('m'); mat.use_nodes=True; nt=mat.node_tree; N=nt.nodes; b=N['Principled BSDF']; b.inputs['Coat Weight'].default_value=.0
def img(f,cs):
    n=N.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f'{T}/{f}'); n.image.colorspace_settings.name=cs; return n
l=nt.links.new; al=img('N700S_ALBD.png','sRGB'); l(al.outputs[0],b.inputs['Base Color'])
co=img('N700S_COMP.png','Non-Color'); sp=N.new('ShaderNodeSeparateColor'); l(co.outputs[0],sp.inputs[0]); l(sp.outputs[1],b.inputs['Roughness']); l(sp.outputs[2],b.inputs['Metallic'])
ao=N.new('ShaderNodeMix'); ao.data_type='RGBA'; ao.blend_type='MULTIPLY'; ao.inputs[0].default_value=.8
no=img('N700S_NORM.png','Non-Color'); s2=N.new('ShaderNodeSeparateColor'); l(no.outputs[0],s2.inputs[0]); iv=N.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; l(s2.outputs[1],iv.inputs[1])
cm=N.new('ShaderNodeCombineColor'); l(s2.outputs[0],cm.inputs[0]); l(iv.outputs[0],cm.inputs[1]); l(s2.outputs[2],cm.inputs[2]); nm=N.new('ShaderNodeNormalMap'); l(cm.outputs[0],nm.inputs['Color']); l(nm.outputs[0],b.inputs['Normal'])
em=img('N700S_EMIS.png','sRGB'); l(em.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=A.get('emit',0)
if A.get('clay'):
    for k in('Base Color','Roughness','Metallic','Normal'): [nt.links.remove(x) for x in list(b.inputs[k].links)]
    b.inputs['Base Color'].default_value=(.55,.55,.57,1); b.inputs['Roughness'].default_value=.35
gl=bpy.data.materials.new('glass'); gl.use_nodes=True; gb=gl.node_tree.nodes['Principled BSDF']
gb.inputs['Base Color'].default_value=(.93,.96,1,1); gb.inputs['Roughness'].default_value=.02; gb.inputs['Transmission Weight'].default_value=1; gb.inputs['IOR'].default_value=1.2
if A.get('clay'): gb.inputs['Base Color'].default_value=(.4,.6,1,1); gb.inputs['Transmission Weight'].default_value=.6
for kind,lod,x,y,rot in A['cars']:
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{R}/{kind}_LOD{lod:02d}.gltf')
    for o in set(bpy.data.objects)-before:
        if o.type=='MESH':
            for sl in o.material_slots: sl.material=gl if sl.material and sl.material.name.startswith('N700S_LampGlass') else mat
        if o.parent is None: o.rotation_mode='XYZ'; o.rotation_euler=(0,0,math.radians(90+rot)); o.location=(x,y,0)
def add(name,col,rough,verts,faces):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); o=bpy.data.objects.new(name,me); me.materials.append(m); sc.collection.objects.link(o)
def slab(n,c,r,x0,x1,y0,y1,z): add(n,c,r,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)])
slab('g',(.16,.17,.13),1,-900,900,-900,900,-.62); slab('bed',(.33,.32,.31),.95,-500,120,-2.6,2.6,-.35)
for q in(-.76,.76):
    slab('r',(.35,.32,.3),.35,-500,120,q-.035,q+.035,0); add('rs',(.12,.08,.06),.8,[(-500,q-.035,-.35),(120,q-.035,-.35),(120,q-.035,0),(-500,q-.035,0)],[(0,1,2,3)]); add('rs',(.12,.08,.06),.8,[(-500,q+.035,-.35),(120,q+.035,-.35),(120,q+.035,0),(-500,q+.035,0)],[(0,1,2,3)])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; wn=w.node_tree.nodes; wl=w.node_tree.links.new; bg=wn['Background']
night=A.get('night')
if night: bg.inputs[0].default_value=(.012,.018,.04,1); bg.inputs[1].default_value=1
else:   # simple sky: bright horizon, blue zenith, dark below
    tc=wn.new('ShaderNodeTexCoord'); se=wn.new('ShaderNodeSeparateXYZ'); wl(tc.outputs['Generated'],se.inputs[0])
    cr=wn.new('ShaderNodeValToRGB'); wl(se.outputs[2],cr.inputs[0]); e=cr.color_ramp.elements
    e[0].position=.0; e[0].color=(.20,.20,.19,1); e[1].position=1; e[1].color=(.16,.36,.80,1)
    for pos,col in((.47,(.30,.30,.28,1)),(.505,(.80,.87,.97,1)),(.62,(.42,.62,.93,1))): k=e.new(pos); k.color=col
    mp=wn.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; mp.inputs[2].default_value=1; wl(se.outputs[2],mp.inputs[0]); wl(mp.outputs[0],cr.inputs[0])
    wl(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=A.get('sky',1.0)
su=bpy.data.lights.new('s','SUN'); su.energy=.05 if night else A.get('sunE',3.4); su.angle=.03; so=bpy.data.objects.new('s',su); so.rotation_euler=[math.radians(q) for q in A.get('sun',(48,8,25))]; sc.collection.objects.link(so)
cd=bpy.data.cameras.new('c'); co_=bpy.data.objects.new('c',cd); sc.collection.objects.link(co_); sc.camera=co_
sc.render.engine='CYCLES'; sc.cycles.samples=A.get('spp',24); sc.cycles.use_denoising=True; sc.cycles.max_bounces=6; sc.cycles.transmission_bounces=8; sc.cycles.transparent_max_bounces=8
sc.view_settings.view_transform='AgX' if not A.get('std') else 'Standard'
try: sc.view_settings.look=A.get('look','AgX - Medium High Contrast')
except Exception: pass
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=92
for v in A['views']:
    sc.render.use_border=False; sc.render.use_crop_to_border=False; cd.clip_end=3000; cd.sensor_fit='AUTO'
    if 'cam' in v:      # camera recovered from a photograph: position, axes, focal length in pixels, crop in pixels
        k=v['cam']; from mathutils import Matrix
        r,u,f=k['r'],k['u'],k['f']; co_.rotation_euler=(0,0,0)
        co_.matrix_world=Matrix(((r[0],u[0],-f[0],k['pos'][0]),(r[1],u[1],-f[1],k['pos'][1]),(r[2],u[2],-f[2],k['pos'][2]),(0,0,0,1)))
        cd.type='PERSP'; cd.sensor_fit='HORIZONTAL'; cd.sensor_width=36; cd.lens=k['F']*36/k['W']; s_=v.get('scale',1)
        sc.render.resolution_x,sc.render.resolution_y=int(k['W']*s_),int(k['H']*s_); x0,y0,x1,y1=v['crop']
        sc.render.use_border=True; sc.render.use_crop_to_border=True
        sc.render.border_min_x=x0/k['W']; sc.render.border_max_x=x1/k['W']; sc.render.border_min_y=1-y1/k['H']; sc.render.border_max_y=1-y0/k['H']
    else:
        co_.location=v['pos']; co_.rotation_euler=(Vector(v['at'])-Vector(v['pos'])).to_track_quat('-Z','Y').to_euler()
        if 'ortho' in v: cd.type='ORTHO'; cd.ortho_scale=v['ortho']
        else: cd.type='PERSP'; cd.lens=v.get('lens',40)
        sc.render.resolution_x,sc.render.resolution_y=v.get('res',(1280,640))
    sc.render.filepath=v['out']; bpy.ops.render.render(write_still=True)
