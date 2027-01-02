"""Line, tunnel and station models with LODs. Axes while building: x along the line, y left, z up, rail top = 0. usage: imodels.py OUT"""
import sys,os,re,json,uuid,numpy as np
sys.path.insert(0,'../src'); OUT=sys.argv[1]
import build as B, iatlas as at
B.at=at; M=B.M; from line_names import NAMES,SECOND
from ipaint_b import atlas_b
HALF=2.15; EDGE=1.80; PH=1.25; GR=[0,3,6,9,12,15,18]
def rib(m,A,Bp,tile,hint,vr=(0,1),ur=(0,1)):
    """surface between two poly-lines; every segment gets the whole tile width"""
    A,Bp=np.asarray(A,float),np.asarray(Bp,float); h=np.asarray(hint,float)
    for a0,a1,b0,b1 in zip(A[:-1],A[1:],Bp[:-1],Bp[1:]):
        nn=np.cross(a1-a0,b0-a0)
        if np.linalg.norm(nn)<1e-6: nn=np.cross(a1-b0,b1-b0)
        nn/=np.linalg.norm(nn); nn=nn if nn@h>0 else -nn
        m.add([a0,a1,b1,b0],[nn]*4,[at.tile_uv(tile,ur[0],vr[0]),at.tile_uv(tile,ur[1],vr[0]),at.tile_uv(tile,ur[1],vr[1]),at.tile_uv(tile,ur[0],vr[1])],[[0,1,2],[0,2,3]])
def ln(xs,y,z): xs=np.asarray(xs,float); return np.stack([xs,np.broadcast_to(np.asarray(y,float),xs.shape),np.broadcast_to(np.asarray(z,float),xs.shape)],-1)
def strip(m,xs,y0,z0,y1,z1,tile,hint,vr=(0,1)): rib(m,ln(xs,y0,z0),ln(xs,y1,z1),tile,hint,vr)
def nx(L,d,s=6.25): return max(1,int(round(L/s))) if d>=2 else max(1,int(round(L/25))) if d==1 else 1
def track(m,x0,x1,y,d,z=-.20):
    """y: constant or function of x"""
    f=y if callable(y) else (lambda x:0*x+y); xs=np.linspace(x0,x1,nx(x1-x0,d)+1); c=f(xs); strip(m,xs,c-2.15,z,c+2.15,z,'track',(0,0,1))
    if d>=3:
        for q in(-.7525,.7525):
            strip(m,xs,c+q-.035,0,c+q+.035,0,'rail',(0,0,1)); strip(m,xs,c+q-.035,z,c+q-.035,0,'rail',(0,-1,0)); strip(m,xs,c+q+.035,z,c+q+.035,0,'rail',(0,1,0))
def wires(m,x0,x1,ys,d):
    if d<3: return
    xs=np.linspace(x0,x1,5); 
    for y in ys:
        zm=6.0+.55*((2*(xs-x0)/(x1-x0)-1)**2)
        for sg in(1,-1): strip(m,xs,y,5.02,y,5.05,'black',(0,sg,0)); strip(m,xs,y,zm,y,zm+.03,'black',(0,sg,0))
def gantry(m,x,d,w=5.35,ys=(HALF,-HALF)):
    if d<2: return
    for q in(w,-w): m.box((x-.14,q-.14,-.3),(x+.14,q+.14,7.3),'metal',skip='-z')
    m.box((x-.12,-w,6.75),(x+.12,w,7.05),'metal',skip='+y-y')
    for y in ys: m.box((x-.05,y-.05,5.1),(x+.05,y+.05,6.75),'metal',skip='+z-z')
def viaduct(L,d):
    m=M(); a,b=-L/2-.06,L/2+.06; xs=np.linspace(a,b,nx(L,d,12.5)+1)
    for y in(HALF,-HALF): track(m,a,b,y,d)
    for s in(1,-1):
        o=(0,s,0); i=(0,-s,0); u=(0,0,1)
        strip(m,xs,s*4.3,-.2,s*5.5,-.2,'conc',u); strip(m,xs,s*5.5,1.0,s*5.5,-.2,'wall',i,(0,.5)); strip(m,xs,s*5.5,1.0,s*5.72,1.0,'conc',u,(0,.05)); strip(m,xs,s*5.72,1.0,s*5.72,-1.0,'wall',o)
        if d>=1: strip(m,xs,s*5.72,-1.0,s*3.5,-1.25,'conc',(0,0,-1),(.4,.6)); strip(m,xs,s*3.5,-1.25,s*3.5,-2.5,'conc',o,(0,.25))
    strip(m,xs,-3.5 if d>=1 else -5.72,-2.5 if d>=1 else -1.0,3.5 if d>=1 else 5.72,-2.5 if d>=1 else -1.0,'conc',(0,0,-1),(.3,.8))
    for x in np.arange(-L/2+6.25,L/2,12.5):
        if d>=2:
            for y in(2.7,-2.7): m.box((x-.5,y-.5,-15),(x+.5,y+.5,-2.5),'conc',skip='+z-z'); m.box((x-.5,y-.5,-28),(x+.5,y+.5,-15),'conc',skip='+z-z')
            if d>=3: m.box((x-.35,-2.2,-8.6),(x+.35,2.2,-7.6),'conc',skip='+y-y')
        else: m.box((x-.45,-3.1,-28),(x+.45,3.1,-1.0),'conc',skip='+z-z')
    wires(m,a,b,(HALF,-HALF),d); gantry(m,0,d); return m
def noise(L,d,y0,z0,z1):
    """noise barrier on both sides: straight panels between steel posts, as the measuring reports of the city of Tokyo describe them (1.2 to 2.5 m). It stands on the parapet of the viaduct or beside the bank"""
    m=M(); a,b=-L/2-.03,L/2+.03; xs=np.linspace(a,b,nx(L,d,12.5)+1)
    for s in(1,-1):
        strip(m,xs,s*y0,z1,s*y0,z0,'conc',(0,-s,0),(.1,.3)); strip(m,xs,s*(y0+.1),z1,s*(y0+.1),z0,'conc',(0,s,0),(.1,.3)); strip(m,xs,s*y0,z1,s*(y0+.1),z1,'metal',(0,0,1))
        if d>=2:
            for x in np.arange(-L/2+1.25,L/2,2.5 if d>=3 else 5.): m.box((x-.05,min(s*(y0-.09),s*(y0+.17)),z0),(x+.05,max(s*(y0-.09),s*(y0+.17)),z1+.04),'metal',skip='-z')
    return m
def bridge(L,d):
    """river bridge: the deck of the viaduct on two deep steel girders, one wall-like pier per 50 m"""
    m=M(); a,b=-L/2-.06,L/2+.06; xs=np.linspace(a,b,nx(L,d,12.5)+1); zb=-4.3
    for y in(HALF,-HALF): track(m,a,b,y,d)
    for s in(1,-1):
        o=(0,s,0); i=(0,-s,0); u=(0,0,1)
        strip(m,xs,s*4.3,-.2,s*5.5,-.2,'conc',u); strip(m,xs,s*5.5,1.0,s*5.5,-.2,'wall',i,(0,.5)); strip(m,xs,s*5.5,1.0,s*5.72,1.0,'conc',u,(0,.05)); strip(m,xs,s*5.72,1.0,s*5.72,-1.0,'wall',o)
        strip(m,xs,s*5.72,-1.0,s*3.6,-1.2,'conc',(0,0,-1),(.4,.6)); strip(m,xs,s*3.6,-1.2,s*3.6,zb,'metal',o)
        if d>=2:
            strip(m,xs,s*3.6,zb+.05,s*3.9,zb+.05,'metal',u); strip(m,xs,s*3.9,zb+.05,s*3.9,zb,'metal',o)                      # lower flange
            for x in np.arange(-L/2+1.25,L/2,2.5): m.box((x-.03,min(s*3.6,s*3.82),zb+.05),(x+.03,max(s*3.6,s*3.82),-1.2),'metal',skip='+z-z')
    e=3.9 if d>=2 else 3.6; strip(m,xs,-e,zb,e,zb,'metal',(0,0,-1))
    if L>=50:
        n={3:8,2:5,1:3,0:1}[d]; t=np.linspace(0,np.pi/2,n+1); P=[(1.3*np.cos(x),2.9+1.3*np.sin(x)) for x in t[::-1]] if d else [(1.3,4.2)]
        ring=[(x,y) for x,y in P]; ring=ring+[(x,-y) for x,y in P[::-1]]; ring=ring+[(-x,-y) for x,y in P]+[(-x,y) for x,y in P[::-1]] if d else [(1.3,4.2),(1.3,-4.2),(-1.3,-4.2),(-1.3,4.2)]
        R=[ring[0]]
        for q in ring[1:]+ring[:1]:
            if np.hypot(q[0]-R[-1][0],q[1]-R[-1][1])>1e-6: R.append(q)
        for (x0,y0),(x1,y1) in zip(R[:-1],R[1:]):
            h=np.array([x0+x1,(y0+y1)*.3,0.]); nn=np.array([y1-y0,-(x1-x0),0.]); nn=nn/np.linalg.norm(nn); nn=nn if nn@h>0 else -nn
            for z0,z1 in((zb-.6,-13.),(-13.,-26.)): m.add([(x0,y0,z0),(x1,y1,z0),(x1,y1,z1),(x0,y0,z1)],[tuple(nn)]*4,[at.tile_uv('conc',p,v) for p,v in((0,.2),(.2,.2),(.2,.8),(0,.8))],[[0,1,2],[0,2,3]])
        m.box((-1.6,-4.5,zb-.6),(1.6,4.5,zb),'conc',skip='+z')
    wires(m,a,b,(HALF,-HALF),d); gantry(m,0,d); return m
FOOT,WALLZ=11.3,-4.0                                                                  # the slope ends on a retaining wall, as on the real line; low ground covers the wall
def side(m,xs,s,foot,top,d):
    """grass slope from the crown to the retaining wall and the wall itself; foot and top (wall edge) are given for every x"""
    crown=ln(xs,s*5.8,-.3); edge=ln(xs,s*np.asarray(foot),top); n=len(xs)
    A=crown; B=edge; G=np.stack([A,B]) if d<2 else np.stack([A,A+(B-A)*[1,.52,.46],B])                                  # slightly rounded slope
    V=np.zeros_like(G); du=np.gradient(G,axis=1); dv=np.gradient(G,axis=0); V=np.cross(du,dv); V/=np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1e-9); V*=np.where(V[...,2:]<0,-1,1); bad=np.linalg.norm(V,axis=-1)<.5; V[bad]=(0,s,0)
    for j in range(len(G)-1):
        for i in range(n-1): v0,v1=j/(len(G)-1),(j+1)/(len(G)-1); q=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]; m.add([G[k] for k in q],[V[k] for k in q],[at.tile_uv('grass',*c) for c in((i%2,v0*.55),((i+1)%2,v0*.55),((i+1)%2,v1*.55),(i%2,v1*.55))],[[0,1,2],[0,2,3]])
    o=(0,s,0); cap=edge+[0,s*.25,0]; rib(m,edge+[0,0,.0],cap,'conc',(0,0,1),(0,.05)); low=cap*[1,1,0]
    for z0,z1 in((None,-10.),(-10.,-18.)): rib(m,cap if z0 is None else low+[0,0,z0],low+[0,0,z1],'wall' if z0 is None else 'conc',o,(0,1) if z0 is None else (0,.6))
def endcap(m,x,e,foot,top):
    for s in(1,-1): m.add([(x,0,-.2),(x,s*5.8,-.3),(x,s*foot,top),(x,s*foot,-18),(x,0,-18)],[(e,0,0)]*5,[at.tile_uv('conc',min(1,y/12),min(1,-z/12)) for y,z in((0,-.2),(5.8,-.3),(foot,top),(foot,-12),(0,-12))],[[0,1,2],[0,2,3],[0,3,4]])
def crown(m,xs,d):
    for y in(HALF,-HALF): track(m,xs[0],xs[-1],y,d)
    for s in(1,-1): strip(m,xs,s*4.3,-.2,s*5.8,-.3,'grass',(0,0,1),(0,.12))
    wires(m,xs[0],xs[-1],(HALF,-HALF),d); gantry(m,0,d)
def embank(L,d):
    m=M(); a,b=-L/2-.06,L/2+.06; xs=np.linspace(a,b,nx(L,d,12.5)+1); crown(m,xs,d)
    for s in(1,-1): side(m,xs,s,np.full(len(xs),FOOT),WALLZ,d)
    for x,e in((a,-1),(b,1)): endcap(m,x,e,FOOT,WALLZ)
    return m
def embend(d):
    """25 m, the bank narrows towards +x until its walls stand under the edges of the viaduct"""
    m=M(); xs=np.linspace(-12.56,12.56,{3:9,2:7,1:5,0:2}[d]); k=np.clip((xs+12.5)/25,0,1); k=k*k*(3-2*k); f,t=FOOT+(6.0-FOOT)*k,WALLZ+(-.45-WALLZ)*k; crown(m,xs,d)
    for s in(1,-1): side(m,xs,s,f,t,d)
    endcap(m,xs[0],-1,f[0],t[0]); endcap(m,xs[-1],1,f[-1],t[-1])
    return m
# ---------------------------------------------------------------- earth cover of the tunnels
TOP,GROUND=11.0,-14.0
def mound(m,xs,zc,d,wy=9.7,inner=()):
    """grass flanks at 1:1.5 beside the tunnel, zc = height of their upper edge at xs"""
    xs=np.asarray(xs,float); zc=np.asarray(zc,float); r=np.array([0,.12,.3,.55,1.]) if d>=2 else np.array([0,.3,1.]) if d==1 else np.array([0,1.]); wob=np.sin(np.pi*(xs-xs[0])/(xs[-1]-xs[0]))
    for s in(1,-1):
        h=(zc-GROUND)[:,None]; Z=zc[:,None]-h*(r-.10*np.sin(np.pi*np.minimum(1,r*2.2))*(r<.45)); Y=wy+1.5*h*r+(1.3*np.sin(xs*.31+s)[:,None]*wob[:,None])*np.sin(np.pi*r); G=np.stack([np.repeat(xs[:,None],len(r),1),s*Y,Z],-1)
        N=np.cross(np.gradient(G,axis=0),np.gradient(G,axis=1)); N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9); N*=np.where(N[...,2:]<0,-1,1)
        for i in range(len(xs)-1):
            for j in range(len(r)-1): q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; m.add([G[k] for k in q],[N[k] for k in q],[at.tile_uv('grass',*c) for c in((i%2,j%2),((i+1)%2,j%2),((i+1)%2,(j+1)%2),(i%2,(j+1)%2))],[[0,1,2],[0,2,3]])
def cover(m,xs,d,wy=9.7,front=False,rise=0.):
    xs=np.asarray(xs,float); lift=(rise*(xs-xs[0])/(xs[-1]-xs[0]))[:,None]          # rise: the far end laps over the next piece
    k=np.clip((xs-xs[0])/7,0,1)[:,None] if front else np.ones((len(xs),1))
    ys=np.linspace(-wy,wy,{3:7,2:5,1:3,0:3}[d]); z=TOP+lift+1.1*k*(1-(ys/wy)**2)[None]; G=np.stack([np.repeat(xs[:,None],len(ys),1),np.repeat(ys[None],len(xs),0),z],-1)
    N=np.stack([0*ys,2.2*ys/wy**2,1+0*ys],-1); N/=np.linalg.norm(N,axis=1)[:,None]
    for i in range(len(xs)-1):
        for j in range(len(ys)-1): q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; m.add([G[k] for k in q],[N[k[1]] for k in q],[at.tile_uv('grass',*c) for c in((i%2,j%2),((i+1)%2,j%2),((i+1)%2,(j+1)%2),(i%2,(j+1)%2))],[[0,1,2],[0,2,3]])
def moundend(m,x,e,wy=9.7,rise=0.):
    y=wy+1.5*(TOP-GROUND); q=[(x,-y,GROUND),(x,-wy,TOP+rise),(x,0,TOP+1.1+rise),(x,wy,TOP+rise),(x,y,GROUND)]; m.add(q,[(0,0,1)]*5,[at.tile_uv('grass',.5+p[1]/110,.5-p[2]/60) for p in q],[[0,1,2],[0,2,3],[0,3,4]])
# ---------------------------------------------------------------- tunnels: x = 0 is the portal face, +x leads into the hill
def arch(ry,z0,rz,n,zb):
    th=np.linspace(0,np.pi,n+1); return np.vstack([[ry,zb],np.c_[ry*np.cos(th),z0+rz*np.sin(th)],[-ry,zb]])
BORE=22.
def portal(d):
    m=M(); n={3:20,2:14,1:8,0:4}[d]; I=arch(4.85,2.9,4.8,n,-.25); R=arch(5.35,2.9,5.3,n,-.25); O=arch(6.4,2.9,6.3,n,-14.); W,T=9.2,11.0
    P=lambda x,q:np.c_[np.full(len(q),x),q]
    # outer frame points: projection of the ring onto the head wall outline
    F=[]
    for y,z in R:
        dy,dz=y,z-2.9; k=min(W/abs(dy) if abs(dy)>1e-6 else 9e9,(T-2.9)/dz if dz>1e-6 else 9e9); F.append((dy*k,2.9+dz*k) if dz>=-1e-6 else (np.sign(y)*W,z))
    F=np.array(F); 
    for k in range(len(R)-1):
        if abs(abs(F[k,0])-W)<1e-6 and abs(F[k+1,1]-T)<1e-6 and abs(F[k+1,0])<W-1e-6: F[k+1,0]=np.sign(F[k+1,0])*W if k+1<len(R)//2 else F[k+1,0]
        if abs(F[k,1]-T)<1e-6 and abs(F[k,0])<W-1e-6 and abs(abs(F[k+1,0])-W)<1e-6 and F[k+1,1]<T: F[k,0]=-W
    for k in range(len(R)-1):                      # face, planar mapping
        q=np.array([(0,*R[k]),(0,*R[k+1]),(0,*F[k+1]),(0,*F[k])]); m.add(q,[(-1,0,0)]*4,[at.tile_uv('conc',(p[1]+W)/(2*W),(T-p[2])/(T+.25)) for p in q],[[0,1,2],[0,2,3]])
    e=-.35 if d>=2 else 0                         # raised ring around the opening
    if d>=2: rib(m,P(e,I),P(e,R),'white',(-1,0,0)); 
    for k in range(len(I)-1):
        c=(I[k]+I[k+1])/2-np.array([0,2.9]); nin=(0,-c[0],-c[1])
        # inside of the bore, u runs from concrete to black
        xs=[e,8,BORE] if d>=1 else [e,BORE]
        for x0,x1 in zip(xs[:-1],xs[1:]): rib(m,[(x0,*I[k]),(x1,*I[k])],[(x0,*I[k+1]),(x1,*I[k+1])],'bore',nin,ur=(max(x0,0)/BORE,x1/BORE))
        if d>=2: rib(m,[(e,*R[k]),(0,*R[k])],[(e,*R[k+1]),(0,*R[k+1])],'white',tuple(-np.array(nin)))
    m.add(np.vstack([[(BORE-.05,0,2.9)],P(BORE-.05,I)]),[(-1,0,0)]*(len(I)+1),[at.tile_uv('black',.5,.5)]*(len(I)+1),[[0,k,k+1] for k in range(1,len(I))]+[[0,len(I),1]])
    for y in(HALF,-HALF): 
        track(m,-12.1,6.5,y,min(d,3))
    rib(m,[(6.5,-4.9,-.19),(BORE,-4.9,-.19)],[(6.5,4.9,-.19),(BORE,4.9,-.19)],'bore',(0,0,1),ur=(.3,1))
    wires(m,-12,BORE,(HALF,-HALF),d)
    m.box((0,-W,T-.0),(1.4,W,T+.35),'conc',skip='-z' if d>=1 else '-z+y-y')         # coping
    for s in(1,-1): m.box((0,min(s*W,s*9.8),-14),(1.4,max(s*W,s*9.8),T+.35),'conc',skip='-z')      # closes the head wall against the earth cover
    for s in(1,-1):
        rib(m,[(0,s*W,T),(1.4,s*W,T)],[(0,s*W,-14),(1.4,s*W,-14)],'conc',(0,s,0),ur=(0,.1)); 
        rib(m,[(0,s*W,-.25),(0,s*4.85,-.25)],[(0,s*W,-14),(0,s*4.85,-14)],'conc',(-1,0,0))
        # retaining walls on both sides of the approach
        A=[(-12,s*W,1.2),(0,s*W,8.5)]; 
        for y,h in((W-.0,-s),(W+.5,s)): rib(m,[(-12,s*y,1.2),(0,s*y,8.5)],[(-12,s*y,-14),(0,s*y,-14)],'conc',(0,h,0))
        rib(m,[(-12,s*W,1.2),(0,s*W,8.5)],[(-12,s*(W+.5),1.2),(0,s*(W+.5),8.5)],'conc',(0,0,1),(0,.05))
        rib(m,[(-12,s*W,1.2),(-12,s*(W+.5),1.2)],[(-12,s*W,-14),(-12,s*(W+.5),-14)],'conc',(-1,0,0),ur=(0,.05))
        rib(m,[(-12,s*4.3,-.2),(0,s*4.3,-.2)],[(-12,s*W,-.25),(0,s*W,-.25)],'conc',(0,0,1))
    rib(m,[(-12,-W,-.2),(-12,W,-.2)],[(-12,-W,-14),(-12,W,-14)],'conc',(-1,0,0))
    rib(m,[(1.4,-W,T+.35),(1.4,W,T+.35)],[(1.4,-W,T-1.5),(1.4,W,T-1.5)],'conc',(1,0,0))
    xm=np.array({3:[-24,-20,-16,-12,-8,-4,0,1.4,8,15,BORE+3],2:[-24,-18,-12,-6,0,1.4,12,BORE+3],1:[-24,-12,0,1.4,BORE+3],0:[-24,-12,1.4,BORE+3]}[d],float); zc=np.interp(xm,[-24,-12,0,1.4,BORE+3],[-9,1.25,8.55,TOP,TOP+.7]); mound(m,xm,zc,d); cover(m,[1.4,8.4,15,BORE+3] if d>=2 else [1.4,8.4,BORE+3] if d==1 else [1.4,BORE+3],d,front=d>=1,rise=.7); moundend(m,BORE+3,1,rise=.7)
    for s in(1,-1): rib(m,[(-24,s*9.7,-9),(-12,s*9.7,1.25)],[(-24,s*9.7,-14),(-12,s*9.7,-14)],'conc',(0,-s,0))
    return m
def portal_low(d):
    """shallow tunnel below a street: box opening, 8 m to the black wall, flat roof at street level that covers the cut in the photogrammetry"""
    m=M(); Y,Hh,W,T,X,E=4.85,5.55,6.2,6.05,8.,13.
    for y in(HALF,-HALF): track(m,-12.1,5,y,min(d,3))
    rib(m,[(5,-Y,-.19),(X,-Y,-.19)],[(5,Y,-.19),(X,Y,-.19)],'bore',(0,0,1),ur=(.5,1))
    m.add([(X-.05,-Y,-.25),(X-.05,Y,-.25),(X-.05,Y,Hh),(X-.05,-Y,Hh)],[(-1,0,0)]*4,[at.tile_uv('black',.5,.5)]*4,[[0,1,2],[0,2,3]])
    rib(m,[(0,-Y,Hh),(X,-Y,Hh)],[(0,Y,Hh),(X,Y,Hh)],'bore',(0,0,-1)); rib(m,[(0,-W,T),(0,W,T)],[(0,-W,Hh),(0,W,Hh)],'conc',(-1,0,0),(0,.1))
    strip(m,[0,E],-W,T,W,T,'conc',(0,0,1)); rib(m,[(E,-W,T),(E,W,T)],[(E,-W,-3),(E,W,-3)],'conc',(1,0,0))
    for s in(1,-1):
        rib(m,[(0,s*Y,Hh),(X,s*Y,Hh)],[(0,s*Y,-.25),(X,s*Y,-.25)],'bore',(0,-s,0)); rib(m,[(0,s*W,Hh),(0,s*Y,Hh)],[(0,s*W,-14),(0,s*Y,-14)],'conc',(-1,0,0),ur=(0,.1))
        rib(m,[(0,s*W,T),(E,s*W,T)],[(0,s*W,-14),(E,s*W,-14)],'conc',(0,s,0))
        zt=[1.2,T]                                                                        # retaining walls of the approach
        for y,h in((W-.35,-s),(W,s)): rib(m,[(-12,s*y,zt[0]),(0,s*y,zt[1])],[(-12,s*y,-14),(0,s*y,-14)],'conc',(0,h,0))
        rib(m,[(-12,s*(W-.35),zt[0]),(0,s*(W-.35),zt[1])],[(-12,s*W,zt[0]),(0,s*W,zt[1])],'conc',(0,0,1),(0,.05)); rib(m,[(-12,s*(W-.35),zt[0]),(-12,s*W,zt[0])],[(-12,s*(W-.35),-14),(-12,s*W,-14)],'conc',(-1,0,0),ur=(0,.05))
        rib(m,[(-12,s*4.3,-.2),(0,s*4.3,-.2)],[(-12,s*(W-.35),-.25),(0,s*(W-.35),-.25)],'conc',(0,0,1))
        rib(m,[(0,s*4.28,-.2),(X,s*4.28,-.2)],[(0,s*Y,-.21),(X,s*Y,-.21)],'bore',(0,0,1),ur=(0,1))
        if d>=3:
            for sg in(1,-1): strip(m,np.linspace(-12,X,3),s*HALF,5.02,s*HALF,5.05,'black',(0,sg,0))
    rib(m,[(-12,-W,-.2),(-12,W,-.2)],[(-12,-W,-14),(-12,W,-14)],'conc',(-1,0,0))
    return m
def shell(d):
    """50 m of earth cover where the ground does not hide the tunnel"""
    m=M(); xs=np.linspace(-25.1,25.1,{3:7,2:5,1:3,0:2}[d]); mound(m,xs,np.full(len(xs),TOP),d); cover(m,xs,d); moundend(m,-25.1,-1); moundend(m,25.1,1); return m
def box(d):
    """50 m of concrete tube on piers, where a tunnel crosses a valley: the ground is lower than the track there"""
    m=M(); a,b=-25.1,25.1; O=arch(6.4,2.9,6.3,{3:16,2:10,1:6,0:4}[d],-2.5); xs=np.linspace(a,b,{3:5,2:3,1:2,0:2}[d]); c=np.array([0,2.])
    for k in range(len(O)-1): v=(O[k]+O[k+1])/2-c; strip(m,xs,O[k][0],O[k][1],O[k+1][0],O[k+1][1],'conc',(0,v[0],v[1]),(k/len(O),(k+1)/len(O)))
    strip(m,xs,-6.4,-2.5,6.4,-2.5,'conc',(0,0,-1))
    if d>=2:
        for x in np.arange(-18.75,25,12.5):                                             # ribs, one per casting length
            R=arch(6.55,2.9,6.45,{3:16,2:10}[d],-2.5)
            for k in range(len(R)-1): v=(R[k]+R[k+1])/2-c; rib(m,[(x-.25,*R[k]),(x+.25,*R[k])],[(x-.25,*R[k+1]),(x+.25,*R[k+1])],'white' if 0 else 'conc',(0,v[0],v[1]))
            for e in(-1,1):
                for k in range(len(R)-1): rib(m,[(x+e*.25,*R[k]),(x+e*.25,*R[k+1])],[(x+e*.25,*O[k]),(x+e*.25,*O[k+1])],'conc',(e,0,0))
    for x,e in((a,-1),(b,1)): m.add(np.vstack([[(x,0,2.)],np.c_[np.full(len(O),x),O]]),[(e,0,0)]*(len(O)+1),[at.tile_uv('conc',.5,.5)]+[at.tile_uv('conc',(y+7)/14,(9.5-z)/13) for y,z in O],[[0,k,k+1] for k in range(1,len(O))]+[[0,len(O),1]])
    for x in np.arange(-18.75,25,12.5): m.box((x-.6,-4.6,-28),(x+.6,4.6,-2.5),'conc',skip='+z-z')
    return m
def duct(d):
    """50 m of closed concrete box that stands on the ground: the ramp of the Tohoku line at Akihabara, where the rails dive from the viaduct below the street"""
    m=M(); a,b=-25.1,25.1; W,T=6.15,6.0; xs=np.linspace(a,b,{3:9,2:5,1:3,0:2}[d])
    strip(m,xs,-W,T,W,T,'conc',(0,0,1),(.1,.9))
    for s in(1,-1):
        strip(m,xs,s*W,T,s*W,-.6,'wall',(0,s,0)); strip(m,xs,s*W,-.6,s*W,-16.,'conc',(0,s,0))
        if d>=2:
            for x in np.arange(-22.5,25,5.): m.box((x-.2,min(s*W,s*(W+.18)),-16.),(x+.2,max(s*W,s*(W+.18)),T),'conc',skip='-z')
    for x,e in((a,-1),(b,1)): m.add([(x,-W,T),(x,W,T),(x,W,-16.),(x,-W,-16.)],[(e,0,0)]*4,[at.tile_uv('conc',*c) for c in((0,0),(1,0),(1,1),(0,1))],[[0,1,2],[0,2,3]])
    return m
# ---------------------------------------------------------------- stations
# door centres of the 16 cars in the frame of the running train, taken from the train model, and half width of a gate opening. The doors next to a coupling get a narrower opening with one leaf, so that the gates of two cars fit side by side
DOOR={'01':(-9.28,5.85),'02':(-11.74,11.72),'03':(-8.835,10.553),'04':(-11.72,11.72),'05':(-8.835,11.72),'06':(-11.72,11.72),'07':(-5.717,11.72),'08':(-11.72,),'09':(-8.835,),'10':(11.72,),'11':(-9.206,8.548),'12':(-11.72,11.72),'13':(-8.835,11.72),'14':(-11.72,11.72),'15':(-8.495,9.853),'16':(-5.835,11.715)}
# E5 and H5, 10 cars, O = to Omiya (car 10 in front), T = to Tokyo (car 1 in front), from the leaves of the train models; the last car is turned round
_E5={1:(.20,-8.55),2:(11.73,-11.73),3:(8.565,-10.81),4:(11.73,-11.73),5:(8.745,-8.76),6:(11.73,-11.73),7:(8.565,-10.81),8:(11.73,-11.73),9:(8.755,),10:(.20,)}; E5DOOR={f'{o}{c+1:02d}':tuple((-1 if c==9 else 1)*q for q in _E5[10-c if o=='O' else c+1]) for o in 'OT' for c in range(10)}
OPEN=1.12; OPEN_END=.55; single=lambda q,car:abs(q)>(10 if car in E5DOOR else 11); ho=lambda q,car:OPEN_END if single(q,car) else OPEN; doors=lambda car:E5DOOR.get(car) or DOOR[car]
GT=1.30                                                                               # gate height above the platform
SEC={'near':dict(loop=15.75,p0=HALF+EDGE,p1=15.75-EDGE,edge=18.1),'far':dict(loop=6.75,p0=6.75+EDGE,p1=16.6,edge=16.9),
 'side':dict(loop=None,p0=HALF+EDGE,p1=13.9,edge=14.2)}                                     # side: two tracks only, platforms outside (Shin-Kobe)
def closed(m,x0,x1,y,s,d):
    """closed gate line at platform edge y, s = direction away from the track"""
    xs=np.linspace(x0,x1,(10 if d>=2 else 2 if d==1 else 1)+1); a,b=y+s*.15,y+s*.33; z0,z1=PH,PH+GT
    strip(m,xs,a,z1,a,z0,'gate',(0,-s,0)); strip(m,xs,b,z1,b,z0,'gate',(0,s,0))
    if d>=1: strip(m,xs,a,z1,b,z1,'white',(0,0,1))
def station(kind,d):
    m=M(); c=SEC[kind]; a,b=-12.53,12.53; xs=np.linspace(a,b,(4 if d>=2 else 1)+1); x1=np.array([a,b])
    Y=(HALF,-HALF,c['loop'],-c['loop']) if c['loop'] else (HALF,-HALF)
    for y in Y: track(m,a,b,y,d)
    p0,p1,ed=c['p0'],c['p1'],c['edge']
    if kind=='far':                                                                   # the beds of main and side track leave 30 cm between them
        for s in(1,-1): strip(m,xs,s*4.25,-.205,s*4.65,-.205,'track',(0,0,1),(.03,.12))
    for s in(1,-1):
        u=(0,0,1); o=(0,s,0); i=(0,-s,0)
        strip(m,xs,s*p0,PH,s*p1,PH,'plat',u); strip(m,x1,s*p0,PH,s*p0,-.2,'conc',i,(0,.15))
        if kind=='near': strip(m,x1,s*p1,PH,s*p1,-.2,'conc',o,(0,.15)); strip(m,x1,s*(c['loop']+2.15),-.2,s*ed,-.2,'conc',u,(0,.1))
        strip(m,x1,s*(ed-.2),2.2 if kind=='near' else 2.6,s*(ed-.2),-.2 if kind=='near' else PH,'wall',i,(0,.9)); strip(m,x1,s*(ed-.2),2.2 if kind=='near' else 2.6,s*ed,2.2 if kind=='near' else 2.6,'conc',u,(0,.05))
        strip(m,x1,s*ed,2.2 if kind=='near' else 2.6,s*ed,0,'wall',o); strip(m,x1,s*ed,0,s*ed,-9,'facade',o); strip(m,x1,s*ed,-9,s*ed,-28,'conc',o)
        r0,r1=p0+.15,p1-.15 if kind=='near' else ed+.4; zr=5.55                       # canopy
        strip(m,xs,s*r0,zr+.3,s*(r0+r1)/2,zr+.05,'roof',u,(0,.5)); strip(m,xs,s*(r0+r1)/2,zr+.05,s*r1,zr+.3,'roof',u,(.5,1)); strip(m,xs,s*r0,zr-.1,s*r1,zr-.1,'soffit',(0,0,-1))
        if d>=1:                                                                      # tongues below roof and floor: in curves the pieces gape on the outer side and light shone through
            for e in((a-.22,a+.02),(b-.02,b+.22)): e=np.array(e); strip(m,e,s*(r0+.02),zr+.28,s*(r0+r1)/2,zr+.03,'roof',u,(0,.5)); strip(m,e,s*(r0+r1)/2,zr+.03,s*(r1-.02),zr+.28,'roof',u,(.5,1)); strip(m,e,s*p0,PH-.02,s*p1,PH-.02,'plat',u)
        strip(m,x1,s*r0,zr+.3,s*r0,zr-.1,'white',i); strip(m,x1,s*r1,zr+.3,s*r1,zr-.1,'white',o)
        if d>=1:
            for x in(-6.25,6.25): m.box((x-.18,s*(p0+p1)/2-.18,PH),(x+.18,s*(p0+p1)/2+.18,zr-.1),'white',skip='+z-z')
            for x,e in((a,-1),(b,1)): rib(m,[(x,s*p0,PH),(x,s*p1,PH)],[(x,s*p0,-.2),(x,s*p1,-.2)],'conc',(e,0,0),ur=(0,.5))
        if d>=1:
            for x,e in((a,-1),(b,1)): rib(m,[(x,0,-.25),(x,s*ed,-.25)],[(x,0,-28),(x,s*ed,-28)],'conc',(e,0,0))
    wires(m,a,b,Y,d)
    return m
def throat(kind,k,d):
    """50 m pieces, x runs away from the platforms; local origin in the middle of the piece"""
    c=SEC[kind]; m=M(); X0=k*50.; f=lambda x:HALF+(c['loop']-HALF)*(1-(lambda t:t*t*(3-2*t))(np.clip((x+25+X0)/150,0,1))); ed=lambda x:np.maximum(f(x)+(c['edge']-c['loop']) if kind=='near' else f(x)+2.6+(c['edge']-c['loop']-2.6)*np.clip(1-(x+25+X0)/40,0,1),5.72)
    a,b=-25.06,25.06; xs=np.linspace(a,b,(8 if d>=2 else 4 if d==1 else 2)+1)
    for y in(HALF,-HALF): track(m,a,b,y,d)
    for s in(1,-1):
        track(m,a,b,lambda x,s=s:s*f(x),d,z=-.17-.0*k); u=(0,0,1); o=(0,s,0); i=(0,-s,0); e=ed(xs)
        strip(m,xs,s*4.3,-.25,s*(e-.2),-.25,'conc',u); kind=='far' and strip(m,xs,s*4.25,-.215,s*np.maximum(4.27,f(xs)-2.1),-.215,'track',u,(.03,.2)); strip(m,xs,s*(e-.2),1.0,s*(e-.2),-.25,'wall',i,(0,.6)); strip(m,xs,s*(e-.2),1.0,s*e,1.0,'conc',u,(0,.05)); strip(m,xs,s*e,1.0,s*e,-2.0,'wall',o); strip(m,xs,s*e,-2,s*e,-28,'conc',o)
        if d>=1:
            for x,q in((a,-1),(b,1)): rib(m,[(x,0,-.25),(x,s*ed(np.array([x]))[0],-.25)],[(x,0,-28),(x,s*ed(np.array([x]))[0],-28)],'conc',(q,0,0))
    wires(m,a,b,(HALF,-HALF),d); gantry(m,0,d,w=float(ed(np.array([0.]))[0])-.5); return m
def gatefix(car,d):
    """fixed part of the platform gates of one car, x forward, track centre at y = 0, platform on the left (+y)"""
    m=M(); D=sorted(doors(car)); y0,y1=EDGE+.15,EDGE+.33; z0,z1=PH,PH+GT; e=-8. if car in('16','O10','T10') else -12.5; f=8. if car in('01','O01','T01') else 12.5     # from +-8 m on the end pieces go on
    seg=[]
    for q in D: seg.append((e,q-ho(q,car))); e=q+ho(q,car)
    seg=[(a,b) for a,b in seg+[(e,f)] if b-a>.05]
    for a,b in seg:
        n=max(1,round((b-a)/2.5)) if d>=2 else 1; xs=np.linspace(a,b,n+1); strip(m,xs,y0,z1,y0,z0,'gate',(0,-1,0)); strip(m,xs,y1,z1,y1,z0,'gate',(0,1,0))
        if d>=1: strip(m,[a,b],y0,z1,y1,z1,'white',(0,0,1))
    if d>=1:
        for q in D:
            for s in(1,-1):
                w=.16 if s*q<(10 if car in E5DOOR else 11) else .10; x=q+s*(ho(q,car)+w); m.box((x-w,y0-.05,z0),(x+w,y1+.12,z1+.12),'blue',skip='-z')
                if d>=2: m.box((x-.05,y0+.02,z1+.12),(x+.05,y1-.02,z1+.22),'lamp',skip='-z')
    return m
def gateend(L,d):
    m=M(); xs=np.linspace(-L/2,L/2,max(1,round(L/2.5))+1 if d>=2 else 2); y0,y1=EDGE+.15,EDGE+.33
    strip(m,xs,y0,PH+GT,y0,PH,'gate',(0,-1,0)); strip(m,xs,y1,PH+GT,y1,PH,'gate',(0,1,0)); strip(m,xs[[0,-1]],y0,PH+GT,y1,PH+GT,'white',(0,0,1)); return m
def gateclosed(d):
    m=M(); closed(m,-12.5,12.5,EDGE,1,d); return m
def leaves(car,sg,d):
    """moving leaves that slide towards +x (sg=1) or -x (sg=-1) when the gate opens"""
    m=M()
    for q in doors(car):
        if single(q,car) and (q<0)!=(sg>0): continue                                       # one leaf that slides towards the middle of the car
        a,b=(q-OPEN_END-.02,q+OPEN_END+.02) if single(q,car) else (q,q+OPEN+.05) if sg>0 else (q-OPEN-.05,q); y0,y1=EDGE+.205,EDGE+.275; z0,z1=PH+.05,PH+GT-.06
        for y,s in((y0,-1),(y1,1)): rib(m,[(a,y,z1),(b,y,z1)],[(a,y,z0),(b,y,z0)],'gate',(0,s,0),ur=(0,.5))
        rib(m,[(a,y0,z1),(b,y0,z1)],[(a,y1,z1),(b,y1,z1)],'white',(0,0,1))
        x=a if sg>0 else b; rib(m,[(x,y0,z1),(x,y1,z1)],[(x,y0,z0),(x,y1,z0)],'black',(-sg,0,0))
    return m
def sign(k,kind,d):
    m=M(); c=SEC[kind]; t=f'sign{k}'; yc=(c['p0']+c['p1'])/2; z=3.55
    def face(p): p=np.asarray(p,float); n=np.cross(p[1]-p[0],p[3]-p[0]); n/=np.linalg.norm(n); m.add(p,[n]*4,[at.tile_uv(t,*q) for q in((0,1),(1,1),(1,0),(0,0))],[[0,1,2],[0,2,3]])
    for s in(1,-1):
        y=s*(c['edge']+.12); w=5.2; q=[(s*w,y,-3.6),(-s*w,y,-3.6),(-s*w,y,-1.0),(s*w,y,-1.0)]; face(q)        # name on the outer wall
        if d>=1:
            for g in(1,-1): x=g*.06; face([(x,s*yc-g*1.8,z),(x,s*yc+g*1.8,z),(x,s*yc+g*1.8,z+.9),(x,s*yc-g*1.8,z+.9)])
            if d>=2:
                for g in(1.5,-1.5): m.box((-.04,s*yc+g-.04,z+.9),(.04,s*yc+g+.04,5.45),'metal',skip='+z-z')
            m.box((3.4,s*yc-1.2,PH),(11.4,s*yc+1.2,PH+2.6),'kiosk',skip='-z+z'); m.box((3.2,s*yc-1.4,PH+2.6),(11.6,s*yc+1.4,PH+2.75),'white',skip='-z' if d<2 else '')
    return m
# ---------------------------------------------------------------- export
REP=[]; ATLAS='INFRA'
def write(path,name,mesh,far):
    B.gltf(path,name,mesh,far); g=json.load(open(path+'.gltf')); 
    for i in g['images']: i['uri']=i['uri'].replace('N700S_',ATLAS+'_')
    lit=not re.search('Viaduct|Embankment|Noise|Bridge|Tunnel|Cross|Throat|Gate_End|Gate_Closed',name) and not(('Gate_Fixed' in name and name[-1]!='0') or ('Station' in name and name[-1]>='2'))
    g['materials'][0]['emissiveFactor']=[400,400,400] if lit else [0,0,0]             # far away a pixel of the line covers the whole atlas, signs and lamps included: then everything would glow
    if not lit: g['materials'][0].pop('emissiveTexture',None)
    g['materials'][0]['name']=g['materials'][0]['name'].replace('N700S_Body',ATLAS); g['asset']['generator']='N700S line builder'; json.dump(g,open(path+'.gltf','w'),separators=(',',':'))
def gid(n): return '{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'n700s-msfs2024/line/'+n))+'}'
def export(name,fn,want,grade=0,out=None,nl=4):
    out=out or OUT; os.makedirs(out,exist_ok=True); L=[]
    for k in range(nl):
        p,n,uv,i=fn(3-k).done(); p=p.copy(); p[:,2]+=grade*p[:,0]
        write(f'{out}/{name}_LOD{k:02d}',f'{name}_LOD{k:02d}',(p,n,uv,i),k>=2); v=len(p); ms=want[k] if k==nl-1 else max(want[k],float(np.ceil(B.sdk_min(v)*2)/2)); L.append((k,ms)); REP.append((name,k,v,len(i),ms,round(B.sdk_min(v),1)))
    for a in range(len(L)-1,0,-1):
        if L[a-1][1]<=L[a][1]: L[a-1]=(L[a-1][0],L[a][1]+1)
    open(f'{out}/{name}.xml','w').write(f'<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1" guid="{gid(name)}">\n    <LODS>\n'+''.join(f'        <LOD minSize="{b:g}" ModelFile="{name}_LOD{k:02d}.gltf"/>\n' for k,b in L)+'    </LODS>\n</ModelInfo>\n')
if __name__=='__main__':
    ONLY=os.environ.get('ONLY')                                                         # regular expression: export only these models
    if ONLY: _all=export; export=lambda name,*a,**k:_all(name,*a,**k) if re.search(ONLY,name) else None
    W=[34,12,3.5,.5]
    for g in GR:
        for L in(50,25): export(f'TKD_Bridge_{L}_G{g:02d}',lambda d,L=L:bridge(L,d),W,g/1000); export(f'TKD_NoiseV_{L}_G{g:02d}',lambda d,L=L:noise(L,d,5.56,.97,2.0),[20,6,2,.8],g/1000); export(f'TKD_NoiseB_{L}_G{g:02d}',lambda d,L=L:noise(L,d,5.75,-.7,2.3),[20,6,2,.8],g/1000)
        for L in(50,25): export(f'TKD_Viaduct_{L}_G{g:02d}',lambda d,L=L:viaduct(L,d),W,g/1000); export(f'TKD_Embankment_{L}_G{g:02d}',lambda d,L=L:embank(L,d),W,g/1000)
    for g in range(-18,19,3): export(f'TKD_Embankment_End_{"N" if g<0 else "P"}{abs(g):02d}',embend,W,g/1000)
    uv0=at.tile_uv; at.tile_uv=lambda n,a,b:uv0('pave' if n=='grass' else n,a,b)      # the same banks with slabs instead of grass, for towns
    for g in GR:
        for L in(50,25): export(f'TKD_EmbankmentC_{L}_G{g:02d}',lambda d,L=L:embank(L,d),W,g/1000)
    for g in range(-18,19,3): export(f'TKD_EmbankmentC_End_{"N" if g<0 else "P"}{abs(g):02d}',embend,W,g/1000)
    at.tile_uv=uv0
    for g in range(-18,19,6): export(f'TKD_Tunnel_Portal_{"N" if g<0 else "P"}{abs(g):02d}',portal,W,g/1000)
    for g in range(-18,19,6): export(f'TKD_Tunnel_PortalLow_{"N" if g<0 else "P"}{abs(g):02d}',portal_low,W,g/1000)
    for g in range(-18,19,6): export(f'TKD_Tunnel_Shell_{"N" if g<0 else "P"}{abs(g):02d}',shell,W,g/1000)
    for g in range(-24,25,6): export(f'TKD_Tunnel_Duct_{"N" if g<0 else "P"}{abs(g):02d}',duct,W,g/1000)
    for g in range(-18,19,6): export(f'TKD_Tunnel_Box_{"N" if g<0 else "P"}{abs(g):02d}',box,W,g/1000)
    for k in('near','far'):
        export(f'TKD_Station_{k.title()}',lambda d:station(k,d),[40,15,5,.5])
        for j in range(3): export(f'TKD_Throat_{k.title()}_{j}',lambda d:throat(k,j,d),W)
    for c in DOOR: export(f'TKD_Gate_Fixed_{c}',lambda d:gatefix(c,d),[25,8,3,1])
    for g in range(1,13): export(f'TKD_Gate_End_{g:02d}',lambda d:gateend(g,d),[25,8,3,1])
    export('TKD_Gate_Closed',gateclosed,[25,8,3,1])
    import tokyo; tokyo.models(sys.modules[__name__])                                   # Tokyo: one-off models
    import pickle; near=dict((x['name'],x['near']) for x in pickle.load(open('line.pkl','rb'))['stn'])
    for k,(en,jp) in enumerate(NAMES[:17]): en!='Shinagawa' and export(f'TKD_Sign_{en.replace("-","")}',lambda d:sign(k,'near' if near[en] else 'far',d),[30,10,4,.8])
    export('TKD_Station_Side',lambda d:station('side',d),[40,15,5,.5])                       # Shin-Kobe: two tracks between two tunnels
    for k,kd in((17,'side'),(18,'far'),(19,'far'),(20,'far'),(21,'near')): export(f'TKD_Sign_{NAMES[k][0].replace("-","")}',lambda d:sign(k,kd,d),[30,10,4,.8])     # Sanyo section
    first=at; at=B.at=atlas_b(); ATLAS='INFRB'                                          # Okayama - Hakata: signs in a second atlas
    kinds={x['name']:'near' if x['near'] else 'far' for x in json.load(open('data/hakata_stations.json',encoding='utf-8'))}
    for k in range(SECOND,len(NAMES)): export(f'TKD_Sign_{NAMES[k][0].replace("-","")}',lambda d:sign(k,kinds[NAMES[k][0]],d),[30,10,4,.8])
    at=B.at=first; ATLAS='INFRA'
    json.dump(REP,open('rep.json','w')); seen=set()
    for r in REP:
        q=r[0].rstrip('0123456789')
        if r[0][:18] not in seen or 1: 
            if ('G00' in r[0] or 'P00' in r[0] or 'Station' in r[0] or 'Near_0' in r[0] or 'Fixed_Mid' in r[0] or 'Sign_Tokyo' in r[0] or 'Shell' in r[0]): print(*r)
    print(len({r[0] for r in REP}),'models')
    # moving gate leaves are SimObjects with their own small texture set
    import types; from PIL import Image
    g=types.SimpleNamespace(TILES={'gate':(0,0,512,256),'white':(0,256,128,128),'black':(128,256,64,64)}); g.tile_uv=lambda n,a,b:((g.TILES[n][0]+3+a*(g.TILES[n][2]-6))/512,(g.TILES[n][1]+3+b*(g.TILES[n][3]-6))/512)
    src=dict(at.TILES); at=g; B.at=g; W2=write
    def write(path,name,mesh,far):
        W2(path,name,mesh,far); s=open(path+'.gltf').read().replace('INFRA_','GATE_').replace('"INFRA','"GATE'); open(path+'.gltf','w').write(s)
    for c in DOOR:
        for sg,n in((1,'F'),(-1,'B')): export(f'N700S_Gate_C{c}_{n}',lambda d:leaves(c,sg,d),[2,1],out='gate',nl=2)
    os.makedirs('gate/texture',exist_ok=True)
    for t in('ALBD','COMP','EMIS','NORM'):
        im=Image.open(f'tex/INFRA_{t}.png'); o=Image.new('RGB',(512,512),(128,128,255) if t=='NORM' else (255,200,0) if t=='COMP' else (0,0,0))
        for n,b in g.TILES.items(): a=src[n]; o.paste(im.crop((a[0],a[1],a[0]+a[2],a[1]+a[3])),b[:2])
        o.save(f'gate/texture/GATE_{t}.png'); open(f'gate/texture/GATE_{t}.png.xml','w').write(open(f'tex/INFRA_{t}.png.xml').read())
