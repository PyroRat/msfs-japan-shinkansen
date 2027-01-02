"""Platform gates of N700S, E5 and H5 at all tracks beside the running tracks: tracks 14 to 16, 19, 20 and 23 of Tokyo, 24 of Shinagawa, the unused ones of Omiya and the side tracks of the stations with platforms between side and running track -> scene/gates.xml
python gates.py SCENE   (after route3.py and ../fahrplan/gleise.py). Running tracks: place.py and tohoku_gates.py; Shin-Osaka and Hakata: shinosaka.py, hakata.py.
The pieces stand exactly where the module puts the moving leaves (initGates in drive/engine.cpp, pose() is the same here): in the direction that has the platform on its left. Check: TORE=file node modul/fahrplan_test.mjs ..."""
import sys,os,struct,uuid,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/../fahrplan')
import gleise as G, imodels_ids as ids, tokyo as T
from tokyo_line import loc
RAD=np.pi/180; K=1/6371008.8/RAD; OFF={1:15.75,2:2.15,3:-2.15,4:-15.75,5:23.7}; X=[]
W={}; b=open(HERE+'/../drive/run/n700s_gleise.bin','rb').read(); o=8
for _ in range(struct.unpack_from('<i',b,4)[0]): d,g,f,k=struct.unpack_from('<4i',b,o); o+=16; W[d,g]=(f,*[np.frombuffer(b,t,k,o+4*k*i)*c for i,(t,c) in enumerate((('<i4',1e-7),('<i4',1e-7),('<f4',1.)))]); o+=12*k
def line(d,st,tk):
    """-> pose(s): longitude, latitude, height, heading of a car on this track"""
    t=G.T[d]; la,lo,z=t['la'].copy(),t['lo'].copy(),t['z'].astype(float).copy(); off=0.; T_=195. if tk==5 else 150.
    if (d,tk) in W: f,a,b_,h=W[d,tk]; la[f:f+len(a)]=a; lo[f:f+len(a)]=b_; z[f:f+len(a)]=h
    elif tk<14: off=(-OFF[tk] if d==1 else OFF[tk])-2.15
    i=np.arange(t['n'])*10.; at=lambda s:(np.interp(s,i,la),np.interp(s,i,lo),np.interp(s,i,z)); sm=lambda x:x*x*(3-2*x)
    side=lambda s:off*(1-sm(np.clip(max(st[3]-s,s-st[4],0)/T_,0,1)))
    def pose(s,half=8.75):
        la1,lo1,z1=at(s+half); la2,lo2,z2=at(s-half); p,q=side(s+half),side(s-half); c=np.cos(la1*RAD); x,y=(lo1-lo2)*c,la1-la2; h=np.hypot(x,y); la1+=p*x/h*K; lo1-=p*y/h*K/c; la2+=q*x/h*K; lo2-=q*y/h*K/c; m=(la1+la2)/2
        return (lo1+lo2)/2,m,(z1+z2)/2,np.degrees(np.arctan2((lo1-lo2)*np.cos(m*RAD),la1-la2))%360
    return pose
def put(name,key,p):
    X.append(f'    <SceneryObject instanceId="{{{uuid.uuid5(uuid.NAMESPACE_URL,"n700s/gates/"+key)}}}" lat="{p[1]:.9f}" lon="{p[0]:.9f}" alt="{p[2]:.3f}" pitch="0" bank="0" heading="{p[3]:.4f}" altitudeIsAgl="FALSE" snapToGround="FALSE" imageComplexity="VERY_SPARSE">\n        <LibraryObject name="{ids.gid(name)}" scale="1.0"/>\n    </SceneryObject>\n')
_f=np.arange(T.F[0],T.F[-1],.5)
def row(d,st,tk,n,pre):
    pose=line(d,st,tk); s0=st[1]*10.; back=(n-1)*25.
    if st[0]=='Tokyo':
        a=next(x for x in T.PLAT if tk in x[:2]); P=T.pts(_f,T.off(tk,_f))
        on=lambda s:(lambda q:a[2]<=_f[np.hypot(*(P-loc(q[:2])).T).argmin()]<=a[3])(pose(s))
    else: on=lambda s:st[3]-.1<=s<=st[4]+.1
    assert on(s0+8) and on(s0-back-8),(st[0],tk)
    for c in range(n): put(f'TKD_Gate_Fixed_{pre}{c+1:02d}',f'{st[0]}/{tk}/{c}',pose(s0-25*c))
    for sg,x in((1,s0+8),(-1,s0-back-8)):
        while True:
            g=next((g for g in range(12,0,-1) if on(x+sg*g)),0); g=10 if g==12 and on(x+sg*16) else g
            if not g: break
            put(f'TKD_Gate_End_{g:02d}',f'{st[0]}/{tk}/{sg}/{x:.0f}',pose(x+sg*g/2,5.)); x+=sg*g
    print(st[0],'track',tk,'direction',d,'fence',round(x-s0+back+8,1),'m behind the train')
def omiya():
    """closed gates at the tracks of Omiya where no train of the module stops: 13, 15, 16 and 18 (14 and 17: tohoku_gates.py)"""
    import omiya as S,shapely; q=np.arange(-185.,256.); Y=np.array([sorted(p.y for a in S.SHIN for p in S.G(a.intersection(shapely.LineString([(s,-60),(s,60)]))) if p.geom_type=='Point') for s in q]); assert Y.shape[1]==6
    for i,tk,pf in((0,13,'13;14'),(2,15,'15;16'),(3,16,'15;16'),(5,18,'17;18')):
        b=next(g for r,g in S.SPF if r==pf).bounds; x,end=b[0]+2,b[2]-2; sg=1 if tk%2 else -1; f=lambda s:S.T2G(S.W([s],[np.interp(s,q,Y[:,i])]))[0]      # odd tracks: platform to the west, left of a train to the north
        while end-x>=1:
            g=int(min(10,end-x)); u,v=f(x+g),f(x); m=(u+v)/2; put(f'TKD_Gate_End_{g:02d}',f'Omiya/{tk}/{x:.0f}',(m[0],m[1],S.Z,np.degrees(np.arctan2(sg*(u[0]-v[0])*np.cos(m[1]*RAD),sg*(u[1]-v[1])))%360)); x+=g
        print('Omiya track',tk,'closed')
if __name__=='__main__':
    for d in(0,1):
        for st in G.T[d]['st']:
            if st[0]=='Tokyo': [row(d,st,tk,16,'') for tk in((14,16),(15,19))[d]]
            elif st[0]=='Shinagawa': d==1 and row(d,st,5,16,'')
            elif not st[2]&2 and st[0] not in('Shin-Osaka','Hakata','Shin-Kobe'): row(d,st,4 if d==0 else 1,16,'')
    for d,tk,pre in((2,23,'O'),(3,20,'T')): row(d,next(s for s in G.T[d]['st'] if s[0]=='Tokyo'),tk,10,pre)
    omiya(); open(sys.argv[1]+'/gates.xml','w',newline='\n').write('<?xml version="1.0" encoding="utf-8"?>\n<FSData version="9.0">\n'+''.join(X)+'</FSData>\n'); print(len(X),'pieces')
