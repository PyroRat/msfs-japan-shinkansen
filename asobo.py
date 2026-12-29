"""Writes glTF files in the optimised layout that the MSFS 2024 package builder produces (checked against a built package)."""
import json,os,numpy as np
VT=np.dtype([('p','<f4',3),('t','i1',4),('n','i1',4),('u','<f2',2),('u2','<f2',2),('c','<u2',4)])
def tangents(p,n,uv,i):
    a,b,c=i.T; e1,e2=p[b]-p[a],p[c]-p[a]; d1,d2=uv[b]-uv[a],uv[c]-uv[a]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; ok=abs(r)>1e-12; r=np.where(ok,1/np.where(ok,r,1),0)[:,None]
    T=(e1*d2[:,1:]-e2*d1[:,1:])*r; Bt=(e2*d1[:,:1]-e1*d2[:,:1])*r; t=np.zeros_like(p); b_=np.zeros_like(p)
    for k in(a,b,c): np.add.at(t,k,T); np.add.at(b_,k,Bt)
    t-=n*(t*n).sum(1,keepdims=True); l=np.linalg.norm(t,axis=1,keepdims=True); alt=np.cross(n,[0,1,0]); alt=np.where(np.linalg.norm(alt,axis=1,keepdims=True)>.1,alt,[1,0,0]); t=np.where(l>1e-9,t/np.maximum(l,1e-12),alt/np.linalg.norm(alt,axis=1,keepdims=True))
    return t,np.where((np.cross(n,t)*b_).sum(1)>0,1,-1)
def body(night,far=False):
    m=dict(name='N700S_Body'+('_Far' if far else ''),emissiveTexture=dict(index=2),emissiveFactor=[night]*3,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)),extensions=dict(ASOBO_material_day_night_switch={}))
    if not far: m['normalTexture']=dict(index=3)
    return m
def plain(name,col,rough,night): return dict(name=name,emissiveFactor=list(map(float,night)),pbrMetallicRoughness=dict(baseColorFactor=[*map(float,col),1.0],metallicFactor=0.0,roughnessFactor=rough),extensions=dict(ASOBO_material_day_night_switch={}))
def light(name,pos,to,col,intensity,cone,flare=False,only=False):
    """street light, burns at night only; shines along its local +Z. pos and to in glTF axes (x left, y up, z forward)"""
    d=np.array(to,float); d/=np.linalg.norm(d); z=np.array([0,0,1.]); w=1+z@d; q=np.array([1.,0,0,0]) if w<1e-6 else np.r_[np.cross(z,d),w]; q/=np.linalg.norm(q)
    return dict(name=name,translation=[float(x) for x in pos],rotation=[float(x) for x in q],extensions=dict(ASOBO_street_light=dict(color=col,cone_angle=cone,day_night_cycle=True,flare_enabled=flare,flare_only=only,flash_duration=0,flash_frequency=0,flash_phase=0,has_symmetry=False,intensity=intensity,random_phase=False,rotation_phase=0,rotation_speed=0),ASOBO_unique_id=dict(id=name)))
def add_lights(g,L):
    if not L: return
    k=len(g['nodes']); root=g['scenes'][0]['nodes'][0]; g['nodes']+=L; g['nodes'][root].setdefault('children',[]); g['nodes'][root]['children']+=list(range(k,k+len(L)))
    if 'ASOBO_street_light' not in g['extensionsUsed']: g['extensionsUsed'].insert(0,'ASOBO_street_light')
TEX=['ALBD','COMP','EMIS','NORM']
def write(path,name,prims,lights=()):
    """prims: [(mesh,material)], mesh = p,n,uv,i with x forward, y left, z up; clockwise triangles as in built files"""
    V=[];I=[]
    for (p,n,uv,i),_ in prims:
        P=p[:,[1,2,0]]; N=n[:,[1,2,0]]; N=N/np.linalg.norm(N,axis=1,keepdims=True); fl=(np.cross(P[i[:,1]]-P[i[:,0]],P[i[:,2]]-P[i[:,0]])*N[i[:,0]]).sum(1)>0; i=np.where(fl[:,None],i[:,[0,2,1]],i)
        t,w=tangents(P,N,uv,i); v=np.zeros(len(P),VT); v['p']=P; v['n'][:,:3]=np.round(N*127); v['n'][:,3]=127; v['t'][:,:3]=np.round(t*127); v['t'][:,3]=w*127; v['u']=uv; v['u2']=uv; v['c']=15360; V.append(v); I.append(i.reshape(-1).astype('<u2'))   # use ONE part per file: with several parts the simulator mixed up their vertices
        assert len(v)<65536
    vb=b''.join(v.tobytes() for v in V); ib=b''.join(i.tobytes() for i in I); ib+=b'\0'*(-len(ib)%4); open(path+'.bin','wb').write(vb+ib)
    acc=[];pr=[];vo=io=0
    for k,(v,i) in enumerate(zip(V,I)):
        b=len(acc); acc+=[dict(bufferView=0,byteOffset=vo,componentType=5126,count=len(v),min=v['p'].min(0).tolist(),max=v['p'].max(0).tolist(),type='VEC3')]+[dict(bufferView=0,byteOffset=vo+o,componentType=c,count=len(v),type=ty) for o,c,ty in((12,5120,'VEC4'),(16,5120,'VEC4'),(20,5122,'VEC2'),(24,5122,'VEC2'),(28,5123,'VEC4'))]+[dict(bufferView=1,byteOffset=io,componentType=5123,count=len(i),type='SCALAR')]
        pr.append(dict(attributes=dict(COLOR_0=b+5,NORMAL=b+2,POSITION=b,TANGENT=b+1,TEXCOORD_0=b+3,TEXCOORD_1=b+4),indices=b+6,material=k,mode=4,extras=dict(ASOBO_primitive=dict(PrimitiveCount=len(i)//3,VertexCount=len(v),VertexType='VTX',VertexVersion=2)))); vo+=v.nbytes; io+=i.nbytes
    P=np.vstack([v['p'] for v in V]); mats=[m for _,m in prims]; tex=any('baseColorTexture' in m['pbrMetallicRoughness'] for m in mats); base=name.rsplit('_LOD',1)[0]
    g=dict(accessors=acc,asset=dict(generator='N700S procedural builder',version='2.0',extensions=dict(ASOBO_asset_optimized=dict(BoundingBoxMax=P.max(0).tolist(),BoundingBoxMin=P.min(0).tolist(),MajorVersion=4,MinorVersion=8,UseCheckerboardMaterialForMissingTextures=True,UseOnlyFilenameForImageURI=True),ASOBO_normal_map_convention=dict(tangent_space_convention='DirectX'))),
      bufferViews=[dict(buffer=0,byteLength=len(vb),byteStride=36,target=34962,name='BufferViewVertexND'),dict(buffer=0,byteLength=len(ib),byteOffset=len(vb),target=34963,name='BufferViewIndexU16')],
      materials=mats,meshes=[dict(primitives=pr,name=name)],nodes=[dict(extensions=dict(ASOBO_unique_id=dict(id=base)),name=base,children=[1]),dict(mesh=0,extensions=dict(ASOBO_unique_id=dict(id='Body')),name='Body')],scene=0,scenes=[dict(nodes=[0])],
      extensionsUsed=['ASOBO_normal_map_convention','ASOBO_material_day_night_switch','ASOBO_unique_id']+(['MSFT_texture_dds'] if tex else [])+['ASOBO_asset_optimized'],buffers=[dict(byteLength=len(vb)+len(ib),uri=name+'.bin')])
    if tex: g['extensionsRequired']=['MSFT_texture_dds']; g['textures']=[dict(extensions=dict(MSFT_texture_dds=dict(source=k))) for k in range(4)]; g['images']=[dict(uri=f'N700S_{t}.PNG.KTX2',extras='ASOBO_image_converted_meta') for t in TEX]
    add_lights(g,list(lights)); json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
