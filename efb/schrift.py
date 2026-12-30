"""Cuts the two Noto fonts (Google Fonts, OFL) down to the characters of sprachen.json. Run after changing Japanese or Chinese texts: schrift.py <NotoSansJP[wght].ttf> <NotoSansSC[wght].ttf>"""
import sys,json,os; from fontTools import subset; from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import instantiateVariableFont as inst
os.chdir(os.path.dirname(os.path.abspath(__file__))); T=json.load(open('sprachen.json',encoding='utf-8')); names=''.join(t['name'] for t in T.values())
for src,out,l in((sys.argv[1],'tkd-jp','ja'),(sys.argv[2],'tkd-sc','zh')):
    c={ord(x) for x in json.dumps(T[l],ensure_ascii=False)+names}; f=TTFont(src); miss=[chr(x) for x in c if x>127 and x not in f.getBestCmap()]
    o=subset.Options(); o.layout_features=[]; o.hinting=False; s=subset.Subsetter(o); s.populate(unicodes=c); s.subset(f); f=inst(f,{'wght':500}); f.save(f'Assets/{out}.ttf'); print(out,len(c),'fehlt',miss,os.path.getsize(f'Assets/{out}.ttf'))
