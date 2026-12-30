"""far view of car 16: that of car 1 with the rear door 2.015 m further in and two windows less.  fartail.py TEXDIR"""
import sys,numpy as np
from PIL import Image
import atlas as at, shape as sh
d_=lambda x:sh.TIP_X-sh.u_to_x('lead',np.clip((x-3.5)/at.FARW,0,1)); T=sys.argv[1]; Image.MAX_IMAGE_PIXELS=None
for t in('ALBD','COMP','EMIS','NORM'):
    im=Image.open(f'{T}/N700S_{t}.png').convert('RGB'); a=np.asarray(im).copy(); f=len(a)/at.S; x,y,w,h=at.TILES['far_lead']; X,Y,_,_=at.TILES['far_tail']
    n=int(w*f); m=int(h*f); src=a[int(y*f):int(y*f)+m,int(x*f):int(x*f)+n]; d=d_((np.arange(n)+.5)/f); q=np.arange(n); s=d+2.015; blank=int(np.argmin(abs(d-25.7)))
    c=np.where(d<23.6,q,np.where(d<25.2,np.interp(s,d,q).round().astype(int),blank)); a[int(Y*f):int(Y*f)+m,int(X*f):int(X*f)+n]=src[:,c]; Image.fromarray(a).save(f'{T}/N700S_{t}.png')
