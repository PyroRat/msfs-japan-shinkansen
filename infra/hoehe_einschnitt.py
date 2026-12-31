"""hoehe_einschnitt.py: rail height in cuttings. line.py kept the rails above the highest ground of 25 m around, so in cuttings with bridges or steep sides (Unoki, km 14.1 to 15.6) the line lay up to 4 m above the real track bed, on a bank inside the cutting. The elevation data show the bed itself: rail = bed + 0.8 m.
Only real cuttings (ground on both sides at least 2.5 m above the bed) are touched, stations and seams stay. Run per SECTION after line.py (and hoehe_tokyo.py), before place.py; can be run again. The heights before are kept in line.pkl (z_roh)."""
import pickle,sys,numpy as np,scipy.sparse as sp,section as sec
from scipy.optimize import linprog; from scipy.ndimage import median_filter,gaussian_filter1d as gf
L=pickle.load(open(sec.f('line.pkl'),'rb')); q=L['q']; z=L['z'].copy(); br,tun=L['br'].astype(bool),L['tun'].astype(bool); n=len(q)
old=dict(L.get('z_roh',[])); 
for a,v in old.items(): z[a:a+len(v)]=v
src=open('line.py',encoding='utf-8').read(); nt={}; exec("import os,io,urllib.request,urllib.error,concurrent.futures as cf,numpy as np\nfrom PIL import Image\nSRC='gsi'\n"+src[src.index('# ---- terrain'):src.index('z0=ground(g)')],nt)
G=np.array([nt['ground'](sec.geo(L['p']+L['left']*x)) for x in(-25,-3,0,3,25)]); bed=median_filter(np.median(G[1:4],0),7); cut=(np.minimum(G[0],G[4])-bed>2.5); cut=median_filter(cut.astype(float),25)>.5; high=median_filter(z-bed,15)>2.6
free=np.ones(n,bool)
for x in L['stn']: free&=abs(q-x['c'])>420
free[:60]=free[-60:]=False; bad=cut&high&~br&~tun&free; e=np.flatnonzero(np.diff(np.r_[0,bad.astype(int),0])); R=[]
for a,b in zip(e[::2],e[1::2]):
    if b-a<12: continue
    if R and a-R[-1][1]<245: R[-1][1]=b
    else: R.append([a,b])
raw=[]; z1=z.copy()
for a,b in R:
    i0,i1=max(0,a-120),min(n,b+120); I=np.arange(i0,i1); m=len(I); on=~br[I]&~tun[I]; near=on&(z[I]-bed[I]>-.5)&(z[I]-bed[I]<6)
    tgt=np.where(near&(cut[I]|(z[I]-bed[I]<1.9)),bed[I]+.8,z[I]); w=np.where(near,np.where(cut[I],3.,1.),np.where(tun[I],.05,.4)); lo=np.where(near,bed[I]+.35,np.where(tun[I],-1e3,z[I]-2.5)); hi=np.full(m,1e4); fix=~free[I]|(np.arange(m)<4)|(np.arange(m)>=m-4); lo=np.where(fix,z[I]-1e-3,lo); hi=np.where(fix,z[I]+1e-3,np.maximum(hi,lo)); tgt=np.where(fix,z[I],tgt)
    E=sp.identity(m,dtype=float); O=sp.csr_matrix((m-1,m)); O2=sp.csr_matrix((m-2,m)); D1=sp.diags([-1.,1.],[0,1],(m-1,m)); D2=sp.diags([1.,-2.,1.],[0,1,2],(m-2,m)); g=np.maximum(.017*10,abs(np.diff(z[I]))+1e-4); c=np.maximum(100/9000,abs(np.diff(z[I],2))+1e-4); S=sp.vstack
    r=linprog(np.r_[np.zeros(m),w,w,np.full(m,40.)],A_ub=S([sp.hstack([D1,O,O,O]),sp.hstack([-D1,O,O,O]),sp.hstack([D2,O2,O2,O2]),sp.hstack([-D2,O2,O2,O2]),sp.hstack([-E,0*E,0*E,-E])]).tocsr(),b_ub=np.r_[g,g,c,c,-lo],A_eq=sp.hstack([E,-E,E,0*E]).tocsr(),b_eq=tgt,bounds=[(None if not f else v-1e-3,None if not f else v+1e-3) for f,v in zip(fix,z[I])]+[(0,None)]*(3*m),method='highs')
    if r.status: print('no solution',a*10,b*10,r.message); continue
    y=gf(r.x[:m],2,mode='nearest'); y[:4],y[-4:]=z[I][:4],z[I][-4:]; k=np.flatnonzero(near&(I>=a)&(I<b)); print(sec.NAME,'km %.2f-%.2f'%(a/100,b/100),'%.4f,%.4f'%(L['g'][a,1],L['g'][a,0]),'above the bed before',np.median((z-bed)[I[k]]).round(1),'after',np.median((y-bed[I])[k]).round(2),'lowest',(y-bed[I])[k].min().round(2),'changed',round(int((abs(y-z[I])>.1).sum())/100,2),'km, portals',[(int(t)*10,round(float(y[t-i0]-z[t]),1)) for t in np.flatnonzero(np.diff(tun.astype(int)))if i0<=t<i1],'grade',round(abs(np.diff(y)).max()*100,1)); z[I]=y
x=abs(z-z1)>1e-4; e=np.flatnonzero(np.diff(np.r_[0,x.astype(int),0])); raw=[(int(a),z1[a:b].copy()) for a,b in zip(e[::2],e[1::2])]; L['z_roh']=raw; L['z']=z
for d,k in enumerate(L['tr']): c=k['c'] if d==0 else q[-1]-k['c']; new=np.interp(c,q,z); k['z']=np.where(np.interp(c,q,np.convolve(x,np.ones(3),'same'))>0,new,k['z'])
pickle.dump(L,open(sec.f('line.pkl'),'wb'))
