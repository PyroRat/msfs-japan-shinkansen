"""Shinagawa station: the Shinkansen building over the tracks and the whole station of the conventional lines and Keikyu beside it.
python shinagawa_models.py OUT writes the models, place.py takes positions, the area without photogrammetry and the levelled ground from here."""
import json,os,pickle,numpy as np,shapely
from shapely.ops import linemerge
HERE=os.path.dirname(os.path.abspath(__file__)); L=pickle.load(open(HERE+'/line.pkl','rb')); q=L['q']; M=111195.; LA,LO=35.1,137.6; C0=float(np.cos(np.radians(LA)))
C=next(x['c'] for x in L['stn'] if x['name']=='Shinagawa'); MOD=17; HALFLEN=MOD*12.5; NT=4                         # NT: pieces of 50 m where the side tracks join
i0=int(C/10); LO1,LA1=L['g'][i0]; e2=.00669438; _w=1-e2*np.sin(np.radians(LA1))**2                           # true metres around the station, x north, y west
MN=np.pi/180*6378137*(1-e2)/_w**1.5; ME=np.pi/180*6378137/_w**.5*np.cos(np.radians(LA1))
G2T=lambda g:np.c_[(np.asarray(g)[:,1]-LA1)*MN,-(np.asarray(g)[:,0]-LO1)*ME]; T2G=lambda t:np.c_[LO1-np.asarray(t)[:,1]/ME,LA1+np.asarray(t)[:,0]/MN]
K=slice(i0-90,i0+91); CT=G2T(L['g'][K]); QS=q[K]; _t=np.gradient(CT,axis=0); _t/=np.linalg.norm(_t,axis=1)[:,None]; LF=np.c_[-_t[:,1],_t[:,0]]; LINE=shapely.LineString(CT); ARC=np.r_[0,np.cumsum(np.hypot(*np.diff(CT,axis=0).T))]
def W(s,y):
    """plan -> true metres"""
    s,y=np.broadcast_arrays(np.asarray(s,float),np.asarray(y,float)); f=lambda a:np.interp(s,QS,a); return np.stack([f(CT[:,0])+f(LF[:,0])*y,f(CT[:,1])+f(LF[:,1])*y],-1)
def P(t):
    """true metres -> plan"""
    t=np.atleast_2d(t); a=np.array([LINE.project(shapely.Point(x)) for x in t]); s=np.interp(a,ARC,QS); return np.c_[s,((t-W(s,0))*np.c_[np.interp(s,QS,LF[:,0]),np.interp(s,QS,LF[:,1])]).sum(1)]
Z=float(np.interp(C,q,L['z']))                                                          # rail top of the Shinkansen
GND,JR=3.0,3.72                                                                       # ground, rail top of the conventional lines
# cross-section of the Shinkansen platforms: trains stop at the two inner tracks as everywhere, tracks 22 to 24 lie east of them as in reality; west there is no room for a side track
SEC=dict(west=(3.95,9.0),a=(3.95,9.0),t22=10.8,t23=15.1,b=(16.9,21.9),t24=23.7,edge=26.0,wedge=9.2); BW,BE=-9.75,26.55; S0,S1=C-HALFLEN-13,C+HALFLEN+8     # outer walls and ends of the building
# area without photogrammetry, read from the aerial photo. A house that is only partly inside becomes a stretched wall: the edge goes about 5 m beyond our own buildings where there is free space and stays 2 m away from everything that remains
AREA=[(6415,18),(6530,18),(6550,19.5),(6565,21),(6575,27),(6600,31),(6650,33),(6700,36),(6860,36),(6885,33),(6985,33),(7045,31),(7060,27),(7092,23.3),(7120,19.5),(7142,17),(7200,13.5),(7235,12),(7292,9.5)]        # east edge
WEST=[(7292,-62),(7240,-76),(7236,-140),(7200,-153),(7120,-184),(7100,-196),(7000,-199),(6939,-196),(6939,-177.5),(6916,-177.5),(6893,-181),(6870,-187.5),(6866,-194),(6845,-199),(6826,-200.5),(6807,-203),(6802,-210.3),(6762,-220.3),(6762,-168),(6674,-153),(6674,-12),(6415,-12)]
def area(): return W(*np.array([p for a,b in((AREA,1),(WEST,1)) for p in dens(a)]).T)
def dens(a):
    o=[]
    for (s,y),(s2,y2) in zip(a[:-1],a[1:]): n=max(1,int(abs(s2-s)/40)); o+=[(s+(s2-s)*k/n,y+(y2-y)*k/n) for k in range(n)]
    return o+[a[-1]]
# level ground (survey: 2.6 to 3.4 m, along the Shinkansen in the south 1.9 m); the street in the west lies higher and stays. FlattenMode pulls photogrammetry down as well, so all of it lies inside the area with room for the run-out
FLAT=[([(6594,28.5),(7060,27),(7060,-90),(7000,-122),(6900,-140),(6800,-152),(6676,-150),(6676,-10),(6594,-10)],GND),([(7060,-8),(7290,-8),(7290,-56),(7200,-88),(7060,-108)],GND),([(7060,24),(7110,18),(7200,11),(7236,9),(7236,-8),(7060,-8)],1.9)]
def flats():
    A=shapely.Polygon(area()).buffer(-2.5); return [(np.array(A.intersection(shapely.Polygon(W(*np.array(dens(f+f[:1])[:-1]).T))).exterior.coords)[:-1],h) for f,h in FLAT]
def lamps():
    """platform lights of the module (SimObjects) for this station: the lamps of the type Near, 9 m to both sides, moved so that they hang below the ceiling beside both platforms with trains instead of outside the wall"""
    s=C-HALFLEN+12.5+25*np.arange(MOD); g,a,b=T2G(W(s,3.)),W(s-5,3.),W(s+5,3.); h=np.degrees(np.arctan2(-(b-a)[:,1],(b-a)[:,0]))%360
    return [f'Shinagawa Near {la:.7f} {lo:.7f} {np.interp(x,q,L["z"])+1.65:.2f} {k:.2f}' for (lo,la),x,k in zip(g,s,h)]
# parts: name -> (s, y, height of the origin); one model each, no heading
PART={'Hall_N':(6655,8,Z),'Hall_M1':(6780,8,Z),'Hall_M2':(6860,8,Z),'Hall_C':(6935,8,Z),'Hall_S':(7010,8,Z),'Field_1':(6765,-80,JR),'Field_2':(6900,-90,JR),'Field_3':(7045,-70,JR),'Field_4':(7215,-45,JR),
 'Platforms_N':(6820,-75,JR),'Platforms_M':(6985,-75,JR),'Platforms_S':(7160,-60,JR),'Concourse':(6980,-105,JR),'East':(7000,-45,JR),'South':(7062,-88,JR),'Passages':(6950,-45,JR),'Offices':(6850,-22,JR),'Keikyu':(7000,-165,JR),'Keikyu_Hall':(7050,-165,JR),'Takanawa':(6967,-178,JR)}
def placed():
    """model name, longitude, latitude, height"""
    for n,(s,y,z) in PART.items(): g=T2G(W([s],[y]))[0]; yield 'TKD_Shinagawa_'+n,float(g[0]),float(g[1]),z
