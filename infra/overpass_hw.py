"""widths of roads and railways (as in overpass.py) and the map level of the Tohoku line"""
import json,numpy as np
HW=dict(motorway=10,motorway_link=6,trunk=9,trunk_link=6,primary=9,primary_link=6,secondary=7,secondary_link=5,tertiary=5,tertiary_link=5,residential=4,unclassified=4,living_street=4,service=3,narrow_gauge=3,monorail=3,light_rail=3,tram=3,subway=3,pedestrian=7,footway=5,steps=4,path=4)
def OWN(p,sec):
    from scipy.spatial import cKDTree
    P,V=[],[]
    for w in json.load(open('data/tohoku.json',encoding='utf-8'))['tracks']:
        x=sec.loc(np.array(w['p']))
        for a,b in zip(x[:-1],x[1:]): n=max(1,int(np.hypot(*(b-a))/5)); P+=list(a+(b-a)*np.arange(n+1)[:,None]/n); V+=[w.get('layer',0)]*(n+1)
    return np.array(V)[cKDTree(np.array(P)).query(p)[1]]
