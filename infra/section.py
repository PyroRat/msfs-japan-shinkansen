"""The line is made in sections. Every script in this folder works on one of them: SECTION=tokaido (default) or SECTION=sanyo in the environment.
A section that continues another one (join) takes over position, direction and height at the seam, the older section stays as it is."""
import os,numpy as np
NAME=os.environ.get('SECTION','tokaido'); M=111195.
ALL=dict(
 tokaido=dict(vmax=285,pre='',xml='tokaido',files=10,lat=35.1,lon=137.6,osm=('東海道新幹線',),route='../drive/route1.pkl',join=None,next='sanyo'),
 sanyo=dict(vmax=300,pre='sanyo_',xml='sanyo',files=4,lat=34.75,lon=134.7,osm=('山陽新幹線','Sany\u014d-Shinkansen','Sany\u014d Shinkansen','東海道新幹線'),route='../drive/route1_sanyo.pkl',join='line.pkl',next='hakata',
  a=(135.5045,34.7352,.0016),b=(133.9120,133.9140,34.660,34.664)),
 hakata=dict(vmax=300,pre='hakata_',xml='hakata',files=8,lat=34.15,lon=132.2,osm=('山陽新幹線','Sany\u014d-Shinkansen','Sany\u014d Shinkansen',"San'y\u014d Shinkansen",'San\u2019y\u014d-Shinkansen','博多南線・九州新幹線'),tm=True,route='../drive/route1_hakata.pkl',join='sanyo_line.pkl',next=None,
  a=(133.9200,34.6689,.0006),b=(130.4243,130.4246,33.5763,33.5766)),
 tohoku=dict(vmax=130,pre='tohoku_',xml='tohoku',files=3,lat=35.79,lon=139.70,osm=('東北新幹線',),tm=True,route=None,join=None,next=None))      # a: nodes around a point east of Shin-Osaka; b: box west of Okayama, both ends are cut later; hakata: tm=True, see below
# tohoku: Tokyo - Ueno - Omiya, a line of its own, see tohoku_line.py
# vmax: top speed in km/h; the N700S runs 285 on the Tokaido and 300 on the Sanyo line
C=ALL[NAME]; LA,LO=C['lat'],C['lon']; C0=float(np.cos(np.radians(LA)))
# metres <-> degrees. The first two sections use one scale for all latitudes. The third one runs 1.1 degrees to the south, there pieces would gape by 20 cm: it uses a transverse Mercator grid
if C.get('tm'):
    from pyproj import Transformer
    _p=f'+proj=tmerc +lat_0={LA} +lon_0={LO} +ellps=WGS84'; _f=Transformer.from_crs(4326,_p,always_xy=True).transform; _b=Transformer.from_crs(_p,4326,always_xy=True).transform
    loc=lambda P:np.stack(_f(np.asarray(P)[...,0],np.asarray(P)[...,1]),-1); geo=lambda p:np.stack(_b(np.asarray(p)[...,0],np.asarray(p)[...,1]),-1)
    turn=lambda x,y:float((lambda g:(g[0]-LO)*np.sin(np.radians(g[1])))(geo((x,y))))      # grid north to true north, degrees to add to a grid heading
else:
    loc=lambda P:np.stack([(np.asarray(P)[...,0]-LO)*C0*M,(np.asarray(P)[...,1]-LA)*M],-1); geo=lambda p:np.stack([np.asarray(p)[...,0]/C0/M+LO,np.asarray(p)[...,1]/M+LA],-1); turn=lambda x,y:0.
f=lambda n:C['pre']+n                                                               # file name of this section
uid=lambda k:'n700s/'+('' if NAME=='tokaido' else NAME+'/')+k
OVERLAP=5                                                                           # nodes of the older section that are repeated at the start of the new one

def high(q,z,br):
    """Yoshizuka, 2.5 to 1 km before Hakata: the elevation data lack the real railway bank there (streets pass below the tracks), so line.py laid the rails on the street. Heights by hand, on a viaduct. At 391.51 km between the two decks of the city motorway as the simulator draws them (measured in a screenshot: lower parapet up to 10.5 m, upper girder from 16.7 m; in reality both decks are above the line)"""
    if NAME!='hakata': return z,br
    from scipy.interpolate import PchipInterpolator; from scipy.ndimage import gaussian_filter1d as gf
    a,b=389900.,391950.; o=lambda s:float(np.interp(s,q,z)); f=PchipInterpolator([a-60,a,390500,390900,391420,391580,b,b+60],[o(a-60),o(a),10.6,10.65,11.08,11.12,o(b),o(b+60)]); m=(q>=a)&(q<=b); y=np.where(m,f(np.clip(q,a-60,b+60)),z); y=gf(y,12,mode="nearest"); w=np.clip(np.minimum(q-a,b-q)/200,0,1); w=w*w*(3-2*w); return z*(1-w)+y*w,br|m
