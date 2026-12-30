"""Puts new pixels into copies of the KTX2 files that the MSFS 2024 SDK built from the same texture sizes (header and level layout stay)."""
import struct,sys,numpy as np,texture2ddecoder as T2
from PIL import Image
def levels(b): return [struct.unpack('<3Q',b[80+24*i:104+24*i])[:2] for i in range(struct.unpack('<9I',b[12:48])[7])]
def snorm_dec(d,w,h):
    a=np.frombuffer(d,np.uint8).reshape(-1,2,8); o=[]
    for c in(0,1):
        q=a[:,c]; r0=np.maximum(q[:,0].astype(np.int8).astype(float),-127);r1=np.maximum(q[:,1].astype(np.int8).astype(float),-127); bits=sum(q[:,2+k].astype(np.uint64)<<np.uint64(8*k) for k in range(6)); idx=np.stack([(bits>>np.uint64(3*k))&np.uint64(7) for k in range(16)],1).astype(int)
        g=r0>r1; P=np.stack([r0,r1]+[np.where(g,((7-k)*r0+k*r1)/7,((5-k)*r0+k*r1)/5 if k<5 else (-127 if k==5 else 127)) for k in range(1,7)],1); v=np.take_along_axis(P,idx,1)/127
        o.append(v.reshape(h//4,w//4,4,4).swapaxes(1,2).reshape(h,w))
    return np.stack(o,-1)
def snorm_enc(img):
    h,w,_=img.shape; H,W=max(4,(h+3)//4*4),max(4,(w+3)//4*4); img=np.pad(img,((0,H-h),(0,W-w),(0,0)),'edge'); out=np.zeros((H*W//16,2,8),np.uint8)
    for c in(0,1):
        v=np.round(np.clip(img[...,c],-1,1)*127).reshape(H//4,4,W//4,4).swapaxes(1,2).reshape(-1,16); hi=v.max(1);lo=v.min(1); eq=hi==lo
        k=np.where(eq[:,None],0,np.round((hi[:,None]-v)/np.where(eq,1,hi-lo)[:,None]*7)).astype(int); ix=np.array([0,2,3,4,5,6,7,1])[k].astype(np.uint64)
        bits=np.zeros(len(v),np.uint64)
        for j in range(16): bits|=ix[:,j]<<np.uint64(3*j)
        out[:,c,0]=hi.astype(np.int8).view(np.uint8); out[:,c,1]=lo.astype(np.int8).view(np.uint8)
        for j in range(6): out[:,c,2+j]=((bits>>np.uint64(8*j))&np.uint64(255)).astype(np.uint8)
    return out.tobytes()
def bc7dec(d,w,h): return np.frombuffer(T2.decode_bc7(d,w,h),np.uint8).reshape(h,w,4)[...,[2,1,0,3]]
WT=np.array([0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64],np.float32)/64
def bc7enc(rgb):
    """BC7 mode 6 (one colour line per block, 16 steps), opaque"""
    h,w,_=rgb.shape; H,W=max(4,(h+3)//4*4),max(4,(w+3)//4*4); a=np.pad(rgb,((0,H-h),(0,W-w),(0,0)),'edge').astype(np.float32)
    B=a.reshape(H//4,4,W//4,4,3).swapaxes(1,2).reshape(-1,16,3); out=[]
    for s in range(0,len(B),65536): out.append(_enc(np.clip(np.round(B[s:s+65536]),0,255)))
    return b''.join(out)
def _enc(v):
    N=len(v); m=v.mean(1,keepdims=True); d=v-m; C=np.einsum('nij,nik->njk',d,d); ax=np.linalg.eigh(C)[1][:,:,2]; p=np.einsum('nij,nj->ni',d,ax)
    e0=m[:,0]+ax*p.min(1)[:,None]; e1=m[:,0]+ax*p.max(1)[:,None]; best=np.full(N,1e18); Q=np.zeros((N,2,3),int); I=np.zeros((N,16),int)
    for it in range(3):
        q=[np.clip(np.round((e-1)/2),0,127).astype(int) for e in(e0,e1)]                 # p bit 1 keeps alpha at 255
        r0,r1=[(k*2+1).astype(np.float32) for k in q]; P=np.floor(r0[:,None]*(1-WT[None,:,None])+r1[:,None]*WT[None,:,None]+.5)
        D=((v[:,:,None]-P[:,None])**2).sum(-1); ix=D.argmin(2); er=D.min(2).sum(1); b=er<best; best=np.where(b,er,best); Q[b]=np.stack(q,1)[b]; I[b]=ix[b]
        t=WT[ix]; A=((1-t)**2).sum(1);Bq=(t*(1-t)).sum(1);Cq=(t*t).sum(1); X=((1-t)[...,None]*v).sum(1);Y=(t[...,None]*v).sum(1); det=A*Cq-Bq*Bq; ok=det>1e-4; det=np.where(ok,det,1)     # least squares end points
        e0=np.where(ok[:,None],(Cq[:,None]*X-Bq[:,None]*Y)/det[:,None],e0); e1=np.where(ok[:,None],(A[:,None]*Y-Bq[:,None]*X)/det[:,None],e1)
    sw=I[:,0]>7; I[sw]=15-I[sw]; Q[sw]=Q[sw][:,::-1]
    lo=np.full(N,1<<6,np.uint64); pos=7; hi=np.zeros(N,np.uint64)
    f=[Q[:,k,c] for c in range(3) for k in(0,1)]+[np.full(N,127)]*2
    for x in f:
        x=x.astype(np.uint64); lo|=x<<np.uint64(pos); pos+=7
    lo|=np.uint64(1)<<np.uint64(63); hi|=np.uint64(1); pos=1                               # both p bits
    for j in range(16): hi|=I[:,j].astype(np.uint64)<<np.uint64(pos); pos+=3 if j==0 else 4
    return np.stack([lo,hi],1).astype('<u8').tobytes()
def mips(a,n,srgb=False,nrm=False):
    a=a.astype(np.float32); L=[a]
    if srgb: a=np.where(a<=10.31,a/3294.6,((a/255+.055)/1.055)**2.4)
    for _ in range(n-1):
        a=a.reshape(a.shape[0]//2,2,a.shape[1]//2,2,-1).mean((1,3))
        if nrm: a/=np.linalg.norm(a,axis=-1,keepdims=True)
        L.append(np.where(a<=.0031308,a*3294.6,(1.055*np.maximum(a,1e-9)**(1/2.4)-.055)*255) if srgb else a)
    return L
