import json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
t=open('app_vorlage.js',encoding='utf-8').read().replace("/*STRECKE*/",open('strecke.json').read()); t=t.replace("/*SPRACHEN*/",json.dumps(json.load(open("sprachen.json",encoding="utf-8")),separators=(",",":"))); t.encode('ascii'); open('ShinkansenMap.js','w',newline='\n').write(t); print(len(t))
