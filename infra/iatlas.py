"""Layout of the shared 2048 atlas for line and station models (pixels, origin top left)."""
S=2048
TILES={'track':(0,0,512,512),'conc':(512,0,512,512),'grass':(1024,0,512,512),'plat':(1536,0,512,512),'facade':(0,512,1024,512),'wall':(1024,512,512,256),
 'roof':(1536,512,512,256),'gate':(1024,768,512,256),'bore':(1536,768,256,256),'black':(1792,768,64,64),'rail':(1856,768,64,64),'metal':(1920,768,128,128),
 'white':(1792,896,128,128),'lamp':(1920,896,128,128),'kiosk':(0,1664,512,256),'soffit':(512,1664,512,256),'blue':(1024,1664,128,128),'pave':(1536,1664,512,384)}
for k in range(20): TILES[f'sign{k}']=(k%4*512,1024+k//4*128,512,128)
TILES.update(sign20=(0,1920,512,128),sign21=(512,1920,512,128))      # Sanyo section, painted by ipaint_add.py
# plain colours use only 4 x 4 pixels in the middle of their tile: far away the lamp and sign tiles beside them would otherwise bleed in and make masts glow at night
def tile_uv(n,a,b):
    x,y,w,h=TILES[n]; m=28 if n in('grass','pave') else w/2-2 if n in('metal','white','blue','rail','black') else 3; return (x+m+a*(w-2*m))/S,(y+m+b*(h-2*m))/S
