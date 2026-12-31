"""hoehe_tokyo.py: rail height between Tokyo and Hamamatsucho (km 1.25 to 3.15). The survey has no viaducts, so line.py laid the rails down to the street at Shimbashi. Run after tokyo_line.py, before place.py; can be run again.
Measured from screenshots of the simulator (camera position known, own rails as reference) and the JR tracks beside ours, rail heights there: 9.4 m at 1350 m, 10.2 m at 1950 m, 7.9 m at 2600 m; from 2600 m on the bank of the JR tracks is in the elevation data (ground + 1.0 m) and agrees. Ours lies 0.3 m above them, so that no rest of the photogrammetry looks through."""
import pickle,numpy as np
from scipy.interpolate import PchipInterpolator; from scipy.ndimage import gaussian_filter1d as gf
L=pickle.load(open('line.pkl','rb')); q=L['q']; L.setdefault('z_vor',L['z'][:340].copy()); z=L['z'].copy(); z[126:340]=L['z_vor'][126:]
Q=[1000,1250,1400,1600,1800,2100,2300,2450,2600,2700,2800,2900,3000,3150,3250]; Z=[9.5,9.5,9.7,10.1,10.4,10.4,9.7,8.95,8.2,7.3,6.5,6.0,5.85,float(z[315]),float(z[325])]
f=PchipInterpolator(Q,Z); y=z.copy(); y[125:316]=f(q[125:316]); y[100:330]=gf(y[100:330],5,mode='nearest'); w=np.clip((q-1200)/60,0,1)*np.clip((3230-q)/60,0,1); z=z*(1-w)+y*w
L['z']=z; L['br']=L['br'].copy(); L['br'][125:285]=True
for d,k in enumerate(L['tr']): c=k['c'] if d==0 else q[-1]-k['c']; m=(c>1150)&(c<3300); k['z']=k['z'].copy(); k['z'][m]=np.interp(c[m],q,z)
pickle.dump(L,open('line.pkl','wb')); print('heights',{int(a):round(float(np.interp(a,q,z)),2) for a in range(1200,3301,100)},'steepest per mille',round(abs(np.diff(z[100:330])).max()*100,1))
