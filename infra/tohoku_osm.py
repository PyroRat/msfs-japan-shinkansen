"""tohoku_osm.py LINE.json: tracks of the Tohoku Shinkansen from an Overpass answer (ways railway=rail named 新幹線 between Tokyo and Omiya, out body geom) -> data/tohoku.json"""
import json,sys
R=[]
for e in sorted(json.load(open(sys.argv[1],encoding='utf-8'))['elements'],key=lambda e:e['id']):
    t=e['tags']
    if '東北' not in t['name']: continue
    R.append(dict(n=e['nodes'],p=[[a['lon'],a['lat']] for a in e['geometry']],side=int('service' in t),layer=int(t.get('layer','0')),flag=(1 if t.get('tunnel') else 0)|(2 if t.get('bridge') else 0)))
json.dump(dict(source='© OpenStreetMap contributors, ODbL 1.0',tracks=R),open('data/tohoku.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); print(len(R),'ways')
