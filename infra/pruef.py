"""Checks scenery, models and track without the simulator: python infra/pruef.py   (needs numpy, exit code 1 on errors)"""
import os,re,sys,glob,json,struct,collections,xml.etree.ElementTree as E,numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); P='sdk-project/PackageSources/'; bad=[]
def check(ok,*t):
    if not ok: bad.append(t); print('ERROR',*t)
# --- models: every LOD is there, one primitive, buffer long enough
guid={}
for f in glob.glob(P+'modelLib/*.xml'):
    t=open(f,encoding='utf-8').read(); m=re.search(r'guid="\{?([^"}]+)',t); check(m and m[1].lower() not in guid,'guid missing or used twice',f); guid[m[1].lower() if m else f]=f
    for x in re.findall(r'ModelFile="([^"]+)"',t):
        check(os.path.exists(P+'modelLib/'+x),'LOD missing',f,x)
        if not os.path.exists(P+'modelLib/'+x): continue
        g=json.load(open(P+'modelLib/'+x)); check(len(g['meshes'])==1 and len(g['meshes'][0]['primitives'])==1,'more than one primitive',x)
        for b in g['buffers']: q=P+'modelLib/'+b['uri']; check(os.path.exists(q) and os.path.getsize(q)>=b['byteLength'],'buffer',x)
# --- scenery: known models, no id twice
ids=collections.Counter(); n=0
for f in sorted(glob.glob(P+'scene/*.xml')):
    for o in E.parse(f).getroot():
        n+=1
        if o.tag=='SceneryObject': ids[o.get('instanceId')]+=1; g=o.find('LibraryObject').get('name').strip('{}').lower(); check(g in guid,'unknown model',f,g)
        else: ids[[a.get('value') for a in o.iter('Attribute') if a.get('name')=='UniqueGUID'][0]]+=1
check(max(ids.values())==1,'id used twice',[k for k,v in ids.items() if v>1][:3])
# --- track: node spacing, height steps, stations
b=open('drive/run/n700s_route.bin','rb').read(); assert b[:4]==b'N7R4'; p=8; names=[]
for d in range(struct.unpack_from('<i',b,4)[0]):
    k,step,ns=struct.unpack_from('<ifi',b,p); p+=12; st=[struct.unpack_from('<24siiff',b,p+40*i) for i in range(ns)]; p+=40*ns
    la,lo=[np.frombuffer(b,'<i4',k,p+4*k*i)/1e7 for i in(0,1)]; z,v=[np.frombuffer(b,'<f4',k,p+4*k*i) for i in(2,3)]; p+=17*k
    w=np.hypot(np.diff(la),np.diff(lo)*np.cos(np.radians(la[:-1])))*111195; check(.97*step<w.min() and w.max()<1.03*step,'node spacing',d,w.min(),w.max()); check(abs(np.diff(z)).max()<.35,'height step',d,abs(np.diff(z)).max())
    if d in(0,2): names+=[s[0].strip(b'\0').decode() for s in st][d//2:]                     # station numbers of module and EFB app: Tokyo - Hakata, then Ueno and Omiya
    check(all(0<=s[1]<k for s in st) and [s[1] for s in st]==sorted(s[1] for s in st),'station nodes',d); print('track',d,k,'nodes',ns,'stations, top speed',round(float(v.max())*3.6),'km/h')
check(p==len(b),'route file length',p,len(b)); app=[x[0] for x in json.load(open('efb/strecke.json'))['s']]; check(app==names,'stations of the EFB app differ')
print(n,'scenery entries,',len(guid),'models:',f'{len(bad)} errors' if bad else 'all fine'); sys.exit(bool(bad))
