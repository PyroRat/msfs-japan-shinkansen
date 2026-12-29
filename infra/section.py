"""The line is made in sections. Every script in this folder works on one of them: SECTION=tokaido (default) or SECTION=sanyo in the environment.
A section that continues another one (join) takes over position, direction and height at the seam, the older section stays as it is."""
import os,numpy as np
NAME=os.environ.get('SECTION','tokaido'); M=111195.
ALL=dict(
 tokaido=dict(vmax=285,pre='',xml='tokaido',files=10,lat=35.1,lon=137.6,osm=('東海道新幹線',),route='../drive/route1.pkl',join=None,next='sanyo'),
 sanyo=dict(vmax=300,pre='sanyo_',xml='sanyo',files=4,lat=34.75,lon=134.7,osm=('山陽新幹線','Sany\u014d-Shinkansen','Sany\u014d Shinkansen','東海道新幹線'),route='../drive/route1_sanyo.pkl',join='line.pkl',next=None,
  a=(135.5045,34.7352,.0016),b=(133.9120,133.9140,34.660,34.664)))      # a: nodes around a point east of Shin-Osaka; b: box west of Okayama, both ends are cut later
# vmax: top speed in km/h; the N700S runs 285 on the Tokaido and 300 on the Sanyo line
C=ALL[NAME]; LA,LO=C['lat'],C['lon']; C0=float(np.cos(np.radians(LA)))
f=lambda n:C['pre']+n                                                               # file name of this section
uid=lambda k:'n700s/'+('' if NAME=='tokaido' else NAME+'/')+k
OVERLAP=5                                                                           # nodes of the older section that are repeated at the start of the new one
