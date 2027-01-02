"""ueno_osm.py ANSWER.json: tracks, platforms, buildings and bridges at Ueno above the ground, from an Overpass answer (railway, platforms, building, building:part between 35.706 and 35.720 N, 139.770 and 139.783 E; out tags geom) -> data/ueno.json"""
import json,sys
R=dict(source='© OpenStreetMap contributors, ODbL 1.0',up=[],low=[],platforms=[],houses=[],station=[]); g=lambda a:[[round(p['lon'],7),round(p['lat'],7)] for p in a]
def lay(t):
    try: return int(t.get('layer','0').split(';')[0])
    except ValueError: return 0
for e in sorted(json.load(open(sys.argv[1],encoding='utf-8'))['elements'],key=lambda e:(e['type'],e['id'])):
    t=e['tags']; G=[g(e['geometry'])] if e['type']=='way' else [g(m['geometry']) for m in e['members'] if 'geometry' in m and m.get('role')!='inner']
    for p in G:
        if len(p)<2: continue
        if t.get('railway')=='rail' and lay(t)>=-1 and '新幹線' not in t.get('name','') and '京成' not in t.get('name',''): R['low' if lay(t)==-1 else 'up'].append(p)
        elif t.get('railway')=='platform' and t.get('ref') not in(None,'1','2') and lay(t)>=-1 and '駅' not in t.get('name','') and p[0][1]>35.7112: R['platforms'].append(dict(ref=t['ref'],level=lay(t),p=p))
        elif ('building' in t or 'building:part' in t) and p[0]==p[-1]: R['station' if t.get('building')=='train_station' or e['id']==776872950 else 'houses'].append(p)
json.dump(R,open('data/ueno.json','w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':')); print({k:len(v) for k,v in R.items()},[(x['ref'],x['level'],len(x['p'])) for x in R['platforms']])
