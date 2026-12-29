"""Cars with an open door way and vestibule, sliding door leaves, train lights and the station lamps. x forward, y left, z up, rail top = 0"""
import sys,os,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'src'))
_a=sys.argv; sys.argv=['x','.']; import build as B, shape as sh, atlas as at; sys.argv=_a
import asobo as A
NIGHT=1200                                                                   # cd/m2 at full brightness of the emissive texture
Z0,Z1=2.335-.935,2.335+.935                                                  # door opening
KIND={'Head':('lead',[(5.77,.74),(-9.30,.74)],1,-1),'Tail':('tail',[(5.77,.74),(-9.30,.74)],-1,-1),'Standard':('std',[(11.72,.74),(-8.84,.74)],1,-1),'Pantograph':('panto',[(11.72,.74),(-8.84,.74)],1,-1),'Green':('green',[(-11.73,.74)],1,1)}   # shell, doors, platform side (+1 left), sliding direction
def tz(sk,x,z): t=np.linspace(.2,1,4000); Z=sh.section(sk,[x],t)[1][0]; return float(np.interp(-z,-Z,t))
def ts(k):
    sk='lead' if KIND[k][0] in('lead','tail') else 'mid'; x=KIND[k][1][-1][0]; return sk,tz(sk,x,Z1),tz(sk,x,Z0)
def room(k): return car(k,0,'room')
def car(k,lv,part=''):
    kind,D,side,_=KIND[k]; sk,t1,t0=ts(k); p,n,uv,i=B.car(kind,lv,dict(dx=[round(x+s*w/2,5) for x,w in D for s in(1,-1)],dt=[t1,t0]))
    c=p[i].mean(1); hole=np.zeros(len(i),bool)
    for x,w in D:                                                              # the body narrows towards the nose, so the limits follow the door rows, not a fixed height
        g=np.linspace(x-w/2,x+w/2,5); E=sh.surf(sk,g,[t1,t0]); hi,lo=(np.interp(c[:,0],g,E[:,q,2]) for q in(0,1)); hole|=(abs(c[:,0]-x)<w/2)&(c[:,1]*side>.8)&(c[:,2]>lo+.004)&(c[:,2]<hi-.004)&((n[i].mean(1)[:,1]*side)>.2)
    def rim(xe):                                                                # the points of the skin along a door edge
        q=p[np.unique(i[hole])]; q=q[abs(q[:,0]-xe)<1e-3]; q=q[np.unique(np.round(q[:,2],4),return_index=True)[1][::-1]]; return q*[1,side,1]
    R={(x,s):rim(x+s*w/2) for x,w in D for s in(1,-1)}
    i=i[~hole]; u,inv=np.unique(i,return_inverse=True); room,floor=B.M(),B.M()
    for x,w in D: vest(room,floor,x,w,side,R[x,1],R[x,-1])
    q=floor.done(); q=(q[0],q[1],np.tile(at.tile_uv('metal',.5,.5),(len(q[0]),1)),q[3])      # floor and lines use the skin material, the light walls are a separate object (room)
    M=B.M(); M.add(p[u],n[u],uv[u],inv.reshape(-1,3)); M.add(*q); m=M.done()
    if part=='room': return [(room.done(),A.plain('N700S_Innen',(.80,.79,.76),.6,(60,55,46)))]
    return [(m,A.body(NIGHT))],int(hole.sum())
def quads(m,a,b,n):
    """strip between two poly-lines with a fixed normal"""
    a,b=np.asarray(a,float),np.asarray(b,float); k=len(a); ix=[[j,j+1,k+j+1,k+j] for j in range(k-1)]; m.add(np.vstack([a,b]),np.repeat(np.array([n],float),2*k,0),np.zeros((2*k,2))+.5,[q for j in ix for q in((j[0],j[1],j[2]),(j[0],j[2],j[3]))])
def vest(m,f,x,w,side,ea,eb):
    S=np.array([1,side,1.]); d=.14; h=w/2; edge=lambda q:ea if q>x else eb; wall=min(1.15,ea[0,1]-.12,eb[0,1]-.12); far=lambda P:P*[1,0,1]-[0,wall,0]
    for s in(1,-1):
        e=edge(x+s*h); quads(m,e*S,(e-[0,d,0])*S,(-s,0,0))                      # door frame
        r=e-[0,d,0]+[s*.30,0,0]; r[:,0]=np.clip(r[:,0],-12.15,12.15); quads(m,r*S,far(r)*S,(-s,0,0))
    a,b=edge(x-h),edge(x+h); A0,B0=[np.clip(q-[0,d,0]+[s*.30,0,0],[-12.15,-9,0],[12.15,9,9]) for q,s in((a,-1),(b,1))]
    for q,g,nz in((0,m,-1),(-1,f,1)):                                              # ceiling, floor
        quads(g,[a[q]*S,b[q]*S],[(a[q]-[0,d,0])*S,(b[q]-[0,d,0])*S],(0,0,nz)); quads(g,[A0[q]*S,B0[q]*S],[far(A0[q])*S,far(B0[q])*S],(0,0,nz))
    quads(m,[far(A0[0])*S,far(B0[0])*S],[far(A0[-1])*S,far(B0[-1])*S],(0,side,0))    # opposite wall with the other door
    y=-wall+.012; q=lambda c,ww,z,hh:quads(f,[(c-ww/2,y*side,z+hh/2),(c+ww/2,y*side,z+hh/2)],[(c-ww/2,y*side,z-hh/2),(c+ww/2,y*side,z-hh/2)],(0,side,0))
    q(x,.35,2.83,.56); [q(x+s*.37,.016,2.335,1.86) for s in(1,-1)]
def leaf(k,lv):
    kind,D,side,_=KIND[k]; sk,t1,t0=ts(k); st='lead' if sk=='lead' else 'green' if k=='Green' else 'std'; m=B.M(); S=np.array([1,side,1.]); dt=(t0-t1)*.018; t=np.r_[t1-dt,np.linspace(t1,t0,10),t0+dt]   # same rows at every distance, rim hidden behind the skin
    for x,w in D:
        xs=np.r_[x+w/2+.03,np.linspace(x+w/2,x-w/2,3 if lv==0 else 2),x-w/2-.03]; p=sh.surf(sk,xs,t); n=sh.normals(sk,xs,t); p=p-n*.006; uu=sh.x_to_u(sk,xs); uv=np.array([[at.strip_uv(st,a,b) for b in t] for a in uu]); m.grid(p*S,n*S,uv)
        if lv==0:
            for q,s in((0,1),(-1,-1)): e=p[q]; g=np.tile(at.tile_uv('metal',.5,.5),(2,len(t),1)); m.grid(np.stack([e,e-[0,.035,0]])*S,np.tile([s,0,0.],(2,len(t),1)),g)
    return [(m.done(),A.body(NIGHT))]
def lamps(k):
    """lens positions of the end cars"""
    g=lambda P:(float(P[1]),float(P[2]),float(P[0])); L=[]
    for s in(1,-1):
        p,_=sh.hit('lead',sh.TIP_X-1.17,.95); p=np.array([p[0]+.25,.95*s,p[2]+.05])
        L.append(A.light(f'Lampe_{"L" if s>0 else "R"}',g(p),(0,0,1),[1,.96,.88] if k=='Head' else [1,.02,0],9000 if k=='Head' else 5000,160,True,True))
    if k=='Head': L.append(A.light('Fernlicht',(0,1.6,sh.TIP_X+.4),(0,-.035,1),[1,.96,.88],250000,38))
    return L
def stationlight(kind,lv):
    p0,p1=(3.95,13.95) if kind=='Near' else (8.55,16.6); m,h=B.M(),B.M(); L=[]; z=5.42
    for s in(1,-1):
        rows=(p0+2.0,p1-2.0)
        for y in rows:
            for x in np.arange(-10,11,5.):
                m.box((x-1.2,s*y-.07,z-.09),(x+1.2,s*y+.07,z-.02),'white',skip='+z' if lv==0 else '+z+x-x')
                if lv==0: h.box((x-1.25,s*y-.11,z-.02),(x+1.25,s*y+.11,z+.03),'white',skip='+z')
        for x in(-3.1,9.4): L.append(A.light(f'Bahnsteig_{"L" if s>0 else "R"}_{int(x+4)}',(s*(p0+p1)/2,5.2,x),(0,-1,0),[1,.95,.86],7000,150))
    r=[(m.done(),A.plain('N700S_Leuchte',(.9,.9,.88),.5,(3500,3300,2900)))]
    if lv==0: r.append((h.done(),A.plain('N700S_Halter',(.55,.56,.57),.6,(0,0,0))))
    return r,L
