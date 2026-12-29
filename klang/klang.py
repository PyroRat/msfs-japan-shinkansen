"""Makes every sound of the trains and stations from formulas. No recordings and no melodies of a railway company are used, all tunes were written for this project.
usage: klang.py OUTDIR   -> *.wav (24 kHz, 16 bit, mono); also renews ../drive/ton_laengen.inc
Loops (zug_rollen, zug_wind, zug_motor, zug_umrichter, zug_bremse, zug_klima, bahnhof_atmosphaere) are periodic, so they repeat without a click."""
import sys,os,wave,zlib,numpy as np
SR=24000; OUT=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT,exist_ok=True); LEN={}
T=lambda s:np.arange(int(round(s*SR)))/SR
def rng(n): return np.random.default_rng(zlib.crc32(n.encode()))
def noise(name,s,shape):
    """periodic noise with the spectrum shape(f)"""
    n=int(round(s*SR)); f=np.fft.rfftfreq(n,1/SR); r=rng(name); x=np.fft.irfft(shape(np.maximum(f,1.))*np.exp(2j*np.pi*r.random(len(f)))*(f>0),n); return x/x.std()
band=lambda lo,hi,k=2:(lambda f:1/np.sqrt((1+(lo/f)**(2*k))*(1+(f/hi)**(2*k))))
def slow(name,s,k,a):
    """periodic slow swell around 1: k components, depth a"""
    t=T(s); r=rng(name+'slow'); return 1+a*sum(np.sin(2*np.pi*(j+1)*t/s+r.random()*6.283)/np.sqrt(k) for j in range(k))
def tone(s,f,a=1.,ph=0.): f=round(f*s)/s; return a*np.sin(2*np.pi*f*T(s)+ph)          # a whole number of cycles
def put(x,y,at,g=1.):
    i=int(at*SR); n=min(len(y),len(x)-i)
    if n>0: x[i:i+n]+=g*y[:n]
def env(n,a,r): t=np.arange(n)/SR; return np.clip(t/a,0,1)*np.clip((n/SR-t)/r,0,1)
def bell(f,s=2.2,bright=1.):
    t=T(s); y=sum(g*np.exp(-t*d)*np.sin(2*np.pi*f*m*t) for m,g,d in((1,1,2.0),(2.0,.42*bright,3.2),(3.01,.20*bright,5.),(4.17,.10*bright,8.),(.5,.18,1.8))); return y*np.clip(t/.004,0,1)*np.clip((s-t)/.15,0,1)
def soft(f,s=1.2):
    t=T(s); return (np.sin(2*np.pi*f*t+.6*np.exp(-t*4)*np.sin(2*np.pi*2*f*t))+.25*np.sin(2*np.pi*2*f*t)*np.exp(-t*3))*np.exp(-t*2.4)*np.clip(t/.012,0,1)*np.clip((s-t)/.1,0,1)
N={k:i for i,k in enumerate(('C','C#','D','D#','E','F','F#','G','G#','A','A#','B'))}
def hz(n): return 440*2**((N[n[:-1]]+12*(int(n[-1])+1)-69)/12)
def hall(x,wet=.25):
    """small station hall: a few decaying echoes"""
    y=x.copy()
    for d,g in((.031,.5),(.047,.42),(.073,.34),(.109,.26),(.163,.18),(.241,.11)): k=int(d*SR); y[k:]+=wet*g*x[:-k]
    return y
def save(name,x,peak=.8,loop=False):
    x=np.asarray(x,float); x=x-x.mean()
    if not loop: k=int(.01*SR); x[:24]*=np.linspace(0,1,24); x[-k:]*=np.linspace(1,0,k)
    x=x/abs(x).max()*peak; LEN[name]=len(x)/SR
    with wave.open(f'{OUT}/{name}.wav','wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.round(x*32767).astype('<i2').tobytes())
# ---------------------------------------------------------------- train, loops
s=9.; save('zug_rollen',(noise('r1',s,band(45,240,1))*1.0+noise('r2',s,band(380,900,2))*.42+noise('r3',s,band(1500,3200,2))*.12)*slow('r',s,7,.16)+tone(s,86,.25)+tone(s,172,.12),.85,True)
save('zug_wind',noise('w1',s,lambda f:band(180,2600,1)(f)*f**-.35)*slow('w',s,9,.22)+noise('w2',s,band(2500,6500,2))*.12*slow('w2',s,13,.4),.8,True)
s=4.; save('zug_motor',tone(s,1240)+tone(s,2480,.35)+tone(s,620,.5)+tone(s,3720,.12)+tone(s,1196,.28)+tone(s,1284,.28)+noise('m',s,band(900,2400,2))*.10,.7,True)     # at full speed; the program plays it slower at lower speed
t=T(s); w=.5*np.sin(2*np.pi*.5*t); save('zug_umrichter',np.sin(2*np.pi*1047*t+w)+.45*np.sin(2*np.pi*2094*t+2*w)+.30*np.sin(2*np.pi*987*t)+.30*np.sin(2*np.pi*1107*t)+.16*np.sin(2*np.pi*3141*t)+.05*noise('u',s,band(800,4000,1)),.6,True)
s=6.; save('zug_bremse',noise('b1',s,band(500,1500,2))*.6*slow('b',s,8,.3)+tone(s,742,.55)*slow('b2',s,5,.35)+tone(s,1493,.3)*slow('b3',s,6,.5)+tone(s,2231,.14)*slow('b4',s,7,.6),.7,True)
save('zug_klima',noise('k1',s,band(120,700,1))+tone(s,100,.6)+tone(s,200,.35)+tone(s,296,.22)+noise('k2',s,band(1200,3000,1))*.25,.6,True)
# ---------------------------------------------------------------- train and gates, once
def hiss(name,s,d,lo=900,hi=7000): t=T(s); return noise(name,s,band(lo,hi,1))*np.exp(-t*d)*np.clip(t/.015,0,1)
def thud(f,s=.35): t=T(s); return np.sin(2*np.pi*f*t*(1-.35*t/s))*np.exp(-t*16)+.25*hiss('th',s,30,200,1500)
def slide(name,s): n=int(round(s*SR)); return (noise(name,s,band(250,1300,1))*.5+.25*np.sin(2*np.pi*np.cumsum(170+70*np.sin(np.pi*np.arange(n)/n))/SR))*np.sin(np.pi*np.arange(n)/n)**.6
x=np.zeros(int(2.6*SR)); put(x,hiss('d1',1.7,2.6),0); put(x,hiss('d2',.8,6,500,5000),1.55,.7); put(x,thud(70),0,.8); save('zug_druckluft',x,.75)
def door(name,notes,close):
    x=np.zeros(int(3.9*SR));
    for k,n in enumerate(notes): put(x,soft(hz(n),.55),.05+k*.24,.55)
    put(x,hiss(name+'h',.5,8),.9 if not close else 2.9,.35); put(x,slide(name,1.9),1.0,.55); put(x,thud(95 if close else 120),2.85,1.1 if close else .7); return x
save('zug_tuer_auf',door('auf',('E5','A5','E5','A5'),False),.75); save('zug_tuer_zu',door('zu',('A5','E5','A5','E5'),True),.75)
x=np.zeros(int(3.8*SR))
for k in range(4): put(x,soft(hz('B5'),.16)+.4*soft(hz('F#6'),.16),k*.28,.45)
put(x,slide('gate',2.1),1.15,.6); put(x,thud(150),3.2,.6); save('bahnsteigtuer',x,.7)
# ---------------------------------------------------------------- tunes: (note, beats); '-' is a rest
def tune(notes,beat,s,f=bell,bass=(),g=.8):
    x=np.zeros(int(s*SR)); t=0.
    for n,b in notes:
        for q in n.split('+'):
            if q!='-': put(x,f(hz(q)),t,g)
        t+=b*beat
    t=0.
    for n,b in bass:
        if n!='-': put(x,soft(hz(n),1.6),t,.45)
        t+=b*beat
    return hall(x)
save('melodie_osaka',tune([('G4',1),('B4',1),('D5',1),('E5',2),('D5',1),('B4',1),('A4',2),('B4',1),('D5',1),('G5',2),('E5',1),('D5',1),('E5',1),('A5',1),('G5+B4',4)],.36,10.6,bass=[('G3',4),('C4',3),('D4',3),('E4',3),('C4',2),('D4',3),('G3',4)]),.75)          # towards the west
save('melodie_tokio',tune([('A5',1),('F#5',1),('E5',1),('D5',2),('E5',1),('F#5',1),('B4',2),('D5',1),('E5',1),('F#5',2),('A5',1),('B5',1),('A5',1),('E5',1),('D5+F#5',4)],.365,10.7,bass=[('D4',4),('B3',3),('G3',3),('A3',3),('F#3',2),('A3',3),('D4',4)]),.75)      # towards Tokyo
CALL=[('D5',1),('G5',1),('B5',1),('D6',2)]                                            # the same call everywhere, then a short figure of the station's own
FIG=dict(tokyo='D6 B5 G5 A5 G5',shinagawa='G5 A5 B5 A5 G5',shinyokohama='E5 G5 A5 D6 B5',odawara='B5 A5 E5 G5 A5',atami='D6 E6 D6 B5 G5',mishima='A5 B5 G5 E5 D5',shinfuji='G5 D6 G6 D6 B5',shizuoka='E5 A5 G5 B5 A5',kakegawa='D5 E5 A5 G5 E5',hamamatsu='B5 D6 A5 B5 E5',
 toyohashi='A5 G5 A5 D6 G5',mikawaanjo='E5 D5 G5 B5 G5',nagoya='G5 B5 E6 D6 B5',gifuhashima='D5 A5 G5 E5 G5',maibara='B5 G5 E5 D5 G5',kyoto='A5 E5 G5 D5 E5',shinosaka='D6 A5 B5 G5 D6',shinkobe='G5 E6 D6 A5 B5',nishiakashi='E5 B5 A5 B5 G5',himeji='A5 D6 B5 E6 D6',aioi='G5 A5 E5 A5 D5',okayama='D5 G5 B5 A5 G5')
for st,f in FIG.items(): save('ansage_'+st,tune(CALL+[('-',1)]+[(n,1.2) for n in f.split()],.27,4.8,soft),.7)
save('ansage_einfahrt',tune([('G5',1),('E5',1),('G5',1),('E5',1),('C6',2),('-',1)]*2,.30,5.2,soft),.75)                                                                                                    # train arriving
save('ansage_durchfahrt',tune([('A5',.8),('A5',.8),('E6',1.4),('-',.6)]*4,.36,6.4,soft),.8)                                                                                                               # keep clear, train passes
save('ansage_tueren',tune([('E6',.5),('C6',.5)]*6,.30,2.6,lambda f:soft(f,.35)),.7)
# ---------------------------------------------------------------- station: voices without words, steps, a far bell
s=40.; r=rng('station'); x=noise('hum',s,band(70,300,1))*.35; n=len(x)
for k in range(26):                                                                   # talkers: noise in two voice bands, cut into syllables
    f1,f2=r.uniform(280,620),r.uniform(1100,2100); v=noise(f'v{k}',s,lambda f:np.exp(-((f-f1)/130)**2)+.45*np.exp(-((f-f2)/260)**2)); sy=np.clip(noise(f's{k}',s,band(1.5,5,3)),0,3)*np.clip(noise(f'p{k}',s,band(.05,.25,3))+.4,0,2); x+=v*sy*r.uniform(.08,.26)
step=np.r_[thud(180,.09)*.5,np.zeros(10)]+.0
for k in range(150): y=step*r.uniform(.15,.7); i=(int(r.random()*n)+np.arange(len(y)))%n; x[i]+=y
for at,q in((6.,'E5'),(6.5,'C5'),(24.,'E5'),(24.5,'C5')): y=hall(np.r_[soft(hz(q),1.6),np.zeros(SR//2)],.6); i=(int(at*SR)+np.arange(len(y)))%n; x[i]+=.35*y
save('bahnhof_atmosphaere',x,.7,True)
open(os.path.join(HERE,'../drive/ton_laengen.inc'),'w',newline='\n').write(''.join(f'{{"{k}",{v:.2f}}},\n' for k,v in sorted(LEN.items())))
print(len(LEN),'sounds',round(sum(LEN.values())),'s',round(sum(os.path.getsize(f'{OUT}/{k}.wav') for k in LEN)/1e6,1),'MB')
