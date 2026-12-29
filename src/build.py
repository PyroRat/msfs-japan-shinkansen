import numpy as np, json, os, sys, uuid
import shape as sh, atlas as at
OUT=sys.argv[1]
class M:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.i=[];s.c=0
    def add(s,p,n,uv,i):
        p,n,uv,i=[np.asarray(a,float) for a in(p,n,uv)]+[np.asarray(i,int).reshape(-1,3)]
        fn=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]); ok=np.linalg.norm(fn,axis=1)>1e-9; i,fn=i[ok],fn[ok]
        fl=(fn*n[i].sum(1)).sum(1)<0; i[fl]=i[fl][:,[0,2,1]]
        s.p.append(p);s.n.append(n);s.uv.append(uv);s.i.append(i+s.c);s.c+=len(p)
    def grid(s,p,n,uv,mask=None):
        a,b=p.shape[:2]; ix=np.arange(a*b).reshape(a,b)
        q=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1)
        q=q[mask] if mask is not None else q.reshape(-1,4)
        s.add(p.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]))
    def quad(s,p,tile,n=None):
        p=np.asarray(p,float); nn=np.cross(p[1]-p[0],p[3]-p[0]); nn/=np.linalg.norm(nn)
        if n is not None and nn@np.asarray(n)<0: nn=-nn
        s.add(p,np.repeat(nn[None],4,0),[at.tile_uv(tile,*c) for c in((0,0),(1,0),(1,1),(0,1))],[[0,1,2],[0,2,3]])
    def box(s,lo,hi,tile,skip='',taper=0):
        x0,y0,z0=lo;x1,y1,z1=hi;t=taper
        v=lambda a,b,c:(( x1-t*c if a else x0+t*c),(y1 if b else y0),(z1 if c else z0))
        F={'+x':((1,0,0),(1,1,0),(1,1,1),(1,0,1)),'-x':((0,0,0),(0,1,0),(0,1,1),(0,0,1)),'+y':((0,1,0),(1,1,0),(1,1,1),(0,1,1)),
           '-y':((0,0,0),(1,0,0),(1,0,1),(0,0,1)),'+z':((0,0,1),(1,0,1),(1,1,1),(0,1,1)),'-z':((0,0,0),(1,0,0),(1,1,0),(0,1,0))}
        for k,f in F.items():
            if k in skip: continue
            d=np.zeros(3); d['xyz'.index(k[1])]=1 if k[0]=='+' else -1
            s.quad([v(*c) for c in f],tile,d)
    def tube(s,a,b,r,tile,seg=8,caps=False,r2=None,capt=None):
        a,b=np.asarray(a,float),np.asarray(b,float); w=(b-a)/np.linalg.norm(b-a); r2=r if r2 is None else r2
        u=np.cross(w,[0,0,1.] if abs(w[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); v=np.cross(w,u)
        th=np.linspace(0,2*np.pi,seg+1); d=np.cos(th)[:,None]*u+np.sin(th)[:,None]*v
        P=np.stack([a+d*r,b+d*r2],1); uv=np.array([[at.tile_uv(tile,k/seg,j) for j in(0,1)] for k in range(seg+1)])
        s.grid(P,np.repeat(d[:,None],2,1),uv)
        if caps:
            for c,sg,R in((a,-1,r),(b,1,r2)):
                p=np.vstack([c+d[:-1]*R]); uv=[at.tile_uv(capt or tile,.5+.48*np.cos(q),.5+.48*np.sin(q)) for q in th[:-1]]
                s.add(p,np.repeat((w*sg)[None],seg,0),uv,[[0,k,k+1] for k in range(1,seg-1)])
    def mirror_y(s,k0):
        """duplicate all chunks from k0 on, mirrored to the right side"""
        for j in range(k0,len(s.p)):
            p,n=s.p[j].copy(),s.n[j].copy(); p[:,1]*=-1;n[:,1]*=-1
            base=s.i[j].min() if len(s.i[j]) else 0
            off=sum(len(q) for q in s.p[:j]); s.p.append(p);s.n.append(n);s.uv.append(s.uv[j]);s.i.append(s.i[j][:,[0,2,1]]-off+s.c);s.c+=len(p)
    def done(s):
        p,n,uv,i=np.vstack(s.p),np.vstack(s.n),np.vstack(s.uv),np.vstack(s.i)
        used,inv=np.unique(i,return_inverse=True); p,n,uv,i=p[used],n[used],uv[used],inv.reshape(-1,3)
        key=np.round(np.hstack([p*1e4,n*1e3,uv*4e4])).astype(np.int64)
        _,f,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); i=inv.reshape(-1)[i]
        i=i[(i[:,0]!=i[:,1])&(i[:,1]!=i[:,2])&(i[:,0]!=i[:,2])]
        return p[f],n[f],uv[f],i

L=[ # nose stations, body stations, upper rows, lower rows, wheel segments, cut-outs, detail level
 dict(nose=60,body=12,up=30,lo=11,wh=32,cut=1,det=3),
 dict(nose=34,body=6,up=16,lo=6,wh=18,cut=1,det=2),
 dict(nose=20,body=3,up=11,lo=4,wh=10,cut=0,det=1),
 dict(nose=11,body=1,up=7,lo=2,wh=0,cut=0,det=0),
 dict(nose=6,body=1,up=4,lo=1,wh=0,cut=0,det=-1)]

def shell(m,kind,c):
    strip='lead' if kind in('lead','tail') else ('green' if kind=='green' else 'std'); sk='lead' if strip=='lead' else 'mid'
    if sk=='lead':
        k=np.linspace(0,1,c['nose']+1)
        dn=10.2*k**1.75 if c['det']>=1 else np.array([0,.05,.25,.8,1.8,3.2,4.3,5.0,5.8,6.8,8.4,10.2] if c['nose']==11 else [0,.12,.9,3.6,5.6,7.4,10.2])
        xs=np.concatenate([sh.TIP_X-dn,np.linspace(sh.TIP_X-10.2,-sh.END_X,c['body']+1)[1:]])
    else: xs=np.linspace(sh.END_X,-sh.END_X,c['body']+1)
    if c['cut']:
        cuts=[a+b*sh.CUT for a in(sh.BOGIE_X,-sh.BOGIE_X) for b in(1,-1)]
        xs=np.array([x for x in xs if min(abs(x-q) for q in cuts)>.09 or abs(x)==sh.END_X]+cuts)
    if c.get('dx'): e=np.array(c['dx']); xs=np.concatenate([[x for x in xs if min(abs(x-e))>.12 or abs(x)==sh.END_X or min(abs(abs(x-b)-sh.CUT) for b in(sh.BOGIE_X,-sh.BOGIE_X))<1e-6],e])   # door openings
    xs=np.unique(np.round(xs,5))[::-1]
    # upper rows are denser at the shoulder where the curvature is
    r=np.linspace(0,1,c['up']+1); r=r+.10*np.sin(2*np.pi*r)/(2*np.pi)*-1 if c['up']>4 else np.array([0,.36,.6,.8,1.])
    q=np.linspace(0,1,c['lo']+1)
    if c['cut']: q[np.argmin(abs(q-sh.QCUT))]=sh.QCUT
    t=np.concatenate([r*sh.TU,(sh.TU+(1-sh.TU)*q)[1:]]); t[0]=0
    if c.get('dt'): e=np.array(c['dt']); t=np.unique(np.concatenate([[a for a in t if min(abs(a-e))>.012 or a in(0,1) or abs(a-(sh.TU+(1-sh.TU)*sh.QCUT))<1e-6],e]))
    p=sh.surf(sk,xs,t); n=sh.normals(sk,xs,t); uu=sh.x_to_u(sk,xs)
    uv=np.array([[at.strip_uv(strip,a,b) for b in t] for a in uu])
    if sk=='lead': p[0]=[sh.TIP_X,0,1.15]; n[0]=[1,0,0]
    xm=(xs[:-1]+xs[1:])/2; tm=(t[:-1]+t[1:])/2; mask=np.ones((len(xm),len(tm)),bool)
    if c['cut']:
        for b in(sh.BOGIE_X,-sh.BOGIE_X): mask[np.ix_(abs(xm-b)<sh.CUT,tm>sh.TU+(1-sh.TU)*sh.QCUT-1e-6)]=False
    m.grid(p,n,uv,mask)
    e=p[:,-1]   # skirt edge
    # belly, not visible from the air: one flat strip, raised over the bogies
    if c['det']>=0:
        for i in range(len(xs)-1):
            if c['cut'] and min(abs(xm[i]-sh.BOGIE_X),abs(xm[i]+sh.BOGIE_X))<sh.CUT: continue
            a,b=e[i],e[i+1]; a0,b0=a*[1,0,1],b*[1,0,1]
            if np.linalg.norm(a-b)>1e-6 and not (np.allclose(a,a0)): m.quad([a,b,b0,a0],'black' if xm[i]<sh.TIP_X-3.3 or sk!='lead' else 'dark',(0,0,-1))
            elif np.allclose(a,a0): m.add([a,b,b0],[[0,0,-1]]*3,[at.tile_uv('black',.5,.5)]*3,[[0,1,2]])
    if c['cut']:
        tc=np.array([sh.TU+(1-sh.TU)*sh.QCUT])
        for b in(sh.BOGIE_X,-sh.BOGIE_X):
            f,g=sh.surf(sk,[b+sh.CUT],tc)[0,0],sh.surf(sk,[b-sh.CUT],tc)[0,0]
            m.quad([f,g,g*[1,0,1],f*[1,0,1]],'black',(0,0,-1))
            for x,top,sg in((b+sh.CUT,f,-1),(b-sh.CUT,g,1)):
                bo=sh.surf(sk,[x],np.array([1.]))[0,0]; m.quad([top,bo,bo*[1,0,1],top*[1,0,1]],'black',(sg,0,0))
            m.quad([(b+sh.CUT,.6,.28),(b-sh.CUT,.6,.28),(b-sh.CUT,.6,.86),(b+sh.CUT,.6,.86)],'black',(0,1,0))
    # outer gangway hood and end wall
    ends=[-1] if sk=='lead' else [1,-1]
    te=t if c['det']>=1 else t[[0,len(t)//2,-1]] if c['det']<0 else t
    for sg in ends:
        x=sg*sh.END_X; o=sh.surf(sk,[x],te)[0]; no=sh.normals(sk,[x],te)[0]; no[:,0]=0
        k=o-no*(.05 if c['det']>=1 else 0); xe=sg*12.5
        lo=np.stack([k*[0,1,1]+[x,0,0],k*[0,1,1]+[xe,0,0]],0); vv=np.linspace(0,1,len(te))
        m.grid(lo,np.stack([no,no]),np.array([[at.tile_uv('rib',a,b) for b in vv] for a in(0,1)]))
        if c['det']>=1: m.grid(np.stack([o,lo[0]]),np.tile([sg,0,0.],(2,len(te),1)),np.tile(at.tile_uv('black',.5,.5),(2,len(te),1)))
        cp=np.vstack([lo[1],[[xe,0,lo[1][-1,2]]]]); 
        m.add(cp,np.tile([sg,0,0.],(len(cp),1)),np.tile(at.tile_uv('black',.5,.5),(len(cp),1)),[[len(cp)-1,j,j+1] for j in range(len(cp)-2)])

def bogie_half(m,x0,c):
    s=c['wh']; d=c['det']
    for dx in(1.25,-1.25):
        x=x0+dx; r=sh.WHEEL_R
        m.tube((x,.66,r),(x,.79,r),r,'metal',s,True,capt='wheel')
        if d>=3: m.tube((x,.635,r),(x,.66,r),r+.028,'metal',s,True,capt='wheel'); m.tube((x,.0,r),(x,.64,r),.095,'dark',10)
        if d>=2:
            m.box((x-.17,1.02,.27),(x+.17,1.33,.60),'dark')
        if d>=3:
            m.tube((x+.0,1.17,.58),(x,1.17,.76),.11,'dark',10); m.tube((x,1.33,r),(x,1.37,r),.12,'metal',12,True)
    if d>=2:   # side frame: flat beam with raised centre, light grey like the prototype
        m.box((x0-1.62,1.06,.60),(x0+1.62,1.30,.76),'frame',taper=.12)
        m.box((x0-.55,1.04,.42),(x0+.55,1.28,.60),'frame',taper=-.18)
        m.box((x0-.62,.0,.30),(x0+.62,.62,.66),'dark',skip='-y')
    if d>=3:
        m.tube((x0-.25,1.42,.70),(x0+.95,1.42,.70),.045,'metal',8,True); m.tube((x0-.7,1.42,.70),(x0-.25,1.42,.70),.065,'dark',10,True)
        m.tube((x0-.35,1.17,.70),(x0-.35,1.17,.84),.2,'black',14); m.tube((x0+.35,1.17,.70),(x0+.35,1.17,.84),.2,'black',14)
        m.box((x0-.28,1.30,.46),(x0+.28,1.36,.58),'metal')

def under_nose(m,c):
    if c['det']<2: return
    a=np.linspace(0,1,9 if c['det']==3 else 5)   # snow plough
    x=sh.TIP_X-1.35-1.1*a**1.8; y=1.25*a**.8
    top=np.stack([x,y,.46-.08*a],-1); bot=np.stack([x+.10,y*.98,0*a+.13],-1)
    n=np.stack([1-.65*a,.25+.6*a,0*a-.1],-1); n/=np.linalg.norm(n,axis=1,keepdims=True)
    m.grid(np.stack([top,bot]),np.stack([n,n]),np.array([[at.tile_uv('dark',i,j) for i in a] for j in(0,1)]))

def lens(m,kind,c):
    """head / tail light patch that follows the nose surface"""
    k={3:(6,18),2:(3,12),1:(1,8),0:(1,5)}.get(c['det']); 
    if not k: return
    P=[];N=[];U=[]; tile='lens_w' if kind=='lead' else 'lens_r'
    for i in range(k[0]+1):
        for j in range(k[1]+1):
            a=2*np.pi*j/k[1]; r=i/k[0]; e=np.cos(a)*r; f=np.sin(a)*r
            d=1.17+.44*e; y=.95+.125*f*(1-.35*e)+.17*e
            p,n=sh.hit('lead',sh.TIP_X-d,y); P.append(p+n*(.006 if c['det']>=2 else .015));N.append(n);U.append(at.tile_uv(tile,.5+.5*e,.5+.5*f))
    m.grid(np.array(P).reshape(k[0]+1,k[1]+1,3),np.array(N).reshape(k[0]+1,k[1]+1,3),np.array(U).reshape(k[0]+1,k[1]+1,2))

def fairing(m,x0,x1,w,h,ns,nr,z0=3.56,sharp=.35,tile='roof'):
    s=np.linspace(0,1,ns+1); r=np.linspace(0,np.pi/2,nr+1)
    e=np.minimum(1,np.minimum(s,1-s)/sharp); e=np.sin(e*np.pi/2)**1.3
    P=np.zeros((ns+1,nr+1,3)); P[...,0]=(x0+(x1-x0)*s)[:,None]; P[...,1]=w*np.sin(r)**.7*(.35+.65*e[:,None]); P[...,2]=z0+h*e[:,None]*np.cos(r)**.7
    du=np.gradient(P,axis=0) if ns>1 else P*0; dv=np.gradient(P,axis=1); n=np.cross(du,dv); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
    n*=np.where((n*np.array([0,1,1])).sum(-1,keepdims=True)<0,-1,1); n[:,0,1]=0
    n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9); n[np.linalg.norm(n,axis=-1)<.5]=[0,0,1]
    m.grid(P,n,np.array([[at.tile_uv(tile,a,b/(np.pi/2)) for b in r] for a in s]))

def shield(m,c):
    ns={3:26,2:14,1:8,0:4,-1:0}[c['det']]
    if not ns: return
    X0,X1=-3.28,-9.17; s=np.linspace(0,1,ns+1) if ns>8 else np.array([0,.12,.22,.33,.5,.67,.78,.88,1]) if ns==8 else np.array([0,.29,.5,.71,1.])
    a=np.clip(np.minimum(s,1-s)/.31,0,1); hgt=1.17*(a*a*(3-2*a))**.85; x=X0+(X1-X0)*s; th=.035
    bot=np.stack([x,0*x+1.06,0*x+3.37],-1); top=np.stack([x,1.06-.05*hgt/1.17,3.39+hgt],-1)
    uvo=np.array([[at.tile_uv('cover',i,1-j*z/1.17) for i,z in zip(s,hgt)] for j in(0,1)])
    for sg in(1,-1):
        off=np.array([0,sg*th,0]); m.grid(np.stack([bot,top])+off,np.tile([0,.996*sg,.08],(2,ns+1,1)),uvo)
    if c['det']>=1:
        m.grid(np.stack([top+[0,th,0],top-[0,th,0]]),np.tile([0,0,1.],(2,ns+1,1)),np.tile(at.tile_uv('cover',.5,.05),(2,ns+1,1)))

def roofgear(m,kind,c):
    d=c['det']
    if kind in('std','panto','green') and d>=1:
        fairing(m,11.6,9.6,.42,.13,{3:12,2:8,1:4}[d],{3:6,2:4,1:2}[d])
    if kind=='panto' and d>=0:
        fairing(m,-.8,-5.2,.36,.55,{3:18,2:10,1:6,0:3}[d],{3:8,2:5,1:3,0:2}[d],sharp=.5)
        if d>=1: fairing(m,-9.0,-10.9,.30,.34,{3:10,2:6,1:3}[d],{3:6,2:4,1:2}[d],sharp=.6)
def panto_arm(m,c):
    d=c['det']; s={3:8,2:6,1:4}.get(d)
    if not s: return
    x=-6.2
    if d>=2:
        for dx in(.55,-.55): 
            m.tube((x+dx,.42,3.55),(x+dx,.42,3.86),.075,'white',s+2,True); m.tube((x+dx,-.42,3.55),(x+dx,-.42,3.86),.075,'white',s+2,True)
        m.box((x-.7,-.5,3.86),(x+.7,.5,3.94),'metal')
    k=(x-.95,0,4.42); m.tube((x+.45,0,3.92),k,.065,'metal',s,d>=3); m.tube(k,(x+.35,0,4.93),.045,'metal',s,d>=3)
    if d>=3: m.tube((x+.28,.12,3.96),(k[0]+.05,.12,k[2]-.12),.018,'metal',5)
    if d>=2:
        for dx in(.24,.46):
            m.box((x+dx-.03,-.55,4.94),(x+dx+.03,.55,4.985),'copper')
            if d>=3:
                for q in(1,-1): m.tube((x+dx,q*.55,4.965),(x+dx,q*.86,4.80),.018,'metal',5)
    else: m.quad([(x+.2,-.8,4.96),(x+.5,-.8,4.96),(x+.5,.8,4.96),(x+.2,.8,4.96)],'copper',(0,0,1))

def nose_extras(m,c):
    if c['det']<3: return
    for d,h in((11.2,.18),(12.6,.12)):   # antenna blades (centre line)
        x=sh.TIP_X-d; m.box((x-.16,-.012,3.48),(x+.10,.012,3.5+h),'white',taper=.04)

def car(kind,lv,extra=None):
    c=dict(L[lv],**(extra or {})); m=M(); shell(m,kind,c); lead=kind in('lead','tail')
    if c['wh']:
        if c['cut']:
            for b in(sh.BOGIE_X,-sh.BOGIE_X): bogie_half(m,b,c)
    if lead: under_nose(m,c); lens(m,kind,c)
    if kind=='panto': shield(m,c)
    roofgear(m,kind,c); m.mirror_y(0)
    if kind=='panto': panto_arm(m,c)
    if lead: nose_extras(m,c)
    return m.done()

TABLE=[(150,0),(300,1),(2500,9),(5000,14),(30000,34),(60000,49)]   # MSFS 2024 SDK, "High"
def sdk_min(v):
    if v<=150: return 0
    a=np.array(TABLE[1:],float); 
    if v<=300: return (v-150)/150
    return float(np.exp(np.interp(np.log(v),np.log(a[:,0]),np.log(a[:,1]))))

NAMES={'lead':'N700S_EndCar_Head','tail':'N700S_EndCar_Tail','std':'N700S_MidCar_Standard','panto':'N700S_MidCar_Pantograph','green':'N700S_MidCar_Green'}
WANT=[45,22,9,2.5,0]     # switch points in % of screen height, raised to the SDK curve if that is higher
def gltf(path,name,mesh,far):
    p,n,uv,i=mesh; P=p[:,[1,2,0]].astype('<f4'); N=n[:,[1,2,0]]; N=(N/np.linalg.norm(N,axis=1,keepdims=True)).astype('<f4'); U=uv.astype('<f4')
    I=i.reshape(-1).astype('<u2'); assert len(P)<65536
    blobs=[P.tobytes(),N.tobytes(),U.tobytes(),I.tobytes()+(b'\0\0' if len(I)%2 else b'')]; off=0; bv=[]
    for k,b in enumerate(blobs):
        bv.append(dict(buffer=0,byteOffset=off,byteLength=len(b) if k<3 else len(I)*2,target=34962 if k<3 else 34963)); off+=len(b)
    open(path+'.bin','wb').write(b''.join(blobs))
    tex=['N700S_ALBD.png','N700S_COMP.png','N700S_EMIS.png']+([] if far else ['N700S_NORM.png'])
    mat=dict(name='N700S_Body'+('_Far' if far else ''),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)),
             occlusionTexture=dict(index=1),emissiveTexture=dict(index=2),emissiveFactor=[1,1,1],
             extensions={'ASOBO_material_day_night_switch':{'enabled':True}})
    if not far: mat['normalTexture']=dict(index=3)
    g=dict(asset=dict(version='2.0',generator='N700S procedural builder',extensions={'ASOBO_normal_map_convention':{'tangent_space_convention':'DirectX'}}),
      extensionsUsed=['ASOBO_normal_map_convention','ASOBO_material_day_night_switch'],scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0)],
      meshes=[dict(name=name,primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[mat],
      textures=[dict(source=k) for k in range(len(tex))],images=[dict(uri=t) for t in tex],
      buffers=[dict(uri=os.path.basename(path)+'.bin',byteLength=off)],bufferViews=bv,
      accessors=[dict(bufferView=0,componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()),
        dict(bufferView=1,componentType=5126,count=len(N),type='VEC3'),dict(bufferView=2,componentType=5126,count=len(U),type='VEC2'),
        dict(bufferView=3,componentType=5123,count=len(I),type='SCALAR')])
    json.dump(g,open(path+'.gltf','w'),indent=1)
if __name__=='__main__':
    rep=[]
    for kind,nm in NAMES.items():
        d=OUT; os.makedirs(d,exist_ok=True); lods=[]
        for lv in range(5):
            me=car(kind,lv); f=f'{nm}_LOD{lv:02d}'; gltf(os.path.join(d,f),f,me,lv>=3)
            v=len(me[0]); need=sdk_min(v); ms=0 if lv==4 else max(WANT[lv],np.ceil(need*2)/2,1)
            lods.append((f,ms)); rep.append(dict(model=nm,lod=lv,vertices=v,triangles=len(me[3]),minSize=float(ms),sdkHigh=round(need,1)))
        gid=str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s-msfs2024/'+nm))
        with open(os.path.join(d,nm+'.xml'),'w') as h:
            h.write(f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1" guid="{{{gid}}}">\n    <LODS>\n'+''.join(f'        <LOD minSize="{b:g}" ModelFile="{a}.gltf"/>\n' for a,b in lods)+'    </LODS>\n</ModelInfo>\n')
    json.dump(rep,open(sys.argv[2],'w'),indent=1)
    for r in rep: print(r)
