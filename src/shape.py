"""Parametric N700S body surface. x forward, y left, z up (rail top = 0), metres.
Change the tables below to turn the train into another series."""
import numpy as np
from scipy.interpolate import PchipInterpolator as P

BOGIE_X = 8.75          # bogie centres (17.5 m apart)
WHEELBASE, WHEEL_R = 2.5, 0.43
END_X = 12.25           # body end; couplers meet at 12.5
TIP_X = 14.85           # nose tip of the end car
TU = 0.66               # share of the section parameter used above the widest point
QCUT = 0.65             # bogie cut-out height in the lower part
CUT = 1.75              # bogie cut-out half length

def tab(d): 
    k = sorted(d); f = P(np.sqrt(np.array(k, float)), [d[i] for i in k])
    m = np.sqrt(k[-1]); return lambda x: f(np.clip(np.sqrt(np.maximum(x, 0)), 0, m))

# nose tables, key = distance behind the tip
Z_TOP  = tab({0:1.15,.05:1.36,.15:1.50,.35:1.64,.74:1.79,1.5:1.97,2.47:2.17,3.4:2.34,4.1:2.51,4.6:2.74,5.35:3.04,5.9:3.18,6.6:3.29,8:3.40,9.4:3.48,11:3.5,30:3.5})
Z_SHO  = tab({0:1.15,.05:1.36,.15:1.50,.35:1.64,.74:1.79,1.5:1.97,2.47:2.17,3.4:2.32,4.1:2.42,5.35:2.60,6.6:2.84,8:3.17,9.4:3.42,11:3.5,30:3.5})
HALF_W = tab({0:0,.05:.52,.15:.90,.4:1.18,.8:1.35,1.5:1.47,2.5:1.55,4:1.60,6:1.65,8:1.675,10:1.68,30:1.68})
Z_WIDE = tab({0:1.15,.5:1.16,1:1.2,3:1.35,6:1.6,9.4:1.8,30:1.8})
Z_BOT  = tab({0:1.15,.05:.93,.15:.80,.4:.64,.8:.52,1.5:.42,2.5:.36,3.5:.35,30:.35})
EXPO   = tab({0:2.0,.4:2.3,1:2.55,3:2.6,6:2.6,9.4:2.8,30:2.8})
CAN_W  = tab({0:.9,4:.92,5.5:1.05,8:1.2,30:1.2})

def params(kind, x):
    x = np.asarray(x, float)
    if kind == 'lead':
        d = TIP_X - x
        return dict(zt=Z_TOP(d), zs=Z_SHO(d), w=HALF_W(d), zw=Z_WIDE(d), zb=Z_BOT(d), n=EXPO(d), cw=CAN_W(d), m=1-np.clip((d-.9)/2.3,0,1)**2*(3-2*np.clip((d-.9)/2.3,0,1)))
    o = np.ones_like(x)
    return dict(zt=3.6*o, zs=3.6*o, w=1.68*o, zw=1.8*o, zb=.35*o, n=2.8*o, cw=o, m=0*o)

def section(kind, x, t):
    """points for arrays x (N,) and t (M,) -> y,z of shape (N,M); t=0 roof centre, 1 skirt edge"""
    x = np.atleast_1d(np.asarray(x, float)); t = np.asarray(t, float)
    p = {k: v[:, None] for k, v in params(kind, x).items()}
    ph = np.linspace(0, np.pi/2, 160)[None]
    y = p['w']*np.sin(ph)**(2/p['n']); z = p['zw']+(p['zs']-p['zw'])*np.maximum(np.cos(ph),0)**(2/p['n'])
    fade = np.cos(ph)**.5
    z = z+(p['zt']-p['zs'])*np.exp(-(y/p['cw'])**3)*fade
    s = np.concatenate([np.zeros((len(x),1)), np.cumsum(np.hypot(np.diff(y,axis=1), np.diff(z,axis=1)),1)],1)
    s /= np.maximum(s[:,-1:],1e-9)
    up = t <= TU; Y = np.zeros((len(x),len(t))); Z = Y.copy()
    for i in range(len(x)):
        Y[i,up] = np.interp(t[up]/TU, s[i], y[i]); Z[i,up] = np.interp(t[up]/TU, s[i], z[i])
    q = ((t[~up]-TU)/(1-TU))[None]
    Y[:,~up] = p['w']*((1-p['m'])*(1-.14*q**2)+p['m']*np.sqrt(np.maximum(1-q**2,0)))
    Z[:,~up] = p['zw']+(p['zb']-p['zw'])*q
    return Y, Z

# u coordinate: arc length in plan view, so the blunt nose tip gets enough texels
_d = np.concatenate([np.linspace(0,1,2000)**2, np.linspace(1,TIP_X+END_X,2000)[1:]])
_a = np.concatenate([[0],np.cumsum(np.hypot(np.diff(_d),np.diff(HALF_W(_d))))]); LEAD_ARC=_a[-1]; _a/=_a[-1]
def x_to_u(kind,x):
    x=np.asarray(x,float)
    return np.interp(TIP_X-x,_d,_a) if kind=='lead' else (END_X-x)/(2*END_X)
def u_to_x(kind,u):
    return TIP_X-np.interp(u,_a,_d) if kind=='lead' else END_X-2*END_X*np.asarray(u,float)

def surf(kind,x,t):
    Y,Z=section(kind,x,t); X=np.repeat(np.atleast_1d(x)[:,None],len(t),1); return np.stack([X,Y,Z],-1)

def normals(kind,x,t):
    """outward normals by finite differences"""
    x=np.atleast_1d(np.asarray(x,float)); u=x_to_u(kind,x); e=2e-4; ft=2e-3
    a=surf(kind,u_to_x(kind,np.clip(u-e,0,1)),t); b=surf(kind,u_to_x(kind,np.clip(u+e,0,1)),t)
    t0=np.clip(t-ft,0,1); t1=np.clip(t+ft,0,1)
    c=surf(kind,x,t0); d=surf(kind,x,t1)
    n=np.cross(d-c,b-a); l=np.linalg.norm(n,axis=-1,keepdims=True)
    n=np.where(l>1e-10,n/np.maximum(l,1e-12),[1.,0,0])
    n[:,t==0,1]=0; n/=np.linalg.norm(n,axis=-1,keepdims=True)
    # orientation: outward = +y side / up
    ref=surf(kind,x,t)-np.stack([x-.0,0*x,params(kind,x)['zw']],-1)[:,None]
    sg=np.sign((n*ref).sum(-1,keepdims=True)); sg[sg==0]=1
    return n*sg
def hit(kind,x,y):
    """z and normal of the upper shell above plan position (x,y>=0)"""
    t=np.linspace(0,TU,400); Y,Z=section(kind,[x],t); tt=np.interp(y,Y[0],t)
    a=np.array([tt]); return surf(kind,[x],a)[0,0], normals(kind,[x],a)[0,0]
