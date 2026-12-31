"""Optional EFB app package. mkefb.py <outdir> <version>"""
import os,sys,shutil,json
OUT,V=sys.argv[1:3]; N='japan-shinkansen-efb-map'; P=f'{OUT}/{N}'; A='html_ui/efb_ui/efb_apps/ShinkansenMap'; shutil.rmtree(P,ignore_errors=True); os.makedirs(f'{P}/{A}/Assets')
F=['ShinkansenMap.js','ShinkansenMap.css','Assets/app-icon.svg','Assets/doctor-yellow.png','Assets/doctor-yellow-front.png',*[f'Assets/dy-rank-{i}.svg' for i in range(6)],*[f'Assets/tkd-{l}{b}.ttf' for l in ('jp','sc') for b in ('','-bold')],'Assets/FONT-LICENSE.txt']; [shutil.copy('efb/'+f,f'{P}/{A}/{f}') for f in F]
S={f:os.path.getsize(f'{P}/{A}/{f}') for f in F}; w=lambda f,d:open(f'{P}/{f}','w',newline='\r\n').write(json.dumps(d,indent=2))
w('layout.json',dict(content=[dict(path=f'{A}/{f}',size=S[f],date=134429680000000000) for f in F]))
w('manifest.json',{'dependencies':[],'content_type':'MISC','title':'Japan Shinkansen Live Map (EFB app)','manufacturer':'','creator':'Japan Shinkansen Project','package_version':V,'minimum_game_version':'1.9.37','minimum_compatibility_version':'8.11.0.236','package_order_hint':'MISC','release_notes':{'neutral':{'LastUpdate':'','OlderHistory':''}},'total_package_size':str(sum(S.values())).zfill(20)})
