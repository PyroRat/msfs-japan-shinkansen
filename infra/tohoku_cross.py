"""The double crossover north of Tokyo station (trains from Omiya change to track 22 there) -> model TKD_Tokyo_Cross and scene/tohoku_cross.xml
python tohoku_cross.py MODELDIR SCENEDIR"""
import sys,uuid,numpy as np
import imodels as im,tokyo as T,imodels_ids as ids
OUT,SC=sys.argv[1:3]; F0,F1=-306.,-226.; C,X,Y=T.frame(F0,F1); sm=lambda u:u*u*(3-2*u)
def build(d):
    m=im.M(); f=np.linspace(F0,F1,{3:27,2:14,1:7,0:2}[d]); L=lambda P,z:np.c_[(P-C)@X,(P-C)@Y,np.full(len(P),z)]
    for k,(a,b) in enumerate(((23,22),(22,23))):
        o=lambda f:(lambda u:T.off(a,f)*(1-u)+T.off(b,f)*u)(sm(np.clip((f+301)/69,0,1)))
        def side(f,w): p,q=T.pts(f-1,o(f-1)),T.pts(f+1,o(f+1)); t=(q-p)/np.linalg.norm(q-p,axis=1)[:,None]; return T.pts(f,o(f))+np.c_[-t[:,1],t[:,0]]*w
        z=-.17+.01*k; im.rib(m,L(side(f,-1.5),z),L(side(f,1.5),z),'track',(0,0,1))
        if d>=3:
            for r in(-.7525,.7525): l,e=side(f,r-.035),side(f,r+.035); im.rib(m,L(l,.004),L(e,.004),'rail',(0,0,1)); im.rib(m,L(l,.004),L(l,z),'rail',(0,-1,0)); im.rib(m,L(e,.004),L(e,z),'rail',(0,1,0))
    return m
im.export('TKD_Tokyo_Cross',build,[30,10,3,.5],out=OUT)
from tokyo_line import geo; g=geo(C); h=float(np.degrees(np.arctan2(*X))%360); n='TKD_Tokyo_Cross'
open(SC+'/tohoku_cross.xml','w',newline='\n').write(f'<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n    <SceneryObject instanceId="{{{uuid.uuid5(uuid.NAMESPACE_URL,"n700s/tohoku/cross")}}}" lat="{g[1]:.9f}" lon="{g[0]:.9f}" alt="{T.ZT:.3f}" pitch="0" bank="0" heading="{h:.4f}" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(n)}" scale="1.0"/>\n    </SceneryObject>\n</FSData>\n')
