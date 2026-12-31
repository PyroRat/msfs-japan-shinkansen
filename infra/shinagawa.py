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
AREA=[(6415,24),(6600,28),(6700,31),(6800,34),(6870,33),(6885,30),(6985,29.5),(7060,29),(7100,21),(7200,16),(7292,11)]        # east edge of the area without photogrammetry
WEST=[(7292,-62),(7240,-76),(7236,-140),(7200,-153),(7120,-184),(7100,-196),(7000,-199),(6992,-194),(6930,-193),(6900,-192),(6800,-213.5),(6762,-222),(6762,-172),(6690,-157),(6690,-12),(6415,-12)]
def area(): return W(*np.array([p for a,b in((AREA,1),(WEST,1)) for p in dens(a)]).T)
def dens(a):
    o=[]
    for (s,y),(s2,y2) in zip(a[:-1],a[1:]): n=max(1,int(abs(s2-s)/40)); o+=[(s+(s2-s)*k/n,y+(y2-y)*k/n) for k in range(n)]
    return o+[a[-1]]
FLAT=[(6594,28.5),(7060,27),(7075,-90),(7000,-122),(6900,-140),(6800,-152),(6700,-152),(6700,-22),(6594,-12)]; FLAT2=[(7060,26),(7110,18),(7200,14),(7236,13),(7240,-9),(7290,-9),(7290,-56),(7200,-88),(7075,-108)]      # ground made level; the street in the west lies higher and stays
def flats(): return [(W(*np.array(dens(f+f[:1])[:-1]).T),GND) for f in(FLAT,FLAT2)]
# parts: name -> (s, y, height of the origin); one model each, no heading
PART={'Hall_N':(6655,8,Z),'Hall_M1':(6780,8,Z),'Hall_M2':(6860,8,Z),'Hall_C':(6935,8,Z),'Hall_S':(7010,8,Z),'Field_1':(6765,-80,JR),'Field_2':(6900,-90,JR),'Field_3':(7045,-70,JR),'Field_4':(7215,-45,JR),
 'Platforms_N':(6820,-75,JR),'Platforms_M':(6985,-75,JR),'Platforms_S':(7160,-60,JR),'Concourse':(6980,-105,JR),'East':(7000,-45,JR),'South':(7062,-88,JR),'Passages':(6950,-45,JR),'Offices':(6850,-22,JR),'Keikyu':(7000,-165,JR),'Keikyu_Hall':(7050,-165,JR),'Takanawa':(6967,-178,JR)}
def placed():
    """model name, longitude, latitude, height"""
    for n,(s,y,z) in PART.items(): g=T2G(W([s],[y]))[0]; yield 'TKD_Shinagawa_'+n,float(g[0]),float(g[1]),z
