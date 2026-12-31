"""route_patch.py OLD_ROUTE OLD_LAMPS MODULE.wasm OUT.wasm: puts ../drive/run/n700s_route.bin and n700s_bahnhof.txt into a finished module without the SDK.
Only when both routes have the same length (heights and positions changed, not the number of nodes or stations) and the text is not longer than before; it is filled up with a comment."""
import sys
R=lambda f:open(f,'rb').read(); o,t,w=map(R,sys.argv[1:4]); n=R('../drive/run/n700s_route.bin'); m=R('../drive/run/n700s_bahnhof.txt'); assert len(o)==len(n) and w.count(o)==1 and w.count(t)==1; k=len(t)-len(m); assert k==0 or k>2,k
if k: m+=b'#'+b' '*(k-2)+b'\n'
r=w.replace(o,n).replace(t,m); assert len(r)==len(w); open(sys.argv[4],'wb').write(r); print('changed bytes route',sum(a!=b for a,b in zip(o,n)),'lamps',sum(a!=b for a,b in zip(t,m)),'filled',k)
