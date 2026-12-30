"""Where things sit on each car: texture spans, windows, doors, lettering.  x in car coordinates
(end car: x = TIP_X - d, d measured behind the nose tip).  Dimensions from photographs of sets J1/J36:
windows 500 x 520 mm (green car 640 mm), doors 710 mm, bands 1.78-2.00 m and 1.63-1.72 m above rail."""
import numpy as np, shape as sh, atlas as at
T = sh.TIP_X
PITCH = {'lead': 1.023, 'std': 1.04, 'green': 1.16}
WIN_W = {'lead': .50, 'std': .50, 'green': .64}
WIN_Z, WIN_H = 2.305, .52                 # window centre height and height
DOOR_W, DOOR_Z0, DOOR_Z1 = .80, 1.28, 3.12
BAND = (1.78, 2.00); LINE = (1.63, 1.72)
# end car
L_WIN0, L_NWIN = 10.71, 15                # d of the first window centre
L_CREW, L_DOOR1, L_DOOR2 = 8.20, 9.17, 26.53
S_WIN0, S_NWIN, S_DOOR = 8.33, 18, (9.665, -11.69)
G_WIN0, G_NWIN, G_DOOR = 9.20, 17, (-11.69,)

TAIL = False
def variant(kind):
    """car 16 is coupled with its rear end to the rear end of car 15: its second door sits further in and it has 13 windows, otherwise
    the two doors (and the platform gates in front of them) would stand only 1.6 m apart"""
    global TAIL, L_NWIN, L_DOOR2
    TAIL = kind == 'tail'; L_NWIN, L_DOOR2 = (13, 24.515) if TAIL else (15, 26.53)
def strip_of(kind): return 'lead' if kind in ('lead', 'tail') else ('green' if kind == 'green' else 'std')

def windows(strip):
    if strip == 'lead': return [T-(L_WIN0+i*PITCH['lead']) for i in range(L_NWIN)]
    if strip == 'std': return [S_WIN0-i*PITCH['std'] for i in range(S_NWIN)]
    return [G_WIN0-i*PITCH['green'] for i in range(G_NWIN)]
def doors(strip):
    return [T-L_DOOR1, T-L_DOOR2] if strip == 'lead' else list(S_DOOR if strip == 'std' else G_DOOR)

def spans(strip):
    """front to rear: (x_front, x_rear, module, canonical start, scale).  module 'front' = unique nose strip"""
    out = []
    def blank(a, b):
        while a-b > 1e-6:
            l = min(1.04, a-b); out.append((a, a-l, 'blank', 0.0, 1.0)); a -= l
    def wins(a, n, mod, pitch, mp):
        while n > 0:
            k = min(2, n); out.append((a, a-k*pitch, mod, 0.0, mp/pitch)); a -= k*pitch; n -= k
        return a
    def door(xc): out.append((xc+.52, xc-.52, 'door', 0.0, 1.0)); return xc-.52
    if strip == 'lead':
        a = T-at.D_FRONT; out.append((T, a, 'front', 0.0, 1.0))
        a = wins(a, L_NWIN, 'win_std', PITCH['lead'], 1.04); xd = T-L_DOOR2
        blank(a, xd+.52); a = door(xd); blank(a, -sh.END_X)
    elif strip == 'std':
        a = sh.END_X; blank(a, S_DOOR[0]+.52); a = door(S_DOOR[0]); w0 = S_WIN0+PITCH['std']/2; blank(a, w0)
        a = wins(w0, S_NWIN, 'win_std', PITCH['std'], 1.04); blank(a, S_DOOR[1]+.52); a = door(S_DOOR[1]); blank(a, -sh.END_X)
    else:
        a = sh.END_X; w0 = G_WIN0+PITCH['green']/2; blank(a, w0)
        a = wins(w0, G_NWIN, 'win_green', PITCH['green'], 1.16); blank(a, G_DOOR[0]+.52); a = door(G_DOOR[0]); blank(a, -sh.END_X)
    return out

NUM = {'lead': '1', 'tail': '16', 'std': '3', 'panto': '5', 'green': '9'}
def decals(kind):
    """lettering on the side wall: (tile, x centre, z centre, width, height)"""
    s = strip_of(kind); n = NUM[kind]; num = 'num_'+n; typ = 'typ_'+n; o = []
    def label(x): o.extend([(num, x, 3.015, .25, .25), ('nosmoke', x, 2.745, .16, .16)])
    def name(x): o.extend([(typ, x+.12, 1.335, .40, .083), ('jr', x-.20, 1.335, .19, .11)])
    if s == 'lead':
        label(T-9.79); o.append(('seat', T-10.70, 3.01, .36, .12)); name(T-10.75)
        o.append(('dest', T-L_DOOR2+1.83, 2.97, .73, .215)); label(T-L_DOOR2+.61)
    elif s == 'std':
        o.append(('logo', 11.105, 2.585, 1.68, .79)); label(9.08); o.append(('dest', 8.33, 2.97, .73, .215)); name(8.33)
        o.append(('seat', -9.35, 2.96, .37, .12)); label(-11.09)
    else:
        o.append(('dest', -9.36, 2.97, .73, .215)); name(-9.36); label(-11.09); o.append(('green_mark', -10.72, 2.60, .30, .30))
        o.append(('seat', 9.20, 2.96, .37, .12))
    return o
LOUVRES = {'lead': (T-11.0, 1.2, -3.3, -5.6), 'std': (-4.3, 2.4, 4.6, -.6), 'green': (-3.9, 2.9, .4, -1.5)}
PANTO_X = -6.6
