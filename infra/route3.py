"""line.pkl -> n700s_route.bin (N7R3): as before, but with all stations: stopping node, flags (1 every train stops, 2 stopping trains use the side track), platform range along the track"""
import pickle,struct,numpy as np
L=pickle.load(open('line.pkl','rb')); END=L['q'][-1]; STEP=10.
with open('n700s_route3.bin','wb') as f:
    f.write(b'N7R3'+struct.pack('<i',2))
    for d,k in enumerate(L['tr']):
        at=lambda e:float(np.interp(e,k['c'],k['s'])); S=[]; old=dict(k['stops'])
        for x in(L['stn'] if d==0 else L['stn'][::-1]):
            e=x['c'] if d==0 else END-x['c']; node=int(round(at(e+187.5)/STEP)); assert old.get(x['name'],node)==node; S.append((x['name'],node,(x['type']=='S')|(0 if x['near'] else 2),at(e-x['mod']*12.5),at(e+x['mod']*12.5)))
        f.write(struct.pack('<ifi',len(k['s']),STEP,len(S)))
        for a,n,g,lo,hi in S: f.write(struct.pack('<16siiff',a.encode(),n,int(g),lo,hi))
        f.write(np.round(k['g'][:,1]*1e7).astype('<i4').tobytes()+np.round(k['g'][:,0]*1e7).astype('<i4').tobytes()+k['z'].astype('<f4').tobytes()+k['v'].astype('<f4').tobytes()+k['tun'].astype('u1').tobytes())
        print(S)
