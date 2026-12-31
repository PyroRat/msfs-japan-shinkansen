"""Layout of the shared 2048 atlas for line and station models (pixels, origin top left)."""
S=2048
TILES={'track':(0,0,512,512),'conc':(512,0,512,512),'grass':(1024,0,512,512),'plat':(1536,0,512,512),'facade':(0,512,1024,512),'wall':(1024,512,512,256),
 'roof':(1536,512,512,256),'gate':(1024,768,512,256),'bore':(1536,768,256,256),'black':(1792,768,64,64),'rail':(1856,768,64,64),'metal':(1920,768,128,128),
 'white':(1792,896,128,128),'lamp':(1920,896,128,128),'kiosk':(0,1664,512,256),'soffit':(512,1664,512,256),'blue':(1024,1664,128,128),'pave':(1536,1664,512,384)}
for k in range(20): TILES[f'sign{k}']=(k%4*512,1024+k//4*128,512,128)
TILES.update(sign20=(1024,1792,512,96),sign21=(1024,1888,512,96))      # Sanyo section, painted by ipaint_add.py. Nothing may shine at the lower edge of the atlas: the texture repeats, so it would show at the upper edge of track and conc
TILES.update(roofe=(1152,1664,128,128),signe=(1280,1664,256,96),red=(1280,1760,64,32),ballast=(1792,832,128,64))      # Tokyo: roofs and signs of the Tohoku platforms, buffer stops
# margins in pixels (left, top, right, bottom) of tiles that lie beside shining ones. 16 keeps the light of the neighbour out down to mip level 4 and more (infra/glow.py checks it)
EDGE=dict(bore=(3,3,3,28),gate=(3,3,3,24),soffit=(3,20,20,3),kiosk=(3,14,3,3),facade=(3,3,3,20),roofe=(16,32,16,32),ballast=(3,3,16,16),red=(30,14,30,14))
# plain colours use only 4 x 4 pixels in the middle of their tile: far away the lamp and sign tiles beside them would otherwise bleed in and make masts glow at night
def tile_uv(n,a,b):
    x,y,w,h=TILES[n]; m=28 if n in('grass','pave') else w/2-2 if n in('metal','white','blue','rail','black','red') else 3; l,t,r,o=EDGE.get(n,(m,)*4); return (x+l+a*(w-l-r))/S,(y+t+b*(h-t-o))/S
