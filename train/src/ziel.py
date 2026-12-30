"""destination displays: Nozomi yellow, Hikari red, Kodama blue. No destination, because the same cars run in both directions.  ziel.py TEXDIR FONT"""
import sys,numpy as np
from PIL import Image,ImageDraw,ImageFont
import atlas as at
T,F=sys.argv[1:3]; K=4
for t in('n','のぞみ','NOZOMI',(255,196,0),(12,12,12)),('h','ひかり','HIKARI',(235,20,24),(255,255,255)),('k','こだま','KODAMA',(20,90,255),(255,255,255)):
    k,jp,en,bg,fg=t; x,y,w,h=at.TILES['dest_'+k]; W,H=w*K,h*K; im=Image.new('RGB',(W,H),(4,4,5)); d=ImageDraw.Draw(im); f=lambda s:ImageFont.truetype(F,int(s*H))
    d.rectangle([W*.025,H*.07,W*.52,H*.93],fill=bg); d.text((W*.2725,H*.48),jp,font=f(.50),fill=fg,anchor='mm'); d.text((W*.755,H*.33),en,font=f(.30),fill=(255,255,255),anchor='mm'); d.text((W*.755,H*.71),'新幹線',font=f(.30),fill=(255,165,40),anchor='mm')
    a=np.asarray(im,float)/255
    for n,s in(('ALBD',.45),('EMIS',1.),('COMP',None),('NORM',None)):
        I=Image.open(f'{T}/N700S_{n}.png').convert('RGB'); q=I.size[0]/at.S; X,Y,w2,h2=[int(v*q) for v in(x,y,w,h)]
        b=Image.fromarray((np.clip(a*(s or 0)+(.02 if n=='ALBD' else 0),0,1)*255).astype('u1')).resize((w2,h2),Image.LANCZOS)
        if s is None: sx,sy,_,_=[int(v*q) for v in at.TILES['dest']]; b=I.crop((sx,sy,sx+w2,sy+h2))
        I.paste(b,(X,Y)); I.save(f'{T}/N700S_{n}.png')
