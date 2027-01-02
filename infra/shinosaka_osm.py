"""Tracks, platforms and neighbouring houses at Shin-Osaka from OpenStreetMap (ODbL) -> data/shinosaka.json   (run only for new map data)"""
import json,urllib.request,xml.etree.ElementTree as X,numpy as np
N,W={},{}
for la in(34.7295,34.7330,34.7365):                                # the server gives at most 50000 points at once
    for lo in(135.4920,135.4960,135.5000,135.5040,135.5080):
        r=urllib.request.Request(f'https://api.openstreetmap.org/api/0.6/map?bbox={lo},{la},{lo+.004},{la+.0035}',headers={'User-Agent':'station-geometry/1.0'})
        for e in X.fromstring(urllib.request.urlopen(r,timeout=90).read()):
            if e.tag=='node': N[e.get('id')]=(float(e.get('lon')),float(e.get('lat')))
            if e.tag=='way': W[e.get('id')]=({t.get('k'):t.get('v') for t in e.findall('tag')},[n.get('ref') for n in e.findall('nd')])
shin,jr,pf,hs=[],[],[],[]
for i,(t,n) in sorted(W.items()):
    p=[[round(v,7) for v in N[k]] for k in n if k in N]; l=int(t.get('layer','0').split(';')[0]) if t.get('layer','0').lstrip('-')[:1].isdigit() else 0
    if len(p)<2: continue
    if t.get('railway')=='rail' and l>=0 and not t.get('tunnel'): (shin if '新幹線' in t.get('name','') else jr).append(dict(name=t.get('name',''),layer=l,service=t.get('service',''),ref=t.get('railway:track_ref',''),p=p))
    elif t.get('railway')=='platform' and l>=0: pf.append(dict(ref=t.get('ref',''),level=l,name=t.get('name',''),p=p))
    elif 'building' in t and 'building:part' not in t and n[0]==n[-1]: hs.append(dict(name=t.get('name',''),h=t.get('height',''),n=t.get('building:levels',''),p=p))
json.dump(dict(source='© OpenStreetMap contributors, ODbL 1.0',shin=shin,jr=jr,platforms=pf,houses=hs),open('data/shinosaka.json','w'),ensure_ascii=False,separators=(',',':')); print(len(shin),len(jr),[(x['ref'],x['level']) for x in pf],len(hs))
