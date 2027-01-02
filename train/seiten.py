"""Gives the trains real doors on the right: python train/seiten.py TRAIN_PACKAGES_IN OUT   (folder with SimObjects/Misc/N700S_Zug_A, E5_Shinkansen, H5_Shinkansen; the trains themselves are not part of this repository)
The platform gates fit the doors on the left of a train. At a platform on the right the module shows the cars with open doors of the train that stands there the other way round. So that nobody sees this, the right wall of every car
is the left wall of the car that would then stand in its place: N700S car c has the one of car 17-c, a middle car of E5 and H5 its own. Roof and underside of N700S car 17-c are those of car c, only the two end cars keep their own.
E5 and H5 get cars Door_Carnn_R for the right, because their roofs have a front and a back. Run it once on trains without these walls; it refuses a second run."""
import sys,os,json,shutil,struct,glob,numpy as np
VT=np.dtype([('p','<f4',3),('t','i1',4),('n','i1',4),('u','<f2',2),('u2','<f2',2),('c','<u2',4)]); F=('p','t','n','u','u2','c'); W=[3,4,4,2,2,4]; E=np.cumsum([0]+W)
def load(f):
    g=json.load(open(f,encoding='utf-8')); b=open(f[:-4]+'bin','rb').read(); q=g['meshes'][0]['primitives'][0]; A=g['accessors']; n=A[q['attributes']['POSITION']]['count']; ia=A[q['indices']]; assert ia['componentType']==5123
    v=np.frombuffer(b,VT,n); i=np.frombuffer(b,'<u2',ia['count'],g['bufferViews'][ia['bufferView']]['byteOffset']+ia.get('byteOffset',0)).reshape(-1,3); return g,np.hstack([v[k].astype(float) for k in F])[i]      # triangles x corners x values
def save(g,T,f,name,node=None):
    V,ix=np.unique(T.reshape(-1,E[-1]).round(7),axis=0,return_inverse=True); ix=ix.reshape(-1,3); ix=ix[(ix[:,0]!=ix[:,1])&(ix[:,1]!=ix[:,2])&(ix[:,0]!=ix[:,2])]; u,first=np.unique(ix.reshape(-1),return_index=True); order=u[np.argsort(first)]; no=np.zeros(len(V),int); no[order]=range(len(order)); V=V[order]; ix=no[ix]; assert len(V)<65536,(f,len(V))
    v=np.zeros(len(V),VT)
    for k,a,b in zip(F,E,E[1:]):
        x=V[:,a:b].copy()
        if k in'tn': x[:,:3]*=127/np.maximum(np.linalg.norm(x[:,:3],axis=1,keepdims=True),1e-9); x[:,3]=np.where(x[:,3]<0,-127,127); x=np.round(x)
        elif k=='c': x=np.round(x)
        v[k]=x
    vb=v.tobytes(); ib=ix.astype('<u2').tobytes(); ib+=b'\0'*(-len(ib)%4); g=json.loads(json.dumps(g)); q=g['meshes'][0]['primitives'][0]
    for a in q['attributes'].values(): g['accessors'][a]['count']=len(v)
    a=g['accessors'][q['attributes']['POSITION']]; a['min'],a['max']=v['p'].min(0).tolist(),v['p'].max(0).tolist(); g['accessors'][q['indices']]['count']=ix.size; B=g['bufferViews']; B[0]['byteLength']=B[1]['byteOffset']=len(vb); B[1]['byteLength']=len(ib)
    q['extras']['ASOBO_primitive'].update(PrimitiveCount=len(ix),VertexCount=len(v)); g['buffers'][0].update(byteLength=len(vb)+len(ib),uri=name+'.bin'); g['meshes'][0]['name']=name
    if node: g['nodes'][0]['name']=node; g['nodes'][0]['extensions']['ASOBO_unique_id']['id']=node
    open(f+'.bin','wb').write(vb+ib); json.dump(g,open(f+'.gltf','w',encoding='utf-8'),separators=(',',':'))
def turn(T): T=T.copy(); T[...,[0,2,3,5,7,9]]*=-1; return T                                    # half a turn about the vertical axis: place, tangent, normal
def cut(T,ax,lim):
    """triangles above and below the plane; new corners are interpolated"""
    d=T[...,ax]-lim; d[abs(d)<1e-5]=0; up=(d>=0).all(1); dn=(d<=0).all(1)&~up; A,B=[T[up]],[T[dn]]
    for t,e in zip(T[~up&~dn],d[~up&~dn]):
        P,Q=[],[]
        for a in range(3):
            b=(a+1)%3
            if e[a]>=0: P.append(t[a])
            if e[a]<=0: Q.append(t[a])
            if e[a]*e[b]<0: m=t[a]+(t[b]-t[a])*e[a]/(e[a]-e[b]); m[6]=t[a][6]; P.append(m); Q.append(m)
        for L,S in((P,A),(Q,B)): S+=[np.array([[L[0],L[j],L[j+1]]]) for j in range(1,len(L)-1)]
    return np.concatenate(A),np.concatenate(B)
OUTER,LOW,HIGH=1.3,1.2,3.3
def pieces(T):
    """number of the connected piece of every triangle, and the box around each"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _,ix=np.unique(T[...,:3].reshape(-1,3).round(4),axis=0,return_inverse=True); ix=ix.reshape(-1,3); n=ix.max()+1; r=np.r_[ix[:,0],ix[:,1]]; c=np.r_[ix[:,1],ix[:,2]]; m,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),(n,n)),False); lab=lab[ix[:,0]]
    lo,hi=np.full((m,3),1e9),np.full((m,3),-1e9); np.minimum.at(lo,lab,T[...,:3].min(1)); np.maximum.at(hi,lab,T[...,:3].max(1)); return lab,lo,hi
def parts(T):
    """left wall with everything behind it, core (roof and underside), right wall. Small pieces stay whole, only the large ones are cut"""
    lab,lo,hi=pieces(T); c=(lo+hi)/2; whole=((hi-lo).max(1)<2)&((hi-lo)[:,0]<1.2); k=whole[lab]; wall=(abs(c[:,0])>OUTER)|((c[:,1]>LOW)&(c[:,1]<HIGH)); side=np.where(wall,np.where(c[:,0]>=0,0,2),1)[lab]
    return [np.concatenate([q,T[k&(side==j)]]) for j,q in enumerate(sliced(T[~k]))]
def inside(T):
    """triangles of small pieces that do not belong to the visible wall: below the floor or away from it"""
    lab,lo,hi=pieces(T); return (((hi-lo).max(1)<2)&((hi[:,1]<LOW)|(np.maximum(abs(lo),abs(hi))[:,0]<OUTER)))[lab]
def below(T,top=3.05):
    """parts() for E5 and H5: everything above the doors stays, also the covers beside the pantograph"""
    lab,lo,hi=pieces(T); k=((lo[:,1]>top-.3)&(hi[:,1]>top))[lab]; up,dn=cut(T[~k],1,top); L,c,R=parts(dn); return L,np.concatenate([c,up,T[k]]),R
def sliced(T):
    L,r=cut(T,0,OUTER); m,R=cut(r,0,-OUTER); top,m=cut(m,1,HIGH); m,low=cut(m,1,LOW); l,r=cut(m,0,0.); return np.concatenate([L,l]),np.concatenate([top,low]),np.concatenate([R,r])
def one(d,lod): f=[x for x in glob.glob(f'{d}/*_LOD0{lod}.gltf')]; assert len(f)==1,(d,lod,f); return f[0]
def hollow(T,doors):
    """a closed wall without the rooms behind its doors, nobody can see them"""
    lo,hi=T[...,:3].min(1),T[...,:3].max(1); k=np.zeros(len(T),bool)
    for z in doors: k|=(hi[:,0]<1.46)&(lo[:,1]>LOW-.01)&(hi[:,1]<HIGH+.01)&(lo[:,2]>max(z-.95,-12.2))&(hi[:,2]<min(z+.95,12.2))
    return T[~k]
# the two end cars of the N700S have a texture each. Rows 0 to .43 are the left side, .43 to .86 the right one, the small tiles lie at u>.807 v .19 to .335
TILE=(.807,.19,.335)
def tiles(T): T=T.copy(); m=T[...,E[3]:E[4]].mean(1); k=(m[:,0]>TILE[0])&(m[:,1]>TILE[1])&(m[:,1]<TILE[2]); T[k,:,E[3]+1]+=.25; T[k,:,E[4]+1]+=.25; return T      # those of the other car stand a quarter further down
def levels(b): return [struct.unpack('<2Q',b[80+24*i:96+24*i]) for i in range(struct.unpack('<I',b[40:44])[0])]
def atlas(a,b,rows,f):
    """texture a with the given rows (v0, v1) and the tiles of texture b, whole blocks are copied"""
    A,B=bytearray(a),b; LA,LB=levels(a),levels(b); size=struct.unpack('<2I',a[20:28]); assert LA==LB and size[0]==size[1] and struct.unpack('<I',a[44:48])[0]==0
    for k,(o,n) in enumerate(LA):
        w=max(1,size[0]>>k); h=(w+3)//4; assert n==h*h*16,(f,k,n,h)
        if h<32: continue                                  # 64 pixels and less: both look the same
        q=lambda v:round(v*h); X=np.frombuffer(A,np.uint8,n,o).reshape(h,h,16); Y=np.frombuffer(B,np.uint8,n,o).reshape(h,h,16); e=q(TILE[0]-.002)
        X[q(rows[0]):q(rows[1]),:e]=Y[q(rows[0]):q(rows[1]),:e]; s=h//4; X[q(TILE[1]-.004)+s:q(TILE[2]+.004)+s,e:]=Y[q(TILE[1]-.004):q(TILE[2]+.004),e:]
    open(f,'wb').write(A)
def n700s(S,D):
    M='N700S_Zug_A'; sz={}
    for x in('ALBD','COMP','EMIS','NORM'):
        a,b=[open(f'{S}/{M}/texture/N7{c}_{x}.PNG.KTX2','rb').read() for c in('C1','CG')]; atlas(a,b,(.43,.86),f'{D}/{M}/texture/N7C1_{x}.PNG.KTX2'); atlas(b,a,(0,.43),f'{D}/{M}/texture/N7CG_{x}.PNG.KTX2')
    door={}
    for f in glob.glob(f'{S}/{M}/model.leaf_c*/*_LOD00.gltf'): c=int(os.path.basename(f).split('_C')[1][:2]); z=load(f)[1][...,2]; door.setdefault(c,[]).append((-1 if c==16 else 1)*float(z.min()+z.max())/2)
    for s in('','_h','_k'):
        for k in range(5):
            P={}; place=lambda c,T:turn(T) if c==16 else T; G={}                         # as the cars stand in the train, the left wall at the platform
            for c in range(1,17):
                for d in('','door_'): f=one(f'{S}/{M}/model.{d}c{c:02d}{s}',k); G[c,d]=(f,*load(f)); P[c,d]=parts(place(c,G[c,d][2]))
            for c in range(1,17):
                o=17-c; end=c in(1,16); right=turn(hollow(P[o,''][0],door[o])); right=np.concatenate([tiles(right[~inside(right)]),P[c,''][2][inside(P[c,''][2])]]) if end else right; core=P[c,''][1] if end or c<9 else turn(P[o,''][1])
                for d in('','door_'): f,g,_=G[c,d]; T=place(c,np.concatenate([P[c,d][0],core,right])); n=os.path.basename(f)[:-5]; save(g,T,f'{D}/{M}/model.{d}c{c:02d}{s}/{n}',n); sz[c,d,k]=len(T)
    return sz
def e5(S,D,X):
    M=X+'_Shinkansen'; cfg=open(f'{D}/{M}/sim.cfg',encoding='utf-8',newline='').read(); nl='\r\n' if '\r\n' in cfg else '\n'; n=cfg.lower().count('[fltsim.'); assert '_R'+nl not in cfg,'has the right doors already'
    for c in range(2,10):
        a=f'model.door_car{c:02d}'; r=a+'_r'; shutil.copytree(f'{D}/{M}/{a}',f'{D}/{M}/{r}')
        for k in range(5):
            f=one(f'{S}/{M}/model.car{c:02d}',k); g,T=load(f); L,core,_=below(T); nm=os.path.basename(f)[:-5]; save(g,np.concatenate([L,core,turn(L)]),f'{D}/{M}/model.car{c:02d}/{nm}',nm)
            f=one(f'{S}/{M}/{a}',k); g,T=load(f); O,cd,_=below(T); nm=os.path.basename(f)[:-5]; save(g,np.concatenate([O,cd,turn(L)]),f'{D}/{M}/{a}/{nm}',nm); save(g,np.concatenate([O,turn(cd),turn(L)]),f'{D}/{M}/{r}/{nm}',nm)
        cfg=cfg.rstrip()+f'{nl}{nl}[fltsim.{n}]{nl}title={X}_Door_Car{c:02d}_R{nl}model={r[6:]}{nl}texture={nl}'; n+=1
    open(f'{D}/{M}/sim.cfg','w',encoding='utf-8',newline='').write(cfg)
def job(a): return n700s(*a[1:]) if a[0]=='N' else e5(*a[1:])
if __name__=='__main__':
    from multiprocessing import Pool
    S,D=sys.argv[1:3]; assert os.path.abspath(S)!=os.path.abspath(D); shutil.rmtree(D,ignore_errors=True); shutil.copytree(S,D); s,d=S+'/SimObjects/Misc',D+'/SimObjects/Misc'
    with Pool(3) as p: R=p.map(job,[('N',s,d),('E',s,d,'E5'),('E',s,d,'H5')],1)
    print('N700S triangles with open doors, nearest model:',{c:R[0][c,'door_',0] for c in range(1,17)})
