"""New cars (model 4.1) with open door ways, vestibules, sliding leaves and lights. x forward, y left, z up, rail top = 0"""
import sys,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/src',H]
import build as B, shape as sh, atlas as at, layout as lay, asobo as A
NIGHT=1200; W=.78; Z0,Z1=1.29,3.11                                         # cd/m2 at full brightness; door opening
KIND={'Head':('lead',1),'Tail':('tail',-1),'Standard':('std',1),'Pantograph':('panto',1),'Green':('green',1)}   # shell, platform side (+1 left)
def clean(q):
    """drops triangles without area and gives vertices without a normal that of their triangles"""
    p,n,uv,i=q; f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]); ok=np.linalg.norm(f,axis=1)>1e-10; i,f=i[ok],f[ok]; n=np.array(n,float); bad=~(np.linalg.norm(n,axis=1)>1e-3)
    if bad.any():
        g=np.zeros_like(n); [np.add.at(g,i[:,c],f) for c in range(3)]; l=np.linalg.norm(g,axis=1); g[l<1e-12]=(0,0,1); n[bad]=(g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12))[bad]
    u,inv=np.unique(i,return_inverse=True); return p[u],n[u],uv[u],inv.reshape(-1,3)
def info(k): kind,side=KIND[k]; lay.variant(kind); st=lay.strip_of(kind); return kind,side,st,('lead' if st=='lead' else 'mid'),lay.doors(st)
def tz(sk,x,z): t=np.linspace(sh.T_KEYS[4],1,3000); return np.interp(-np.atleast_1d(z),-sh.section(sk,[x],t)[1][0],t)
def edge(sk,x,n=10): t=tz(sk,x,np.linspace(Z1,Z0,n)); return sh.surf(sk,[x],t)[0]
def clip(p,n,uv,i,boxes,side):
    """cuts the door openings x0..x1, Z0..Z1 out of the wall; new vertices are interpolated"""
    V=np.hstack([p,n,uv]); keep=np.ones(len(i),bool); add=[]; T=V[i]
    for x0,x1 in boxes:
        X,Z=T[...,0],T[...,2]; m=(X.min(1)<x1-1e-6)&(X.max(1)>x0+1e-6)&(Z.min(1)<Z1-1e-6)&(Z.max(1)>Z0+1e-6)&((T[...,1]*side).min(1)>1.38)
        keep&=~m
        for tri in T[m]:
            poly=[*tri]
            for ax,lim,s in((0,x0,-1),(0,x1,1),(2,Z0,-1),(2,Z1,1)):              # s*(q-lim)>0 is outside
                o,r=[],[]; f=[s*(q[ax]-lim) for q in poly]
                for a in range(len(poly)):
                    b=(a+1)%len(poly); (o if f[a]>0 else r).append(poly[a])
                    if f[a]*f[b]<0: c=poly[a]+(poly[b]-poly[a])*f[a]/(f[a]-f[b]); o.append(c); r.append(c)
                add+=[(o[0],o[j],o[j+1]) for j in range(1,len(o)-1)]; poly=r
                if len(poly)<3: break
    M=B.M(); i=i[keep]; u,inv=np.unique(i,return_inverse=True); M.add(p[u],n[u],uv[u],inv.reshape(-1,3))
    if add: a=np.array(add).reshape(-1,8); nn=a[:,3:6]; M.add(a[:,:3],nn/np.linalg.norm(nn,axis=1,keepdims=True),a[:,6:],np.arange(len(a)).reshape(-1,3))
    return M,int((~keep).sum())
def quads(m,a,b,n):
    a,b=np.asarray(a,float),np.asarray(b,float); k=len(a); m.add(np.vstack([a,b]),np.repeat(np.array([n],float),2*k,0),np.zeros((2*k,2))+.5,[q for j in range(k-1) for q in((j,j+1,k+j+1),(j,k+j+1,k+j))])
def vest(m,f,x,side,sk):
    S=np.array([1,side,1.]); d=.15; h=W/2; ea,eb=edge(sk,x+h),edge(sk,x-h); wall=1.10; far=lambda P:P*[1,0,1]-[0,wall,0]; lim=[12.17,9,9]
    for s,e in((1,ea),(-1,eb)):
        quads(m,e*S,(e-[0,d,0])*S,(-s,0,0)); r=e-[0,d,0]+[s*.30,0,0]; r[:,0]=np.clip(r[:,0],-12.17,12.17); quads(m,r*S,far(r)*S,(-s,0,0))
    A0,B0=[np.clip(q-[0,d,0]+[s*.30,0,0],[-12.17,-9,0],lim) for q,s in((eb,-1),(ea,1))]
    for q,g,nz in((0,m,-1),(-1,f,1)):
        quads(g,[eb[q]*S,ea[q]*S],[(eb[q]-[0,d,0])*S,(ea[q]-[0,d,0])*S],(0,0,nz)); quads(g,[A0[q]*S,B0[q]*S],[far(A0[q])*S,far(B0[q])*S],(0,0,nz))
    quads(m,[far(A0[0])*S,far(B0[0])*S],[far(A0[-1])*S,far(B0[-1])*S],(0,side,0))
    y=-wall+.012; q=lambda c,ww,z,hh:quads(f,[(c-ww/2,y*side,z+hh/2),(c+ww/2,y*side,z+hh/2)],[(c-ww/2,y*side,z-hh/2),(c+ww/2,y*side,z-hh/2)],(0,side,0))
    zc=(Z0+Z1)/2; q(x,.36,2.69,.55); [q(x+s*.39,.016,zc,Z1-Z0) for s in(1,-1)]
def parts(k):
    kind,side,st,sk,D=info(k); m,f=B.M(),B.M()
    for x in D: vest(m,f,x,side,sk)
    return m,f
def room(k): return [(parts(k)[0].done(),A.plain('N700S_Innen',(.80,.79,.76),.6,(60,55,46)))]
def shell(k,lv): return [(clean(B.car(KIND[k][0],lv)[0]),A.body(NIGHT,lv>=3))]             # without the glass in front of the lamp: one part per file
def car(k,lv):
    kind,side,st,sk,D=info(k); p,n,uv,i=clean(B.car(kind,lv)[0]); M,cut=clip(p,n,uv,i,[(x-W/2,x+W/2) for x in D],side)
    q=parts(k)[1].done(); M.add(q[0],q[1],np.tile(at.tile_uv('metal',.5,.5),(len(q[0]),1)),q[3]); return [(clean(M.done()),A.body(NIGHT))],cut
def uvf(st,sk,x,t):
    for xa,xb,mod,c0,sc in lay.spans(st):
        if xb-1e-6<=x<=xa+1e-6:
            if mod=='front': return at.front_uv(float(sh.arc_of_d(sh.TIP_X-x)/sh.arc_of_d(at.D_FRONT)),t)
            if mod=='door': return at.mod_uv(mod,c0+(xa-x)*sc,float(B.vmap(np.array([x]),np.array([[t]]))[0,0]) if sk=='lead' else t)
    raise ValueError(x)
def leaf(k,lv,which=None):
    kind,side,st,sk,D=info(k); m=B.M(); S=np.array([1,side,1.]); zz=np.r_[Z1+.03,np.linspace(Z1,Z0,10),Z0-.03]
    for x in (D if which is None else [D[which]]):
        xs=np.r_[x+W/2+.03,np.linspace(x+W/2,x-W/2,3 if lv==0 else 2),x-W/2-.03]; t=np.array([tz(sk,q,zz) for q in xs]); p=sh.surf(sk,xs,t); n=sh.normals(sk,xs,t); p=p-n*.006
        m.grid(p*S,n*S,np.array([[uvf(st,sk,a,b) for b in t[j]] for j,a in enumerate(xs)]))
        if lv==0:
            for q,s in((0,1),(-1,-1)): e=p[q]; g=np.tile(at.tile_uv('metal',.5,.5),(2,len(zz),1)); m.grid(np.stack([e,e-[0,.035,0]])*S,np.tile([s,0,0.],(2,len(zz),1)),g)
    return [(m.done(),A.body(NIGHT))]
def lamps(k):
    g=lambda P:(float(P[1]),float(P[2]),float(P[0])); L=[]; d=sh.LAMP['d0']+.70*(sh.LAMP['d1']-sh.LAMP['d0']); su,sl=sh.lamp_s(d); t=np.array([[float(sh.wall_t((su+sl)/2))]]); p=sh.surf('lead',[sh.TIP_X-d],t)[0,0]; n=sh.normals('lead',[sh.TIP_X-d],t)[0,0]
    for s in(1,-1): L.append(A.light(f'Lampe_{"L" if s>0 else "R"}',g((p+n*.03+[.10,0,0])*[1,s,1]),(0,0,1),[1,.96,.88] if k=='Head' else [1,.02,0],9000 if k=='Head' else 5000,160,True,True))
    if k=='Head': L.append(A.light('Fernlicht',(0,1.6,sh.TIP_X+.4),(0,-.035,1),[1,.96,.88],250000,38))
    return L
if __name__=='__main__':
    for k in KIND:
        print(k,'Tueren',[round(x,3) for x in info(k)[4]],[ (len(shell(k,l)[0][0][0]),len(shell(k,l)[0][0][3])) for l in range(5)],'offen',[(len(car(k,l)[0][0][0][0]),car(k,l)[1]) for l in range(3)],'Blatt',len(leaf(k,0)[0][0][3]))
    # steht das offene Blatt aus der Wand?
    for k,sl in(('Head',-.84),('Tail',-.84),('Standard',.84),('Green',.84)):
        kind,side,st,sk,D=info(k); p=leaf(k,0)[0][0][0]
        for x in D:
            q=p[abs(p[:,0]-x)<.6]; w=[]
            for v in q:
                X=v[0]+sl; 
                if abs(X)>12.25 and sk!='lead' or X<-12.25: w.append(9); continue
                w.append(abs(v[1])-sh.surf(sk,[X],np.array([tz(sk,X,v[2])[0]]))[0,0][1])
            print(k,x,'Blatt gegen Wand nach dem Schieben max %.3f'%max(w))
    print([l['translation'] for l in lamps('Head')])
