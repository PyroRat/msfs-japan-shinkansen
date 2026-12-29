"""Layout of the shared 4096 atlas (pixels, origin top left)."""
S=4096; STRIP=684; PAD=8
STRIPS={'lead':8,'std':708,'green':1408}          # top row of each body strip
TILES={  # x,y,w,h
 'dark':(0,2120,512,256),'metal':(520,2120,512,256),'frame':(1040,2120,512,256),'black':(1560,2120,128,128),
 'white':(1696,2120,512,256),'rib':(2216,2120,512,256),'wheel':(2736,2120,256,256),'lens_w':(3000,2120,192,192),
 'lens_r':(3200,2120,192,192),'copper':(3400,2120,128,128),'roof':(1696,2384,512,256),'cover':(2216,2384,1024,256)}
def strip_uv(k,u,t): return (4+u*(S-8))/S,(STRIPS[k]+t*STRIP)/S
def tile_uv(n,a,b):
    x,y,w,h=TILES[n]; m=4; return (x+m+a*(w-2*m))/S,(y+m+b*(h-2*m))/S
