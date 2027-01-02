"""Line data as compressed JSON instead of pickle, which must not be loaded from strangers.
data.py unpack   data/*.json.gz -> line.pkl, urban.pkl, ../drive/route1.pkl and the same for the two Sanyo sections and the Tohoku line (run this once after cloning)
data.py pack     the other way round, after the line was changed"""
import sys,os,json,gzip,base64,pickle,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__))); F={'line':'line.pkl','urban':'urban.pkl','route1':'../drive/route1.pkl','sanyo_line':'sanyo_line.pkl','sanyo_urban':'sanyo_urban.pkl','sanyo_route1':'../drive/route1_sanyo.pkl','over':'over.pkl','adj':'adj.pkl','sanyo_adj':'sanyo_adj.pkl','hakata_adj':'hakata_adj.pkl','buildings':'buildings.pkl','sanyo_over':'sanyo_over.pkl','sanyo_buildings':'sanyo_buildings.pkl','hakata_over':'hakata_over.pkl','hakata_buildings':'hakata_buildings.pkl','hakata_line':'hakata_line.pkl','hakata_urban':'hakata_urban.pkl','hakata_route1':'../drive/route1_hakata.pkl','tohoku_line':'tohoku_line.pkl','tohoku_urban':'tohoku_urban.pkl','tohoku_over':'tohoku_over.pkl','tohoku_adj':'tohoku_adj.pkl','tohoku_buildings':'tohoku_buildings.pkl'}
def enc(o):
    if isinstance(o,np.ndarray): return {'nd':o.dtype.str,'shape':o.shape,'b64':base64.b64encode(np.ascontiguousarray(o).tobytes()).decode()}
    if isinstance(o,np.generic): return o.item()
    if isinstance(o,dict): return {'dict':[[enc(k),enc(v)] for k,v in o.items()]}
    if isinstance(o,tuple): return {'tuple':[enc(x) for x in o]}
    if isinstance(o,list): return [enc(x) for x in o]
    assert o is None or isinstance(o,(str,int,float,bool)),type(o); return o
def dec(o):
    if isinstance(o,list): return [dec(x) for x in o]
    if not isinstance(o,dict): return o
    if 'nd' in o: return np.frombuffer(base64.b64decode(o['b64']),o['nd']).reshape(o['shape']).copy()
    return tuple(dec(x) for x in o['tuple']) if 'tuple' in o else {dec(k):dec(v) for k,v in o['dict']}
for n,f in F.items():
    if len(sys.argv)>2 and not n.startswith(sys.argv[2]): continue                     # data.py pack sanyo: only files whose name starts like that
    if sys.argv[1]=='pack': os.makedirs('data',exist_ok=True); gzip.GzipFile(f'data/{n}.json.gz','wb',9,mtime=0).write(json.dumps(enc(pickle.load(open(f,'rb')))).encode())
    else: pickle.dump(dec(json.loads(gzip.open(f'data/{n}.json.gz').read())),open(f,'wb'))
    print(n,os.path.getsize(f'data/{n}.json.gz')>>10,'KB')
