"""route_patch.py OLD_ROUTE MODULE.wasm OUT.wasm: puts ../drive/run/n700s_route.bin into a finished module without the SDK. Only when both routes have the same length (heights changed, not nodes or stations)."""
import sys
o,w=(open(f,'rb').read() for f in sys.argv[1:3]); n=open('../drive/run/n700s_route.bin','rb').read(); assert len(o)==len(n) and w.count(o)==1; open(sys.argv[3],'wb').write(w.replace(o,n)); print('changed bytes',sum(a!=b for a,b in zip(o,n)))
