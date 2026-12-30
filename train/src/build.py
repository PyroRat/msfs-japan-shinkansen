"""Builds the five N700S car meshes in five LODs (glTF + bin + MSFS model XML)."""
import numpy as np, json, os, sys, uuid
import shape as sh, atlas as at, layout as lay

class M:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.i=[];s.c=0
    def add(s,p,n,uv,i):
        p,n,uv,i=[np.asarray(a,float) for a in(p,n,uv)]+[np.asarray(i,int).reshape(-1,3)]
        fn=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]); ok=np.linalg.norm(fn,axis=1)>1e-10; i,fn=i[ok],fn[ok]
        fl=(fn*n[i].sum(1)).sum(1)<0; i[fl]=i[fl][:,[0,2,1]]
        s.p.append(p);s.n.append(n);s.uv.append(uv);s.i.append(i+s.c);s.c+=len(p)
    def grid(s,p,n,uv,mask=None):
        a,b=p.shape[:2]; ix=np.arange(a*b).reshape(a,b)
        q=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1)
        q=q[mask] if mask is not None else q.reshape(-1,4)
        s.add(p.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]))
    def patch(s,P,tile,flip=1,uv=None):
        """free-form grid with normals from the grid itself; flip chooses the side"""
        du=np.gradient(P,axis=0); dv=np.gradient(P,axis=1); n=np.cross(du,dv)*flip
        n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12)
        a,b=P.shape[:2]
        if uv is None: uv=np.array([[at.tile_uv(tile,i/(a-1),j/(b-1)) for j in range(b)] for i in range(a)])
        s.grid(P,n,uv)
    def quad(s,p,tile,n=None,uvs=((0,0),(1,0),(1,1),(0,1))):
        p=np.asarray(p,float); nn=np.cross(p[1]-p[0],p[3]-p[0]); nn/=np.linalg.norm(nn)
        if n is not None and nn@np.asarray(n)<0: nn=-nn
        s.add(p,np.repeat(nn[None],4,0),[at.tile_uv(tile,*c) for c in uvs],[[0,1,2],[0,2,3]])
    def box(s,lo,hi,tile,skip='',taper=0):
        x0,y0,z0=lo;x1,y1,z1=hi;t=taper
        v=lambda a,b,c:((x1-t*c if a else x0+t*c),(y1 if b else y0),(z1 if c else z0))
        F={'+x':((1,0,0),(1,1,0),(1,1,1),(1,0,1)),'-x':((0,0,0),(0,1,0),(0,1,1),(0,0,1)),'+y':((0,1,0),(1,1,0),(1,1,1),(0,1,1)),
           '-y':((0,0,0),(1,0,0),(1,0,1),(0,0,1)),'+z':((0,0,1),(1,0,1),(1,1,1),(0,1,1)),'-z':((0,0,0),(1,0,0),(1,1,0),(0,1,0))}
        for k,f in F.items():
            if k in skip: continue
            d=np.zeros(3); d['xyz'.index(k[1])]=1 if k[0]=='+' else -1
            s.quad([v(*c) for c in f],tile,d)
    def tube(s,a,b,r,tile,seg=8,caps=False,r2=None,capt=None,vr=(0,1)):
        a,b=np.asarray(a,float),np.asarray(b,float); w=(b-a)/np.linalg.norm(b-a); r2=r if r2 is None else r2
        u=np.cross(w,[0,0,1.] if abs(w[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); v=np.cross(w,u)
        th=np.linspace(0,2*np.pi,seg+1); d=np.cos(th)[:,None]*u+np.sin(th)[:,None]*v
        P=np.stack([a+d*r,b+d*r2],1); uv=np.array([[at.tile_uv(tile,k/seg,j) for j in vr] for k in range(seg+1)])
        s.grid(P,np.repeat(d[:,None],2,1),uv)
        if caps:
            for c,sg,R in((a,-1,r),(b,1,r2)):
                if caps=='b' and sg<0 or caps=='a' and sg>0: continue
                p=np.vstack([c+d[:-1]*R]); uv=[at.tile_uv(capt or tile,.5+.48*np.cos(q),.5+.48*np.sin(q)) for q in th[:-1]]
                s.add(p,np.repeat((w*sg)[None],seg,0),uv,[[0,k,k+1] for k in range(1,seg-1)])
    def path(s,pts,r,tile,seg=6):
        for a,b in zip(pts[:-1],pts[1:]): s.tube(a,b,r,tile,seg)
    def mirror_y(s,k0):
        for j in range(k0,len(s.p)):
            p,n=s.p[j].copy(),s.n[j].copy(); p[:,1]*=-1;n[:,1]*=-1
            off=sum(len(q) for q in s.p[:j]); s.p.append(p);s.n.append(n);s.uv.append(s.uv[j]);s.i.append(s.i[j][:,[0,2,1]]-off+s.c);s.c+=len(p)
    def done(s):
        if not s.p: return None
        p,n,uv,i=np.vstack(s.p),np.vstack(s.n),np.vstack(s.uv),np.vstack(s.i)
        used,inv=np.unique(i,return_inverse=True); p,n,uv,i=p[used],n[used],uv[used],inv.reshape(-1,3)
        key=np.round(np.hstack([p*1e4,n*1e3,uv*4e4])).astype(np.int64)
        _,f,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); i=inv.reshape(-1)[i]
        i=i[(i[:,0]!=i[:,1])&(i[:,1]!=i[:,2])&(i[:,0]!=i[:,2])]
        P=p[f]; area=np.linalg.norm(np.cross(P[i[:,1]]-P[i[:,0]],P[i[:,2]]-P[i[:,0]]),axis=1); i=i[area>1e-9]
        used,inv=np.unique(i,return_inverse=True); return P[used],n[f][used],uv[f][used],inv.reshape(-1,3)

# per LOD: nose stations, lamp (stations, cavity rows), end-car rows per upper piece (roof, B fillet, canopy flank, K fillet, upper wall
# and wing, edge fillet), rows below the lamp, lower rows, the same for the plain cars (7 upper pieces), wheel segments, bogie bays, detail level
L=[dict(nose=64,lamp=(14,5),up=(5,4,4,3,7,2),wall=3,lo=(5,2),mup=(4,1,1,5,1,0,1),mlo=(4,1),wh=28,cut=1,det=3),
   dict(nose=36,lamp=(8,3),up=(3,2,3,2,4,1),wall=2,lo=(3,1),mup=(3,1,1,3,1,0,1),mlo=(2,1),wh=16,cut=1,det=2),
   dict(nose=22,lamp=None,up=(2,1,2,1,3,1),wall=2,lo=(2,1),mup=(2,1,1,2,1,0,1),mlo=(1,1),wh=10,cut=1,det=1),
   dict(nose=11,lamp=None,up=(1,1,1,1,2,0),wall=1,lo=(1,1),mup=(1,0,1,1,0,0,1),mlo=(1,1),wh=0,cut=0,det=0),
   dict(nose=6,lamp=None,up=(1,0,1,0,1,0),wall=1,lo=(0,1),mup=(0,0,1,1,0,0,1),mlo=(0,1),wh=0,cut=0,det=-1)]
BOG=(sh.BOGIE_X,-sh.BOGIE_X)

def tmat(xs,lead,c):
    """row parameters for stations xs: (N,M) matrix, column of the lamp's upper edge, first row of the bogie opening"""
    N=len(xs); cols=[np.zeros(N)]; jl=None
    for r,n in enumerate(c['up'] if lead else c['mup']):
        if n>0: cols+=[np.full(N,v) for v in np.linspace(sh.T_KEYS[r],sh.T_KEYS[r+1],n+1)[1:]]
    if lead:
        nb=c['wall']
        if c['lamp']:
            su,sl=sh.lamp_s(sh.TIP_X-xs); jl=len(cols); cols+=[sh.wall_t(su),sh.wall_t(sl)]
            cols+=[sh.wall_t(sl+(1-sl)*k/(nb+1)) for k in range(1,nb+1)]+[np.full(N,sh.TU)]
        else: cols+=[np.full(N,float(sh.wall_t(k/nb))) for k in range(1,nb+1)]
    lo=c['lo'] if lead else c['mlo']
    if lo[0]>0: cols+=[np.full(N,v) for v in np.linspace(sh.TU,sh.TS,lo[0]+1)[1:]]
    q=list(np.linspace(0,1,lo[1]+1)[1:]); jc=0
    cols+=[np.full(N,sh.TS+(1-sh.TS)*v) for v in q]
    return np.stack(cols,1),jl,jc

def front_d(c):
    n=c['nose']; D=at.D_FRONT
    d=D*np.linspace(0,1,n+1)**1.75 if c['det']>=1 else np.array([0,.05,.25,.8,1.8,3.2,4.3,5.0,5.8,6.8,8.4,D] if n==11 else [0,.12,.9,3.6,5.6,7.4,D])
    if c['lamp']:
        d0,d1=sh.LAMP['d0'],sh.LAMP['d1']; f=(1-np.cos(np.pi*np.linspace(0,1,c['lamp'][0]+1)))/2
        d=np.concatenate([d[(d<d0-.03)|(d>d1+.03)],d0+(d1-d0)*f])
    if c['cut']:
        cuts=np.array([6.1-sh.BAY,6.1+sh.BAY]); d=np.concatenate([d[np.min(np.abs(d[:,None]-cuts),1)>.09],cuts])
    return np.unique(np.round(d,5))

_tg=np.linspace(sh.T_KEYS[4],1,3000); _zg=sh.section('mid',[0.],_tg)[1][0]
def vmap(xs,T):
    """end car behind the unique front strip: its roof is still a little lower than on the other cars, so the
    repeating wall texture is placed by height instead of by section parameter"""
    Z=sh.section('lead',xs,T)[1]; tk=sh.T_KEYS[4]; zk=sh.section('lead',xs,np.array([tk]))[1][:,:1]
    f=lambda z: np.interp(-z,-_zg,_tg)
    return np.where(T>=tk,f(Z),T*f(zk)/tk)

_tz={}
def t_of_z(sk,x,z):
    k=(sk,round(float(x),3) if sk=='lead' else 0)
    if k not in _tz:
        t=np.linspace(sh.T_KEYS[4],sh.TU,500); _tz[k]=(t,sh.section(sk,[x],t)[1][0])
    return float(np.interp(-z,-_tz[k][1],_tz[k][0]))

def _block(mask,CH,lo,hi,m0,m1,half=False):
    """grid cells whose outer lines enclose the chart rectangle lo..hi with a margin: (i0,i1,j0,j1) or None"""
    c0=CH[:,0,0]; s0=1 if c0[-1]>c0[0] else -1; s1=1 if CH[0,-1,1]>CH[0,0,1] else -1
    a=s0*c0; ia=np.where(a<=min(s0*lo[0],s0*hi[0])-m0)[0]; ib=np.where(a>=max(s0*lo[0],s0*hi[0])+m0)[0]
    if not len(ia) or not len(ib): return None
    i0,i1=ia[-1],ib[0]                       # s0*c0 and s1*c1 both grow with the index
    b=s1*CH[i0:i1+1,:,1]; L1=min(s1*lo[1],s1*hi[1]); H1=max(s1*lo[1],s1*hi[1])
    ja=np.where(b.max(0)<=L1-m1)[0]; j0=0 if half else (ja[-1] if len(ja) else None)
    if j0 is None: return None
    jb=np.where(b.min(0)>=H1+m1)[0]; jb=jb[jb>j0]
    if not len(jb): return None
    j1=jb[0]
    if i1<=i0 or not mask[i0:i1,j0:j1].all(): return None
    return int(i0),int(i1),int(j0),int(j1)

def _reveal(m,ip,inn,depth,closed):
    """dark step from the hull down to the sunk pane"""
    k=len(ip); v=ip.mean(0)-ip; v-=(v*inn).sum(1,keepdims=True)*inn; v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
    idx=[(a,(a+1)%k) for a in range(k if closed else k-1)]
    m.add(np.vstack([ip,ip-inn*depth]),np.vstack([v,v]),np.tile(at.tile_uv('rubber',.5,.5),(2*k,1)),[t for a,b in idx for t in((a,b,b+k),(a,b+k,a+k))])

def rect_well(m,mask,P,N,UV,CH,sk,xc,zc,w,h,r,depth,uvf,nc=3):
    """recessed pane with round corners in a side wall: the grid cells under it are cut and sunk, a ring at hull level joins
    the cut edge to the pane outline, a dark reveal closes the step"""
    pts=[]
    for sx,sz,a0 in((1,1,0),(-1,1,.5),(-1,-1,1.),(1,-1,1.5)):
        for q in np.linspace(0,np.pi/2,nc+1): pts.append((xc+sx*(w/2-r)+r*np.cos(a0*np.pi+q),zc+sz*(h/2-r)+r*np.sin(a0*np.pi+q)))
    ich=np.array(pts); blk=_block(mask,CH,ich.min(0),ich.max(0),.012,.012)
    if blk is None: return False
    i0,i1,j0,j1=blk; mask[i0:i1,j0:j1]=False; sl=np.s_[i0:i1+1,j0:j1+1]; m.grid(P[sl]-N[sl]*depth,N[sl],UV[sl])
    ip=[];inn=[];iuv=[]
    for x,z in pts:
        t=np.array([[t_of_z(sk,x,z)]]); ip.append(sh.surf(sk,[x],t)[0,0]); inn.append(sh.normals(sk,[x],t)[0,0]); iuv.append(uvf(x,t[0,0]))
    ip,inn,iuv=np.array(ip),np.array(inn),np.array(iuv)
    per=np.array([(i,j0) for i in range(i0,i1)]+[(i1,j) for j in range(j0,j1)]+[(i,j1) for i in range(i1,i0,-1)]+[(i0,j) for j in range(j1,j0,-1)]).T
    op,on,ou,oc=P[per[0],per[1]],N[per[0],per[1]],UV[per[0],per[1]],CH[per[0],per[1]]
    ang=lambda q: np.arctan2(q[:,1]-zc,q[:,0]-xc); aa=ang(oc); ab=ang(ich); oa=np.argsort(aa,kind='stable'); ob=np.argsort(ab,kind='stable')
    ca=oc[oa]; k0=int(np.argmin(np.linalg.norm(ich[ob]-ca[0],axis=1))); ob=np.roll(ob,-k0); cb=ich[ob]      # both loops run the same way; start side by side
    A=oa; B=ob+len(op); na,nb=len(A),len(B); tris=[]; i=j=0
    while i<na or j<nb:                                         # walk both loops, always taking the shorter new diagonal
        if j>=nb: out=True
        elif i>=na: out=False
        else: out=np.linalg.norm(ca[(i+1)%na]-cb[j%nb])<=np.linalg.norm(cb[(j+1)%nb]-ca[i%na])
        if out: tris.append((A[i%na],A[(i+1)%na],B[j%nb])); i+=1
        else: tris.append((B[j%nb],B[(j+1)%nb],A[i%na])); j+=1
    m.add(np.vstack([op,ip]),np.vstack([on,inn]),np.vstack([ou,iuv]),tris); _reveal(m,ip[ob],inn[ob],depth,True)
    return True

TK=sh.T_KEYS; KT=3.5
def _yz(d,t): Y,Z=sh.section('lead',[sh.TIP_X-d],np.array([t])); return float(Y[0,0]),float(Z[0,0])
def f_screen(d,t):
    """windscreen, same outline as in paint.py (negative inside)"""
    ay,Z=_yz(d,t); yp=.45-.03*np.clip((Z-2.40)/.50,0,1); return max(2.40-.02*(ay/.45)**2-Z,Z-(2.93-.06*(ay/.45)**2),ay-yp,(t-TK[3])*9.)
def f_pane(d,t):
    """cab side pane, same outline as in paint.py"""
    ay,Z=_yz(d,t); yp=.45-.03*np.clip((Z-2.40)/.50,0,1); cap=np.hypot(d-5.75,(Z-2.82)*.9)-.17 if d>5.75 else -1.
    return max(2.40+.137*(d-4.0)-Z,(TK[1]-t)*12.,(yp+.11-ay)*.8,cap,(t-TK[4])*17.,Z-3.0)

def _loop(R):
    """ordered vertex loop round a set of grid cells (None if it is not one simple loop)"""
    nxt={}; a,b=R.shape
    for i,j in zip(*[q.tolist() for q in np.where(R)]):
        for p,q,di,dj in(((i,j),(i+1,j),0,-1),((i+1,j),(i+1,j+1),1,0),((i+1,j+1),(i,j+1),0,1),((i,j+1),(i,j),-1,0)):
            ii,jj=i+di,j+dj
            if not(0<=ii<a and 0<=jj<b and R[ii,jj]):
                if p in nxt: return None
                nxt[p]=q
    if not nxt: return None
    s0=next(iter(nxt)); out=[s0]; p=nxt[s0]
    while p!=s0:
        out.append(p); p=nxt.get(p)
        if p is None or len(out)>len(nxt): return None
    return out if len(out)==len(nxt) else None

def pane_well(m,mask,d,T,P,N,UV,f,cen,half,depth,lev=-.014,grow=.02):
    """recessed pane of free outline on the canopy: every grid cell the pane touches is cut and sunk; rays from the pane
    centre to the vertices on the edge of that cut carry the hull from the pane outline out to the edge, so the curvature
    of the canopy is kept; a dark reveal closes the step"""
    cen=np.array(cen,float); F=lambda c: f(c[0],max(c[1]/KT,0.))-lev; arc=float(sh.arc_of_d(at.D_FRONT))
    if F(cen)>=0: return False
    A,B=T.shape; V=np.full((A,B),9.)
    for i in np.where(abs(d-cen[0])<2.4)[0]:
        for j in np.where(T[i]<=TK[5])[0]: V[i,j]=f(d[i],T[i,j])
    c=V<=grow; R=(c[:-1,:-1]|c[1:,:-1]|c[1:,1:]|c[:-1,1:])&mask; per=_loop(R)
    if per is None: return False
    if half:                                                   # open path from one end of the centre line round to the other
        k0=max((q for q in range(len(per)) if per[q][1]==0),key=lambda q: per[q][0]); per=per[k0:]+per[:k0]
        k1=next(q for q in range(1,len(per)) if per[q][1]==0); per=per[:k1+1]
    def edge(v):
        lo,hi=0.,1.
        if F(cen+v)<0: return .97
        for _ in range(30):
            mid=.5*(lo+hi)
            if F(cen+mid*v)<0: lo=mid
            else: hi=mid
        return lo
    mask[R]=False; ii,jj=np.where(R); i0,i1,j0,j1=ii.min(),ii.max(),jj.min(),jj.max(); sl=np.s_[i0:i1+2,j0:j1+2]
    m.grid(P[sl]-N[sl]*depth,N[sl],UV[sl],R[i0:i1+1,j0:j1+1])
    rows=[]
    for i,j in per:
        v=np.array([d[i],KT*T[i,j]])-cen; q=edge(v); row=[]
        for k in(0,1/3,2/3):
            cc=cen+(q+(1-q)*k)*v; t=np.array([[max(cc[1]/KT,0.)]]); x=sh.TIP_X-cc[0]
            row.append((sh.surf('lead',[x],t)[0,0],sh.normals('lead',[x],t)[0,0],at.front_uv(float(sh.arc_of_d(cc[0]))/arc,t[0,0])))
        row.append((P[i,j],N[i,j],UV[i,j])); rows.append(row)
    if not half: rows.append(rows[0])
    G=[np.array([[r[k] for r in row] for row in rows],float) for k in range(3)]; m.grid(*G)
    n=len(per); _reveal(m,G[0][:n,0],G[1][:n,0],depth,not half)
    return True

def front_wells(m,mask,xs,d,T,P,N,UV):
    arc=float(sh.arc_of_d(at.D_FRONT)); uvf=lambda x,t: at.front_uv(float(sh.arc_of_d(sh.TIP_X-x))/arc,t)
    CH=np.stack([np.broadcast_to(xs[:,None],T.shape),P[...,2]],-1); ok=[]
    ok.append(rect_well(m,mask,P,N,UV,CH,'lead',sh.TIP_X-lay.L_DOOR1,2.69,.386,.576,.093,.030,uvf))
    ok.append(rect_well(m,mask,P,N,UV,CH,'lead',sh.TIP_X-lay.L_CREW,2.51,.266,.596,.093,.030,uvf))
    ok.append(pane_well(m,mask,d,T,P,N,UV,f_screen,(4.5,0.),True,.035))
    ok.append(pane_well(m,mask,d,T,P,N,UV,f_pane,(5.2,.20*KT),False,.035))
    if not all(ok): print('front wells',ok)

def shell(m,g,kind,c):
    strip=lay.strip_of(kind); lead=strip=='lead'; sk='lead' if lead else 'mid'; far=c['det']<1; allx=[]
    def cutmask(xs,T,jc): return np.ones((len(xs)-1,T.shape[1]-1),bool)
    def addcuts(xs):
        if not c['cut']: return xs
        cuts=[b+s*sh.BAY for b in BOG for s in(1,-1) if xs.min()+1e-4<b+s*sh.BAY<xs.max()-1e-4]
        return np.unique(np.round(np.concatenate([xs,cuts]),5))[::-1]
    if far:
        if lead: xs=np.concatenate([sh.TIP_X-front_d(c),[-sh.END_X]])
        else: xs=np.array([sh.END_X,-sh.END_X])
        T,jl,jc=tmat(xs,lead,c); p=sh.surf(sk,xs,T); n=sh.normals(sk,xs,T); uu=sh.x_to_u(sk,xs)
        if lead: n[0]=[1,0,0]
        uv=np.array([[at.far_uv('tail' if kind=='tail' else strip,a,b) for b in T[i]] for i,a in enumerate(uu)]); m.grid(p,n,uv); allx.append(xs)
    else:
        for xa,xb,mod,c0,sc in lay.spans(strip):
            if mod=='front':
                d=front_d(c); xs=sh.TIP_X-d; T,jl,jc=tmat(xs,True,c); p=sh.surf(sk,xs,T); n=sh.normals(sk,xs,T); n[0]=[1,0,0]
                aa=sh.arc_of_d(d)/sh.arc_of_d(at.D_FRONT); uv=np.array([[at.front_uv(a,b) for b in T[i]] for i,a in enumerate(aa)])
                mask=cutmask(xs,T,jc)
                if jl is not None:
                    inl=(d>=sh.LAMP['d0']-1e-6)&(d<=sh.LAMP['d1']+1e-6); mask[inl[:-1]&inl[1:],jl]=False
                    lamp(m,g,kind,c,xs[inl],T[inl,jl],T[inl,jl+1])
                if c['det']>=3: front_wells(m,mask,xs,d,T,p,n,uv)
                m.grid(p,n,uv,mask)
            else:
                xs=addcuts(np.array([xa,xb])); deep=c['det']>=3
                wl=[w for w in lay.windows(strip) if xb<w<xa] if deep and mod.startswith('win') else []
                if len(wl)==2: xs=np.unique(np.round(np.append(xs,(wl[0]+wl[1])/2),5))[::-1]     # one station between the two windows of a module
                T,jl,jc=tmat(xs,lead,c); TV=vmap(xs,T) if lead else T
                uv=np.array([[at.mod_uv(mod,c0+(xa-x)*sc,b) for b in TV[i]] for i,x in enumerate(xs)])
                P=sh.surf(sk,xs,T); N=sh.normals(sk,xs,T); mask=cutmask(xs,T,jc)
                if deep:
                    CH=np.stack([np.broadcast_to(xs[:,None],T.shape),P[...,2]],-1)
                    uvf=lambda x,t: at.mod_uv(mod,c0+(xa-x)*sc,float(vmap(np.array([x]),np.array([[t]]))[0,0]) if lead else t)
                    for w in wl: rect_well(m,mask,P,N,uv,CH,sk,w,lay.WIN_Z,lay.WIN_W[strip]-.030,lay.WIN_H-.030,.100,.040,uvf)
                    if mod=='door': rect_well(m,mask,P,N,uv,CH,sk,(xa+xb)/2,2.69,.386,.576,.093,.030,uvf)
                m.grid(P,N,uv,mask)
            allx.append(xs)
    xs=np.unique(np.round(np.concatenate(allx),5))[::-1]; e=sh.surf(sk,xs,np.array([1.]))[:,0]; xm=(xs[:-1]+xs[1:])/2
    if c['det']>=0:                       # belly: flat, raised over the bogies
        for i in range(len(xs)-1):
            if c['cut'] and min(abs(xm[i]-b) for b in BOG)<sh.BAY: continue
            a,b=e[i],e[i+1]; a0,b0=a*[1,0,1],b*[1,0,1]
            bt='grey' if lead and xm[i]>sh.TIP_X-2.6 else 'black'                                         # the chin is closed by the silver skirt
            if np.allclose(a,a0): m.add([a,b,b0],[[0,0,-1]]*3,[at.tile_uv(bt,.5,.5)]*3,[[0,1,2]])
            else: m.quad([a,b,b0,a0],bt,(0,0,-1),uvs=((.5,.5),)*4)
    if c['cut']:                          # open bogie bay: dark inner walls and ceiling, the covers stay closed outside
        zc=.86
        for b in BOG:
            k=np.where(np.abs(xs-b)<=sh.BAY+1e-6)[0]; ee=e[k]; inn=ee-[0,.012,0]; up=inn.copy(); up[:,2]=zc; ce=up*[1,0,1]
            nn=np.tile([0,-1,0.],(2,len(k),1)); uvb=np.tile(at.tile_uv('black',.5,.5),(2,len(k),1))
            m.grid(np.stack([inn,up]),nn,uvb); m.grid(np.stack([up,ce]),np.tile([0,0,-1.],(2,len(k),1)),uvb)
            for j,sg in((0,-1),(-1,1)): m.quad([inn[j],up[j],ce[j],inn[j]*[1,0,1]],'black',(sg,0,0))
    # outer gangway hood (cream rubber blocks) and end wall
    for sg in([-1] if lead else [1,-1]):
        x=sg*sh.END_X; T,_,_=tmat(np.array([x]),lead,dict(c,lamp=None,cut=0)); te=T[0]
        o=sh.surf(sk,[x],te)[0]; no=sh.normals(sk,[x],te)[0]; no[:,0]=0; no/=np.maximum(np.linalg.norm(no,axis=1,keepdims=True),1e-9)
        k=o-no*(.035 if c['det']>=1 else 0); xe=sg*12.5; vv=te
        lo=np.stack([k*[0,1,1]+[x,0,0],k*[0,1,1]+[xe,0,0]],0)
        m.grid(lo,np.stack([no,no]),np.array([[at.tile_uv('hood',a,b) for b in vv] for a in(0,1)]))
        if c['det']>=1: m.grid(np.stack([o,lo[0]]),np.tile([sg,0,0.],(2,len(te),1)),np.tile(at.tile_uv('rubber',.5,.5),(2,len(te),1)))
        cp=np.vstack([lo[1],[[xe,0,lo[1][-1,2]]]])
        m.add(cp,np.tile([sg,0,0.],(len(cp),1)),np.tile(at.tile_uv('black',.5,.5),(len(cp),1)),[[len(cp)-1,j,j+1] for j in range(len(cp)-2)])

def lamp(m,g,kind,c,xs,tu,tl):
    """lamp cavity behind the opening, two projector units and the clear cover"""
    nv=c['lamp'][1]; v=np.linspace(0,1,nv+1); T=tu[:,None]+(tl-tu)[:,None]*v[None]
    P=sh.surf('lead',xs,T); N=sh.normals('lead',xs,T); d=sh.TIP_X-xs; f=(d-sh.LAMP['d0'])/(sh.LAMP['d1']-sh.LAMP['d0'])
    bump=np.sqrt(np.clip(4*v*(1-v),0,1))[None]*np.clip(np.minimum(f/.10,(1-f)/.10),0,1)[:,None]**.6
    Q=P-N*(.135*bump)[...,None]
    uv=np.array([[at.tile_uv('lampin',a,b) for b in v] for a in np.clip(f,0,1)]); m.patch(Q,'lampin',flip=-1,uv=uv)
    g.grid(P+N*.0015,N,np.zeros(P.shape[:2]+(2,)))
    tile='led_w' if kind=='lead' else 'led_r'; seg=14 if c['det']>=3 else 8
    for ff,r in((.57,.062),(.76,.062)):
        i=int(np.argmin(abs(f-ff))); j=nv//2; p0=.5*(P[i,j]+P[i,j+1]) if nv%2 else P[i,j]; n0=N[i,j]
        ax=np.array([.82,.18,.10])+.35*n0; ax/=np.linalg.norm(ax); cap=p0-n0*.058
        m.tube(cap-ax*.10,cap,r,'metal',seg,'b',capt=tile); m.tube(cap-ax*.012,cap+ax*.030,r+.010,'metal',seg,r2=r+.016)

SERVICE='n'                    # destination display: n Nozomi, h Hikari, k Kodama
def decal(m,kind,tile,xc,zc,w,h,side,nx=1,nz=1,off=.002):
    if tile=='dest': tile='dest_'+SERVICE
    sk='lead' if lay.strip_of(kind)=='lead' else 'mid'; P=[];N=[];U=[]
    for i in range(nz+1):
        for j in range(nx+1):
            a=j/nx; b=i/nz; x=xc+side*(w/2-a*w); p,n=sh.side(sk,x,zc+h/2-b*h); p=p+n*off
            P.append(p*[1,side,1]); N.append(n*[1,side,1]); U.append(at.tile_uv(tile,a,b))
    sp=(nz+1,nx+1); m.grid(np.array(P).reshape(sp+(3,)),np.array(N).reshape(sp+(3,)),np.array(U).reshape(sp+(2,)))

def blister(m,kind,xc,ns,nr):
    """oval cover of the yaw damper bracket on the body side above each bogie (it straddles the white / silver boundary)"""
    sk='lead' if lay.strip_of(kind)=='lead' else 'mid'; a=np.linspace(-1,1,ns+1); b=np.linspace(-1,1,nr+1); P=np.zeros((ns+1,nr+1,3))
    for i,u in enumerate(a):
        for j,v in enumerate(b):
            uu=u*np.sqrt(max(1-v*v/2,0)); vv=v*np.sqrt(max(1-u*u/2,0)); p,n=sh.side(sk,xc+.27*uu,.83-.105*vv)       # square -> disc
            P[i,j]=p+n*(.05*max(1-uu*uu-vv*vv,0)**.6+.001)
    m.patch(P,'white',flip=-1)

SK=['mid']
def bogie_half(m,x0,c):
    s=c['wh']; d=c['det']; r=sh.WHEEL_R
    for dx in(1.25,-1.25):
        x=x0+dx
        m.tube((x,.705,r),(x,.815,r),r,'tread',s,True,capt='wheel')
        if d>=2: m.tube((x,.672,r),(x,.705,r),r+.028,'tread',s,True,capt='wheel')
        if d>=3:
            m.tube((x,.815,r),(x,.842,r),.335,'metal',s,'b',capt='wheel',r2=.325); m.tube((x,.0,r),(x,.66,r),.092,'dark',10)
            m.tube((x,.842,r),(x,1.0,r),.085,'dark',10)
        if d>=2:
            m.box((x-.19,1.0,.25),(x+.19,1.31,.61),'dark'); m.tube((x,1.31,r),(x,1.36,r),.125,'frame',12 if d>=3 else 8,'b',capt='axlebox')
        if d>=3:
            for q in(-.13,.13): m.tube((x+q,1.16,.60),(x+q,1.16,.80),.085,'spring',10)
            m.box((x-.30,.86,.52),(x-.20,.98,.30),'dark'); m.box((x+.20,.86,.52),(x+.30,.98,.30),'dark')
    if d>=1:
        m.box((x0-1.66,1.05,.60),(x0+1.66,1.30,.78),'frame',taper=.14)
        m.box((x0-.60,1.03,.40),(x0+.60,1.28,.60),'frame',taper=-.2)
    if d>=2:
        m.box((x0-.62,.0,.30),(x0+.62,.62,.66),'dark',skip='-y')
        m.tube((x0,1.16,.78),(x0,1.16,.98),.27,'spring',14 if d>=3 else 8,'b')
    if d>=3:
        yd=min(1.43,min(sh.side(SK[0],x0+q,.72)[0][1] for q in(-.72,1.0))-.085)                           # keep the yaw damper behind the skirt
        m.tube((x0-.20,yd,.72),(x0+1.0,yd,.72),.042,'damper',8,True); m.tube((x0-.72,yd,.72),(x0-.20,yd,.72),.062,'dark',10,True)
        m.box((x0-.82,yd-.09,.64),(x0-.70,yd+.04,.80),'frame'); m.box((x0+.98,yd-.09,.64),(x0+1.10,yd+.04,.80),'frame')
        m.box((x0-.30,1.30,.44),(x0+.30,1.37,.58),'metal')
        m.tube((x0-.9,.55,.50),(x0+.9,.55,.50),.05,'dark',6)

def fairing(m,x0,x1,w,h,ns,nr,z0,sharp=.35,tile='roofgrey',py=.7,pz=.7):
    s=np.linspace(0,1,ns+1); r=np.linspace(0,np.pi/2,nr+1)
    e=np.minimum(1,np.minimum(s,1-s)/sharp); e=np.sin(e*np.pi/2)**1.3
    P=np.zeros((ns+1,nr+1,3)); P[...,0]=(x0+(x1-x0)*s)[:,None]; P[...,1]=w*np.sin(r)**py*(.35+.65*e[:,None]); P[...,2]=z0+h*e[:,None]*np.cos(r)**pz
    du=np.gradient(P,axis=0); dv=np.gradient(P,axis=1); n=np.cross(du,dv); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
    n*=np.where((n*np.array([0,1,1])).sum(-1,keepdims=True)<0,-1,1); n[:,0,1]=0
    n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9); n[np.linalg.norm(n,axis=-1)<.5]=[0,0,1]
    m.grid(P,n,np.array([[at.tile_uv(tile,a,b/(np.pi/2)) for b in r] for a in s]))

def panto_walls(m,c):
    """noise barrier walls either side of the pantograph (mirrored later)"""
    d=c['det']; ns={3:28,2:16,1:8,0:4,-1:2}[d]; xp=lay.PANTO_X; L0,L1,H=4.3,1.5,.78
    s=np.linspace(-1,1,ns+1) if ns>4 else (np.array([-1,-L1/L0,L1/L0,1.]) if ns==4 else np.array([-1,0,1.])); x=xp+s*L0/2
    a=np.clip((1-np.abs(s))/(1-L1/L0),0,1); hgt=H*(a*a*(3-2*a))**.8 if ns>4 else H*a
    yb=1.24
    zb=np.full(len(x),3.43); th0,th1=.075,.03
    for sg,tile in((1,'wall'),(-1,'wall')):
        bot=np.stack([x,0*x+yb+sg*th0,zb],-1); top=np.stack([x,yb-.09*hgt/H+sg*th1,zb+.05+hgt],-1)
        uv=np.array([[at.tile_uv('wall',(si+1)/2,1-j*(.05+z)/(H+.05)) for si,z in zip(s,hgt)] for j in(0,1)])
        m.grid(np.stack([bot,top]),np.tile([0,sg*.99,.12],(2,len(x),1)),uv)
    if d>=1:
        t0=np.stack([x,yb-.09*hgt/H+th1,zb+.05+hgt],-1); t1=t0-[0,2*th1,0]
        m.grid(np.stack([t0,t1]),np.tile([0,0,1.],(2,len(x),1)),np.tile(at.tile_uv('wall',.5,.03),(2,len(x),1)))

def roofgear(m,kind,c):
    d=c['det']
    if kind in('std','panto','green') and d>=1:      # cover of the roof cable joint
        fairing(m,11.7,10.0,.34,.11,{3:12,2:8,1:4}[d],{3:6,2:4,1:2}[d],3.585)
    if kind=='panto':
        panto_walls(m,c); xp=lay.PANTO_X
        if d>=0:   # insulator cover: long box with a non-slip top
            fairing(m,xp+.75,xp+4.6,.50,.40,{3:20,2:12,1:6,0:3}[d],{3:8,2:5,1:3,0:2}[d],3.58,sharp=.16,tile='cover',py=.38,pz=.42)
        if d>=1: fairing(m,xp-.75,xp+.85,.33,.30,{3:14,2:8,1:4}[d],{3:7,2:4,1:2}[d],3.58,sharp=.5,tile='frame')

def panto_arm(m,c):
    d=c['det']; s={3:10,2:6,1:4}.get(d)
    if not s: return
    x=lay.PANTO_X; zb=3.86; knee=np.array([x-.92,0,4.36]); head=np.array([x+.18,0,4.93])
    m.tube((x+.32,0,zb-.04),knee,.058,'frame',s,False,r2=.046); m.tube(knee,head,.040,'frame',s,False,r2=.032)
    if d>=2:
        m.tube(knee-[0,.09,0],knee+[0,.09,0],.062,'frame',s,True)
        m.tube((x+.20,.10,zb),(knee[0]+.10,.10,knee[2]-.10),.016,'metal',5); m.tube((x+.32,-.10,zb-.02),(x-.30,-.10,zb+.30),.03,'dark',6,True)
        for q in(1,-1):                                # cable head insulators beside the base
            m.tube((x+.95,q*.30,3.74),(x+.95,q*.30,4.06),.075,'insul',s+2,'b',vr=(0,1)); m.tube((x+.95,q*.30,4.06),(x+.95,q*.30,4.10),.035,'metal',6,True)
        m.tube((x+.95,-.30,4.08),(x+.95,.30,4.08),.02,'copper',5)
    # collector head: two strips on a frame, horns curving down at both ends
    hw=.52
    if d>=2:
        m.box((head[0]-.13,-hw,4.925),(head[0]+.13,hw,4.955),'frame')
        for dx in(-.10,.10): m.box((head[0]+dx-.028,-hw,4.955),(head[0]+dx+.028,hw,4.99),'copper')
        m.tube(head-[0,.16,0],head+[0,.16,0],.045,'frame',s,True)
        n=5 if d>=3 else 3
        for q in(1,-1):
            a=np.linspace(0,1,n+1); pts=[(head[0],q*(hw+.42*k),4.955-.24*k**2.2) for k in a]
            for (p0,p1),k in zip(zip(pts[:-1],pts[1:]),a): m.tube(p0,p1,.022,'horn',6,False,vr=(k,k+1/n))
            m.tube(pts[-1],(pts[-1][0],pts[-1][1]+q*.01,pts[-1][2]-.005),.022,'horn',6,True)
    else:
        m.quad([(head[0]-.13,-.9,4.96),(head[0]+.13,-.9,4.96),(head[0]+.13,.9,4.96),(head[0]-.13,.9,4.96)],'copper',(0,0,1))

def nose_extras(m,c):
    d=c['det']
    if d>=2:      # one long wiper: pivot at the foot of the screen just left of centre, blade parked upright on the right half
        def H(dd,y):
            p,n=sh.hit('lead',sh.TIP_X-dd,abs(y)); sg=1 if y>=0 else -1; return p*[1,sg,1],n*[1,sg,1]
        a,na=H(3.99,.07); e,ne=H(4.50,-.25)
        m.tube(a+na*.010,a+na*.055,.030,'black',8,True)
        for o in(0,.035): m.tube(a+na*.045+[o,0,0],e+ne*.05+[o,0,0],.009,'black',5)
        m.box(e+ne*.03-[.05,.03,.012],e+ne*.03+[.05,.03,.012],'black')
        bl=[(lambda q:q[0]+q[1]*.024)(H(dd,-.31+.05*(dd-4.2)/.7)) for dd in np.linspace(4.17,4.88,5 if d>=3 else 3)]
        m.path(bl,.013,'black',5)
    if d>=2:
        for dd,h in((11.2,.17),(12.6,.11)):    # antenna blades on the centre line
            x=sh.TIP_X-dd; z=float(sh.Z_TOP(dd)); m.box((x-.16,-.012,z-.03),(x+.10,.012,z+h),'white',taper=.04)

def car(kind,lv,num=True):
    lay.variant(kind); c=L[lv]; m=M(); g=M(); shell(m,g,kind,c); strip=lay.strip_of(kind); lead=strip=='lead'; d=c['det']
    if c['wh']:
        SK[0]='lead' if lead else 'mid'
        for b in BOG: bogie_half(m,b,c)
    if d>=1:
        for b in BOG: blister(m,kind,b-.4*np.sign(b),*({3:(10,6),2:(6,4),1:(4,2)}[d]))
    roofgear(m,kind,c); m.mirror_y(0); g.mirror_y(0)
    if kind=='panto': panto_arm(m,c)
    if lead: nose_extras(m,c)
    if d>=1:
        for tile,x,z,w,h in lay.decals(kind):
            if (d==1 and tile in('nosmoke','jr','seat')) or (not num and tile.startswith('num_')): continue
            for side in(1,-1): decal(m,kind,tile,x,z,w,h,side,nx=4 if tile=='logo' else 1,nz=3 if tile=='logo' else 1,off={3:.002,2:.004,1:.008}[d])
        for x in lay.LOUVRES[strip]:
            for side in(1,-1): decal(m,kind,'louvre',x,.70,1.0,.20,side,off={3:.002,2:.004,1:.008}[d])
    return m.done(),g.done()

def numbers(kind,lv,n):
    """car number plates of one car of the train as a mesh of their own, so that equal cars can share one body mesh"""
    d=L[lv]['det']; m=M()
    if d>=1:
        for tile,x,z,w,h in lay.decals(kind):
            if tile.startswith('num_'):
                for side in(1,-1): decal(m,kind,'num_%d'%n,x,z,w,h,side,off={3:.002,2:.004,1:.008}[d])
    return m.done()

CONSIST=['lead','std','std','std','panto','std','std','green','green','green','std','panto','std','std','std','tail']   # cars 1..16
CAR_PITCH=25.0
TABLE=[(150,0),(300,1),(2500,9),(5000,14),(30000,34),(60000,49)]   # MSFS 2024 SDK, "High"
def sdk_min(v):
    if v<=150: return 0
    a=np.array(TABLE[1:],float)
    if v<=300: return (v-150)/150
    return float(np.exp(np.interp(np.log(v),np.log(a[:,0]),np.log(a[:,1]))))

NAMES={'lead':'N700S_EndCar_Head','tail':'N700S_EndCar_Tail','std':'N700S_MidCar_Standard','panto':'N700S_MidCar_Pantograph','green':'N700S_MidCar_Green'}
WANT=[45,23,9,2.5,0]
def gltf(path,name,meshes,far,train=None):
    """one car (meshes = body, lamp glass) or, with train = [(node name, [meshes], offset, turned)], a whole train"""
    groups=[(name,meshes,0.,False)] if train is None else train; gm=[]
    blobs=[];bv=[];acc=[];prims=[];off=0
    def view(b,target):
        nonlocal off
        bv.append(dict(buffer=0,byteOffset=off,byteLength=len(b),target=target)); pad=(-len(b))%4; blobs.append(b+b'\0'*pad); off+=len(b)+pad; return len(bv)-1
    for gn,ml,_,_ in groups:
      key=id(ml)
      if any(k==key for k,_ in gm): continue
      prims=[]; gm.append((key,dict(name=gn if train is None else 'mesh_%d'%len(gm),primitives=prims)))
      for mi,me in enumerate(ml):
        if me is None: continue
        p,n,uv,i=me; P=p[:,[1,2,0]].astype('<f4'); N=n[:,[1,2,0]]; N=(N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)).astype('<f4'); U=uv.astype('<f4')
        I=i.reshape(-1).astype('<u2'); assert len(P)<65536
        a0=len(acc)
        acc.append(dict(bufferView=view(P.tobytes(),34962),componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()))
        acc.append(dict(bufferView=view(N.tobytes(),34962),componentType=5126,count=len(N),type='VEC3'))
        acc.append(dict(bufferView=view(U.tobytes(),34962),componentType=5126,count=len(U),type='VEC2'))
        acc.append(dict(bufferView=view(I.tobytes(),34963),componentType=5123,count=len(I),type='SCALAR'))
        prims.append(dict(attributes=dict(POSITION=a0,NORMAL=a0+1,TEXCOORD_0=a0+2),indices=a0+3,material=mi))
    open(path+'.bin','wb').write(b''.join(blobs))
    tex=['N700S_ALBD.png','N700S_COMP.png','N700S_EMIS.png']+([] if far else ['N700S_NORM.png'])
    mat=dict(name='N700S_Body'+('_Far' if far else ''),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)),
             occlusionTexture=dict(index=1),emissiveTexture=dict(index=2),emissiveFactor=[1,1,1],
             extensions={'ASOBO_material_day_night_switch':{'enabled':True}})
    if not far: mat['normalTexture']=dict(index=3)
    mats=[mat]
    if any(len(ml)>1 and ml[1] is not None for _,ml,_,_ in groups):
        mats.append(dict(name='N700S_LampGlass',alphaMode='BLEND',doubleSided=False,
                         pbrMetallicRoughness=dict(baseColorFactor=[.80,.86,.90,.16],metallicFactor=0,roughnessFactor=.04)))
    ix={k:i for i,(k,_) in enumerate(gm)}
    if train is None: nodes=[dict(name=name,mesh=0)]
    else:
        nodes=[dict(name=name,children=list(range(1,len(groups)+1)))]
        for gn,ml,off_,turned in groups:
            nd=dict(name=gn,mesh=ix[id(ml)],translation=[0.,0.,float(off_)])
            if turned: nd['rotation']=[0.,1.,0.,0.]
            nodes.append(nd)
    g=dict(asset=dict(version='2.0',generator='N700S procedural builder',extensions={'ASOBO_normal_map_convention':{'tangent_space_convention':'DirectX'}}),
      extensionsUsed=['ASOBO_normal_map_convention','ASOBO_material_day_night_switch'],scene=0,scenes=[dict(nodes=[0])],nodes=nodes,
      meshes=[q for _,q in gm],materials=mats,
      textures=[dict(source=k) for k in range(len(tex))],images=[dict(uri=t) for t in tex],
      buffers=[dict(uri=os.path.basename(path)+'.bin',byteLength=off)],bufferViews=bv,accessors=acc)
    json.dump(g,open(path+'.gltf','w'),indent=1)

def write_xml(OUT,nm,ll):
    gid=str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s-msfs2024/'+nm))
    with open(os.path.join(OUT,nm+'.xml'),'w') as h:
        h.write(f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.0" guid="{{{gid}}}">\n    <LODS>\n'+''.join(f'        <LOD modelFile="{a}.gltf" minSize="{b:g}"/>\n' for a,b in ll)+'    </LODS>\n</ModelInfo>\n')

if __name__=='__main__':
    OUT=sys.argv[1]; rep=[]; only=sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3] else None; lods=[int(q) for q in sys.argv[4].split(',')] if len(sys.argv)>4 else range(5)
    os.makedirs(OUT,exist_ok=True)
    for kind,nm in NAMES.items():
        if only and kind not in only: continue
        ll=[]
        for lv in lods:
            me=car(kind,lv); f=f'{nm}_LOD{lv:02d}'; gltf(os.path.join(OUT,f),f,me,lv>=3)
            v=sum(len(q[0]) for q in me if q is not None); tr=sum(len(q[3]) for q in me if q is not None)
            need=sdk_min(v); ms=0 if lv==4 else max(WANT[lv],np.ceil(need*2)/2,1)
            ll.append((f,ms)); rep.append(dict(model=nm,lod=lv,vertices=v,triangles=tr,minSize=float(ms),sdkHigh=round(need,1)))
        if len(ll)==5: write_xml(OUT,nm,ll)
    if not only or 'train' in only:                      # the complete 16 car train: equal cars share one mesh, only the number plates differ
        nm='N700S_Train16'; ll=[]; x0=CAR_PITCH*(len(CONSIST)-1)/2
        for lv in lods:
            body={k:list(car(k,lv,num=False)) for k in NAMES}; tr=[]; v=t=0
            for n,k in enumerate(CONSIST,1):
                tr.append((f'Car{n:02d}_{NAMES[k][6:]}',body[k],x0-CAR_PITCH*(n-1),k=='tail'))
                v+=sum(len(q[0]) for q in body[k] if q is not None); t+=sum(len(q[3]) for q in body[k] if q is not None)
                nb=numbers(k,lv,n)
                if nb is not None: tr.append((f'Car{n:02d}_Number',[nb],x0-CAR_PITCH*(n-1),k=='tail')); v+=len(nb[0]); t+=len(nb[3])
            f=f'{nm}_LOD{lv:02d}'; gltf(os.path.join(OUT,f),nm,None,lv>=3,train=tr)
            ms=0 if lv==4 else max([100,50,20,5,0][lv],np.ceil(sdk_min(v)*2)/2)
            ll.append((f,ms)); rep.append(dict(model=nm,lod=lv,vertices=v,triangles=t,minSize=float(ms),sdkHigh=round(sdk_min(v),1)))
        if len(ll)==5: write_xml(OUT,nm,ll)
    json.dump(rep,open(sys.argv[2],'w'),indent=1)
    for r in rep: print(r)
