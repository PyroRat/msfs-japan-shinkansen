"""Targets for camera programs (drive/kamera_wasm.h): python train/kamera.py   -> community/japan-shinkansen-camera, one silent airplane object with a title for every kind of train and destination in the timetable. Run it again after a new timetable.
The model is a closed box of 20 mm. DUMMY OBJECT keeps programs that give sounds to AI aircraft away from it (AGENTS.md, Sound)."""
import os,json,struct,shutil
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); OUT='community/japan-shinkansen-camera/SimObjects/Airplanes/JST_Camera'
TYPE=['Nozomi','Hikari','Kodama','Mizuho','Sakura','Tsubame','Hayabusa','Yamabiko','Nasuno']; EMPTY=9
b=open('drive/run/n700s_route.bin','rb').read(); p=8; ST=[]
for d in range(struct.unpack_from('<i',b,4)[0]):
    k,step,ns=struct.unpack_from('<ifi',b,p); p+=12; ST.append([b[p+40*i:p+40*i+24].split(b'\0')[0].decode() for i in range(ns)]); p+=40*ns+17*k
T={'Empty train'}|{f'Doctor Yellow to {x}' for x in('Hakata','Tokyo')}
for l in open('drive/run/n700s_fahrplan.txt'):
    f=l.split()
    if not f or f[0]!='T' or int(f[3])>=EMPTY: continue
    d=int(f[2]); last=[int(x.split(':')[0]) for x in f[5:] if x[0] not in'<>' and x.count(':')==4][-1]; n,to=TYPE[int(f[3])],ST[d][last]
    T|={f'{n} {s} to {to}' for s in('E5','H5')} if d>=2 else {f'{n} to {to}'}
T=sorted(T); shutil.rmtree(OUT,ignore_errors=True); os.makedirs(OUT+'/model'); w=lambda f,t:open(f'{OUT}/{f}','w',newline='\r\n').write(t); V='[VERSION]\nmajor = 1\nminor = 0\n\n'
w('aircraft.cfg',V+'[GENERAL]\natc_type = "DUMMY OBJECT"\natc_model = "DUMMY OBJECT"\nCategory = "airplane"\neditable = 0\nicao_type_designator = "ZZZZ"\nicao_engine_type = "None"\nicao_engine_count = 0\nicao_WTC = "L"\n'+''.join(f'\n[FLTSIM.{i}]\ntitle = "Shinkansen {t}"\nmodel = ""\ntexture = ""\nsound = ""\nsoundai = ""\nui_manufacturer = "Japan Shinkansen"\nui_type = "Shinkansen"\nui_variation = "{t}"\nisAirTraffic = 0\ncanBeUsedByAITraffic = 0\nisUserSelectable = 0\n' for i,t in enumerate(T)))
w('engines.cfg',V+'[GENERALENGINEDATA]\nengine_type = 2\n')
w('flight_model.cfg',V+'''[WEIGHT_AND_BALANCE]
max_gross_weight = 5000
empty_weight = 3000
reference_datum_position = 0, 0, 0
empty_weight_cg_position = 0, 0, 0
empty_weight_pitch_moi = 50000
empty_weight_roll_moi = 20000
empty_weight_yaw_moi = 70000
empty_weight_coupled_moi = 0

[CONTACT_POINTS]
static_pitch = 0
static_cg_height = 0
gear_system_type = 1
max_number_of_points = 3
point.0 = 1, 5, 0, 0, 1600, 0, 0.5, 0, 0.5, 2, 0.4, 0, 0, 0, 0, 0, 0
point.1 = 1, -5, -5, 0, 1600, 1, 0.5, 0, 0.6, 2, 0.4, 0, 0, 2, 0, 0, 0
point.2 = 1, -5, 5, 0, 1600, 2, 0.5, 0, 0.6, 2, 0.4, 0, 0, 3, 0, 0, 0

[AIRPLANE_GEOMETRY]
wing_area = 200
wing_span = 13
wing_root_chord = 15
''')
w('model/model.cfg','[models]\nnormal=target.xml\n'); w('model/target.xml','<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1"><LODS><LOD minSize="0" ModelFile="target.gltf"/></LODS></ModelInfo>\n')
import sys; sys.path.insert(0,'train')
import numpy as np, asobo
P=[];N=[];I=[]
for a in range(3):
    for s in(-1,1):
        b,c=(a+1)%3,(a+2)%3; k=len(P)
        for u,v in((-1,-1),(1,-1),(1,1),(-1,1)): q=[0]*3; q[a],q[b],q[c]=s*.01,u*.01,v*.01; P.append(q); n=[0]*3; n[a]=s; N.append(n)
        I+=[[k,k+1,k+2],[k,k+2,k+3]]
P,N,I=np.array(P,float),np.array(N,float),np.array(I); uv=np.tile([[0,0],[1,0],[1,1],[0,1]],(6,1)).astype(float)
asobo.write(OUT+'/model/target','target',[((P,N,uv,I),dict(name='Target',pbrMetallicRoughness=dict(baseColorFactor=[0,0,0,1],metallicFactor=0,roughnessFactor=1)))])
print(len(T),'titles:',', '.join(T))
