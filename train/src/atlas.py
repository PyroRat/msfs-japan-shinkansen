"""Layout of the shared 4096 atlas (pixels, origin top left).

Body skin: one unique strip for the front 10.2 m of the end car plus a few repeating modules
(door, blank wall, pairs of windows) that every car re-uses, so the texel density is about
300 px/m instead of 150.  Far LODs use small whole-car strips.  Everything else (parts,
lettering) sits in tiles placed by a fixed shelf packer."""
S = 4096; STRIP = 1400; PPM = 320.0; PAD = 6
ROWA, ROWB = 8, 1424
D_FRONT = 10.1985                      # unique part of the end car, metres behind the nose tip
FRONT = (6, ROWA, 3196)                # x, y, width of that strip
MODLEN = {'door': 1.04, 'blank': 1.04, 'win_std': 2.08, 'win_green': 2.32}
MODPOS = {'door': (3216, ROWA), 'blank': (3562, ROWA), 'win_std': (8, ROWB), 'win_green': (688, ROWB)}
FARW, FARH = 1000, 150
TILE_LIST = [   # name, w, h   (order matters for the packer)
 ('wheel', 512, 512), ('logo', 720, 340), ('wall', 1024, 256), ('lampin', 512, 256), ('hood', 512, 256), ('cover', 512, 256),
 ('far_lead', FARW+8, FARH+8), ('far_std', FARW+8, FARH+8), ('far_green', FARW+8, FARH+8),
 ('dest', 328, 104), ('louvre', 256, 192), ('dark', 256, 256), ('metal', 256, 256), ('frame', 256, 256), ('grey', 256, 256),
 ('insul', 128, 256), ('roofgrey', 256, 128), ('walk', 256, 128), ('tread', 256, 64), ('horn', 48, 256), ('damper', 256, 64),
 ('seat', 168, 60), ('green_mark', 136, 136), ('led_w', 128, 128), ('led_r', 128, 128), ('spring', 128, 128), ('axlebox', 128, 128),
 ('white', 128, 128), ('num_1', 112, 112), ('num_16', 112, 112), ('num_3', 112, 112), ('num_5', 112, 112), ('num_9', 112, 112),
 ('typ_1', 232, 48), ('typ_16', 232, 48), ('typ_3', 232, 48), ('typ_5', 232, 48), ('typ_9', 232, 48), ('jr', 104, 60),
 ('nosmoke', 84, 84), ('copper', 128, 64), ('rubber', 64, 64), ('black', 64, 64), ('setno', 96, 40),
 ('num_2', 112, 112), ('num_4', 112, 112), ('num_6', 112, 112), ('num_7', 112, 112), ('num_8', 112, 112), ('num_10', 112, 112), ('num_11', 112, 112), ('num_12', 112, 112), ('num_13', 112, 112), ('num_14', 112, 112), ('num_15', 112, 112)]
def _pack():
    areas = [(1444, ROWB, S-1444-4, STRIP), (4, ROWB+STRIP+16, S-8, S-(ROWB+STRIP+16)-4)]
    out = {}; ai = 0; ax, ay, aw, ah = areas[0]; x = ax; y = ay; rowh = 0
    for n, w, h in TILE_LIST:
        while True:
            if x+w > ax+aw: x = ax; y += rowh+PAD; rowh = 0
            if y+h > ay+ah:
                ai += 1; ax, ay, aw, ah = areas[ai]; x = ax; y = ay; rowh = 0; continue
            break
        out[n] = (x, y, w, h); x += w+PAD; rowh = max(rowh, h)
    return out
TILES = _pack(); TILES.update(far_tail=(4, 3100, FARW+8, FARH+8), dest_n=(4, 3300, 328, 104), dest_h=(344, 3300, 328, 104), dest_k=(684, 3300, 328, 104))      # far view of car 16, see fartail.py
def front_uv(a, t):
    """a = plan arc from the tip divided by the arc at D_FRONT (0..1)"""
    return (FRONT[0]+a*FRONT[2])/S, (FRONT[1]+t*STRIP)/S
def mod_uv(name, c, t):
    """c = metres from the front edge of the module"""
    x, y = MODPOS[name]; return (x+c*PPM)/S, (y+t*STRIP)/S
def far_uv(k, u, t):
    x, y, w, h = TILES['far_'+k]; return (x+4+u*FARW)/S, (y+4+t*FARH)/S
def tile_uv(n, a, b, m=3):
    x, y, w, h = TILES[n]; return (x+m+a*(w-2*m))/S, (y+m+b*(h-2*m))/S
if __name__ == '__main__':
    for k, v in TILES.items(): print(k, v)
