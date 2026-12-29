import pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.fs as fs,pickle
L=pickle.load(open('line.pkl','rb')); f=pc.field
S=fs.S3FileSystem(anonymous=True,region='us-west-2')
D=ds.dataset('overturemaps-us-west-2/release/2026-12-16.0/theme=base/type=infrastructure/',filesystem=S,format='parquet')
e=None
for x in L['stn']:
    a,b=L['g'][int(x['c']/10)]; q=(f('bbox','xmin')>a-.007)&(f('bbox','xmin')<a+.007)&(f('bbox','ymin')>b-.006)&(f('bbox','ymin')<b+.006); e=q if e is None else e|q
t=D.to_table(columns=['names','subtype','class','geometry'],filter=(f('bbox','xmin')>135.4)&(f('bbox','xmin')<139.9)&(f('bbox','ymin')>34.6)&(f('bbox','ymin')<35.8)&e)
r=[((o['names'] or {}).get('primary'),o['subtype'],o['class'],o['geometry']) for o in t.to_pylist()]
print(len(r)); pickle.dump(r,open('plat.pkl','wb'))
