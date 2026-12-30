"""Parametric N700S body surface. x forward, y left, z up (rail top = 0), metres.

Cross-section = rounded polygon  A (centre) -> A1 (crown) -> B (shoulder of the bonnet / cab canopy / roof camber)
-> K (foot of the canopy, further back the roof shoulder) -> F (fold where the flank of the "fuselage" turns out
into the wing) -> W (the sharp edge of the "Dual Supreme Wing": starts above the lamp and fades beside the cab)
-> Q (shoulder of the lower body) -> C (widest point) -> S (top of the grey underfloor covers) -> bottom edge.
Behind the nose F and W lie on the straight side wall.  All tables are keyed by d = distance behind the nose tip.
They come from a side view (centre profile, lamp, doors, stripes) and from a quarter view whose camera was
recovered from the photograph: mirror pairs (lamp LEDs, windscreen corners) were triangulated and the far outline
of the nose gives an upper limit for the width at every height."""
import numpy as np
from scipy.interpolate import PchipInterpolator as P

BOGIE_X = 8.75                 # bogie centres, 17.5 m apart
WHEELBASE, WHEEL_R = 2.5, 0.43
END_X = 12.25                  # body end; coupling plane at 12.5
TIP_X = 14.85                  # nose tip of the end car (27.1 m body)
# section parameter t: roof | B fillet | canopy flank | K fillet | upper wall and wing | W fillet | lower body | lower wall | covers
T_KEYS = (0.0, 0.13, 0.16, 0.25, 0.28, 0.46, 0.48, 0.70)
TU = T_KEYS[-1]                # widest point C
TS = 0.895                     # top edge of the underfloor covers
BAY = 1.9                      # half length of the open bogie bay under the floor

def tab(d):
    k = sorted(d); f = P(np.sqrt(np.array(k, float)), [d[i] for i in k])
    m = np.sqrt(k[-1]); return lambda x: f(np.clip(np.sqrt(np.maximum(x, 0)), 0, m))

Z_ROOF, W_BODY = 3.60, 1.68
# centre line profile: blunt tip, bonnet steepening smoothly into the windscreen (d 3.95 - 5.2), roof reached at about 9.5 m
Z_TOP  = tab({0:.86,.05:1.10,.16:1.27,.35:1.44,.53:1.53,.75:1.60,1.0:1.67,1.44:1.76,1.9:1.85,2.35:1.93,2.7:2.00,3.0:2.08,3.3:2.175,3.6:2.31,
              3.95:2.455,4.3:2.59,4.8:2.79,5.2:2.93,5.6:3.06,6.0:3.18,6.5:3.29,7.0:3.35,7.5:3.39,8.0:3.43,8.7:3.47,9.5:3.50,11:3.525,12:3.535,
              16:3.575,20:3.60,30:3.60})
# plan at the widest level: blunt, wide front (the lamps sit 0.9 - 1.3 m off the centre), then a slow taper over the whole nose
HALF_W = tab({0:0,.05:.42,.15:.70,.3:.90,.6:1.10,1.0:1.25,1.42:1.35,2.0:1.46,2.5:1.51,3.5:1.535,4.5:1.545,6:1.57,7:1.585,8:1.605,9:1.64,10:1.668,
              10.7:W_BODY,30:W_BODY})
Z_WIDE = tab({0:.86,.05:.97,.15:.99,.3:1.0,.6:1.0,1.0:1.0,1.42:1.02,2.45:1.08,3.45:1.14,4.5:1.22,6:1.38,7:1.50,8:1.65,9:1.78,9.8:1.85,30:1.85})
Z_Q    = tab({0:.86,.05:1.02,.15:1.10,.3:1.18,.6:1.27,1.0:1.33,1.42:1.38,2.45:1.45,3.45:1.48,4.5:1.52,5:1.55,6:1.62,7:1.78,8:2.02,9:2.28,10:2.48,
              10.7:2.6,30:2.6})
R_Q    = tab({0:.05,.05:.06,.15:.10,.3:.14,.6:.18,1.0:.22,1.42:.25,2.45:.28,4.5:.30,6:.35,7:.5,8:.7,9:.95,10:1.2,11:1.5,30:1.5})
Z_BOT  = tab({0:.86,.03:.62,.1:.40,.2:.31,.4:.25,.8:.20,1.5:.18,2.5:.18,3.6:.22,4.9:.30,6:.34,8:.38,10:.40,30:.40})
Z_S    = tab({0:.86,.05:.85,.15:.84,.3:.83,.6:.82,1:.82,2:.84,3:.87,4:.88,30:.88})
F_S    = tab({0:.93,1:.93,3:.95,6:.96,9:.961,30:.961})          # y at S / half width
F_B    = tab({0:.60,.5:.70,1.5:.80,3:.84,5:.87,8:.875,30:.875})  # y at the bottom edge / half width
# B: soft crown of the bonnet, from d 4 the shoulder of the canopy (windscreen edge + pillar), then the roof camber
Y_B    = tab({0:0,.05:.06,.15:.10,.3:.14,.6:.18,1.0:.20,1.42:.20,2.45:.22,3.45:.35,4.0:.45,4.5:.52,5.0:.58,5.6:.68,6.0:.76,7:.95,8:1.14,9:1.28,
              10:1.34,11:1.36,30:1.36})
DROP_B = tab({0:0,.3:0,.6:.002,1.0:.005,1.42:.01,2.45:.035,3.45:.055,4.0:.075,4.5:.07,5.0:.06,5.6:.08,6:.10,7:.11,8:.09,9:.055,10:.05,11:.045,30:.045})
R_B    = tab({0:.05,.3:.3,.6:.5,1.42:.6,2.45:.5,3.45:.35,4:.25,4.5:.2,5:.2,5.6:.22,6:.3,7:.45,8:.8,10:1.5,11:2.0,30:2.0})
# K: foot of the canopy (lower edge of the cab side panes), behind the cab the roof shoulder
Y_K    = tab({0:0,.05:.12,.15:.21,.3:.29,.6:.38,1.0:.42,1.42:.40,2.45:.40,3.45:.53,4.0:.57,4.5:.61,5.0:.72,5.6:.85,6.0:.935,7:1.12,8:1.36,9:1.52,
              10:1.61,11:1.645,30:1.645})
DZ_K   = tab({0:0,.05:.005,.15:.01,.3:.015,.6:.015,1.0:.025,1.42:.045,2.45:.11,3.45:.205,4.0:.235,4.5:.23,5.0:.34,5.6:.46,6.0:.52,7:.35,8:.25,
              9:.155,10:.11,11:.085,30:.085})
Z_K    = lambda d: Z_TOP(d)-DZ_K(d)
R_K    = tab({0:.05,.3:.3,1:.6,2.45:.6,3.45:.5,4:.4,5:.4,6:.4,7:.4,8:.45,9:.35,10:.30,30:.30})
# F: concave fold between the fuselage flank and the wing (the blue leaf of the livery sits just above it)
Y_F    = tab({0:0,.05:.19,.15:.34,.3:.47,.6:.62,1.0:.66,1.42:.62,2.45:.62,3.45:.80,4.0:.86,4.5:.93,5.0:1.03,5.6:1.15,6.0:1.22,7:1.39,8:1.49,9:1.56,10:1.60,30:1.60})
Z_F    = tab({0:.86,.05:1.085,.15:1.235,.3:1.365,.6:1.525,1.0:1.62,1.42:1.68,2.45:1.77,3.45:1.83,4.0:1.86,4.5:1.87,5.0:1.90,5.6:1.94,6.0:1.97,
              7:2.0,8:2.05,9:2.10,30:2.10})
R_F    = tab({0:.05,.3:.5,1:1.0,2.45:1.0,3.45:.7,4:.55,5:.5,6:.5,7:.6,30:.6})
# W: the edge. Crisp from the lamp (it is the brow above the lamp) to about d 4, softer further back, gone at the crew door
Y_W    = tab({0:0,.05:.28,.15:.48,.3:.66,.6:.86,1.0:.98,1.42:1.02,2.45:1.07,3.45:1.14,4.0:1.19,4.75:1.25,5.9:1.33,7:1.485,8:1.565,9:1.615,10:1.64,30:1.64})
Z_W    = tab({0:.86,.05:1.07,.15:1.21,.3:1.33,.6:1.465,.8:1.53,1.0:1.575,1.42:1.61,2.45:1.66,3.45:1.70,4.0:1.72,4.75:1.76,5.9:1.80,7:1.84,8:1.88,9:1.92,30:1.92})
R_W    = tab({0:.05,.05:.08,.15:.14,.3:.16,.5:.10,.7:.04,1:.03,2.5:.04,3.5:.07,4.5:.14,5.5:.25,6.5:.4,7.5:.6,30:.6})
W_NOSE = tab({0:1,6:1,7:.72,8:.38,9:.12,9.8:0,30:0})              # 1 = F and W from the tables, 0 = on the straight wall between K and Q

# head / tail lamp opening on the lower body just under the edge W (s = 0 at W, 1 at C), d0 = pointed front corner
LAMP = dict(d0=.62, d1=1.43, top=.09, lo0=.30, lo1=.54, sc=.32, k=.20, kf=.50)
def lamp_s(d):
    """upper and lower edge of the lamp opening in coordinate s; both equal outside the lamp"""
    d = np.asarray(d, float); L = LAMP; f = (d-L['d0'])/(L['d1']-L['d0']); k = L['k']; g = np.clip(f, 0, 1)
    rear = np.sqrt(np.clip(1-((g-(1-k))/k)**2, 0, 1)); lo85 = L['lo0']-(L['lo0']-L['lo1'])*(1-k)
    su = np.where(g < L['kf'], L['top']+(L['lo0']-L['top'])*np.clip(1-g/L['kf'], 0, 1)**1.35, np.where(g <= 1-k, L['top'], L['sc']-(L['sc']-L['top'])*rear))
    sl = np.where(g <= 1-k, L['lo0']-(L['lo0']-L['lo1'])*g, L['sc']+(lo85-L['sc'])*rear)
    a = np.clip((d-L['d1'])/1.0, 0, 1); sm = L['sc']+(.35-L['sc'])*a*a*(3-2*a)
    su = np.where(f <= 0, L['lo0'], np.where(f >= 1, sm, su)); sl = np.where(f <= 0, L['lo0'], np.where(f >= 1, sm, sl))
    return su, sl
wall_t = lambda s: T_KEYS[6]+(TU-T_KEYS[6])*np.asarray(s, float)

def params(kind, x):
    x = np.asarray(x, float)
    d = TIP_X-x if kind == 'lead' else np.full_like(x, 40.)
    zt = Z_TOP(d); w = HALF_W(d); s = np.clip((d-.25)/1.5, 0, 1)
    return dict(zt=zt, yb=Y_B(d), zb=zt-DROP_B(d), rb=R_B(d), yk=Y_K(d), zk=zt-DZ_K(d), rk=R_K(d), yf=Y_F(d), zf=Z_F(d), rf=R_F(d),
                yw=Y_W(d), zww=Z_W(d), rw=R_W(d), wn=W_NOSE(d), w=w, zw=Z_WIDE(d), zs=Z_S(d), ys=w*F_S(d), zlo=Z_BOT(d), ylo=w*F_B(d),
                m=1-s*s*(3-2*s), zq=Z_Q(d), rq=R_Q(d))

def _fillet(pts, radii, narc=24):
    """rounded polyline -> list of (tag, i, points): ('seg', i) straight part starting at vertex i, ('arc', i) fillet at vertex i"""
    pts = [np.asarray(p, float) for p in pts]
    keep = [pts[0]]; rr = [radii[0]]; idx = [0]
    for j, (p, r) in enumerate(zip(pts[1:], radii[1:]), 1):
        if np.linalg.norm(p-keep[-1]) > 1e-6: keep.append(p); rr.append(r); idx.append(j)
    pts, radii = keep, rr; n = len(pts)
    if n < 2: return [('seg', 0, np.array([pts[0], pts[0]]))]
    seg = [pts[i+1]-pts[i] for i in range(n-1)]; L = [np.linalg.norm(s) for s in seg]; D = [s/l for s, l in zip(seg, L)]
    tang = [0.0]*n; info = [None]*n
    for i in range(1, n-1):
        th = np.arccos(np.clip(D[i-1]@D[i], -1, 1))
        if th < 2e-3 or radii[i] <= 0:
            if radii[i] > 0: tang[i] = min(.02, .2*L[i-1], .2*L[i])        # straight through: keep a short piece so the strip has a width
            continue
        tang[i] = min(radii[i]*np.tan(th/2) if th < np.pi-1e-3 else 1e9, L[i-1], L[i]); info[i] = th
    for i in range(n-1):
        tot = tang[i]+tang[i+1]
        if tot > L[i]: tang[i] *= L[i]/tot; tang[i+1] *= L[i]/tot
    info = [None if th is None else (th, tang[i]/np.tan(th/2)) for i, th in enumerate(info)]
    out = []
    for i in range(n-1):
        a = pts[i]+D[i]*tang[i]; b = pts[i+1]-D[i]*tang[i+1]
        out.append(('seg', idx[i], np.array([a, b])))
        if info[i+1] is not None:
            th, r = info[i+1]; sgn = np.sign(D[i][0]*D[i+1][1]-D[i][1]*D[i+1][0])
            ctr = b+np.array([-D[i][1], D[i][0]])*sgn*r
            a0 = np.arctan2(*(b-ctr)[::-1]); ang = np.linspace(a0, a0+sgn*th, narc)
            out.append(('arc', idx[i+1], ctr+r*np.stack([np.cos(ang), np.sin(ang)], -1)))
        elif i+1 < n-1 and tang[i+1] > 0: out.append(('arc', idx[i+1], np.array([b, pts[i+1]+D[i+1]*tang[i+1]])))
    return out

_SEG = {0: 0, 1: 0, 2: 2, 3: 4, 4: 4, 5: 6, 6: 6}; _ARC = {1: 0, 2: 1, 3: 3, 4: 4, 5: 5, 6: 6}
def _upper(p, t):
    A = np.array([0, p['zt']]); B = np.array([p['yb'], p['zb']]); K = np.array([p['yk'], p['zk']]); Q = np.array([p['w'], p['zq']]); C = np.array([p['w'], p['zw']])
    A1 = np.array([.45*p['yb'], p['zt']-.10*(p['zt']-p['zb'])]); wn = p['wn']
    F = wn*np.array([p['yf'], p['zf']])+(1-wn)*(K+.35*(Q-K)); W = wn*np.array([p['yw'], p['zww']])+(1-wn)*(K+.70*(Q-K))
    parts = _fillet([A, A1, B, K, F, W, Q, C], [0, 3.0, p['rb'], p['rk'], p['rf'], p['rw'], p['rq'], 0])
    rng = [[] for _ in range(7)]
    for tag, i, pts in parts: rng[(_ARC if tag == 'arc' else _SEG)[i]].append(pts)
    out = np.zeros((len(t), 2)); last = np.array(A, float)
    for r in range(7):
        t0, t1 = T_KEYS[r], T_KEYS[r+1]
        sel = (t > t0+1e-9) & (t <= t1+1e-9) if r > 0 else (t <= t1+1e-9)
        if not rng[r]: out[sel] = last; continue
        cur = np.vstack(rng[r])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cur, axis=0).T))]); s /= max(s[-1], 1e-12)
        f = np.clip((t[sel]-t0)/(t1-t0), 0, 1)
        out[sel, 0] = np.interp(f, s, cur[:, 0]); out[sel, 1] = np.interp(f, s, cur[:, 1]); last = cur[-1]
    return out

def section(kind, x, t):
    """y,z for stations x (N,) and parameters t (M,) or (N,M); t=0 roof centre, 1 bottom edge"""
    x = np.atleast_1d(np.asarray(x, float)); t = np.asarray(t, float)
    T = np.broadcast_to(t, (len(x), t.shape[-1])); P_ = params(kind, x)
    Y = np.zeros(T.shape); Z = Y.copy()
    for i in range(len(x)):
        p = {k: float(v[i]) for k, v in P_.items()}; ti = T[i]; up = ti <= TU
        if up.any():
            yz = _upper(p, ti[up]); Y[i, up] = yz[:, 0]; Z[i, up] = yz[:, 1]
        lo = ~up
        if lo.any():
            tl = ti[lo]; a = tl <= TS
            q1 = np.clip((tl-TU)/(TS-TU), 0, 1); q2 = np.clip((tl-TS)/(1-TS), 0, 1)
            z = np.where(a, p['zw']+(p['zs']-p['zw'])*q1, p['zs']+(p['zlo']-p['zs'])*q2)
            yb = np.where(a, p['w']-(p['w']-p['ys'])*q1**1.8, p['ys']+(p['ylo']-p['ys'])*q2)
            Q = np.clip((p['zw']-z)/max(p['zw']-p['zlo'], 1e-9), 0, 1)
            Y[i, lo] = (1-p['m'])*yb+p['m']*p['w']*np.sqrt(np.maximum(1-Q*Q, 0)); Z[i, lo] = z
    return Y, Z

def rows(up, lo=(1, 1)):
    """row parameters: rows per upper piece (see T_KEYS) and per lower piece"""
    t = [0.0]
    for r, n in enumerate(up):
        if n > 0: t += list(np.linspace(T_KEYS[r], T_KEYS[r+1], n+1)[1:])
    for (a, b), n in zip(((TU, TS), (TS, 1.0)), lo):
        if n > 0: t += list(np.linspace(a, b, n+1)[1:])
    if t[-1] < 1: t.append(1.0)
    return np.array(t)

# texture u of the whole end car: arc length in plan view, so the blunt tip gets enough texels
_d = np.concatenate([np.linspace(0, 1, 2000)**2, np.linspace(1, TIP_X+END_X, 2000)[1:]])
_a = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_d), np.diff(HALF_W(_d))))]); LEAD_ARC = _a[-1]
def x_to_u(kind, x):
    x = np.asarray(x, float)
    return np.interp(TIP_X-x, _d, _a/LEAD_ARC) if kind == 'lead' else (END_X-x)/(2*END_X)
def u_to_x(kind, u):
    return TIP_X-np.interp(u, _a/LEAD_ARC, _d) if kind == 'lead' else END_X-2*END_X*np.asarray(u, float)
arc_of_d = lambda d: np.interp(d, _d, _a)          # metres of plan arc from the tip
d_of_arc = lambda a: np.interp(a, _a, _d)

def surf(kind, x, t):
    Y, Z = section(kind, x, t); X = np.repeat(np.atleast_1d(np.asarray(x, float))[:, None], Y.shape[1], 1); return np.stack([X, Y, Z], -1)

def normals(kind, x, t):
    """outward normals by finite differences (t may be (M,) or (N,M))"""
    x = np.atleast_1d(np.asarray(x, float)); t = np.asarray(t, float); T = np.broadcast_to(t, (len(x), t.shape[-1]))
    e = 2e-4; ft = 6e-4; lo = -END_X; hi = TIP_X if kind == 'lead' else END_X
    a = surf(kind, np.clip(x+e, lo, hi), T); b = surf(kind, np.clip(x-e, lo, hi), T)
    c = surf(kind, x, np.clip(T-ft, 0, 1)); d = surf(kind, x, np.clip(T+ft, 0, 1))
    n = np.cross(d-c, b-a); l = np.linalg.norm(n, axis=-1, keepdims=True)
    n = np.where(l > 1e-10, n/np.maximum(l, 1e-12), [1., 0, 0])
    n[..., 1] = np.where(T == 0, 0, n[..., 1]); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    ref = surf(kind, x, T)-np.stack([x, 0*x, params(kind, x)['zw']], -1)[:, None]
    sg = np.sign((n*ref).sum(-1, keepdims=True)); sg[sg == 0] = 1
    return n*sg

def hit(kind, x, y):
    """point and normal of the upper shell above plan position (x, y>=0)"""
    t = np.linspace(0, TU, 500); Y, Z = section(kind, [x], t); tt = np.array([np.interp(y, Y[0], t)])
    return surf(kind, [x], tt)[0, 0], normals(kind, [x], tt)[0, 0]

def side(kind, x, z):
    """point and normal on the side (wall or lower part) at height z"""
    t = np.linspace(T_KEYS[4], 1, 500); Y, Z = section(kind, [x], t); tt = np.array([np.interp(-z, -Z[0], t)])
    return surf(kind, [x], tt)[0, 0], normals(kind, [x], tt)[0, 0]
