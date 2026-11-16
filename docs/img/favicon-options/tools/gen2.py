# Pixel Zoë favicons D/E/F, drawn from Kevan's photos (KEV-434). usage: python3 gen2.py <outdir>
# Photo notes: broad white blaze into an all-white muzzle; copper dots over each eye; big copper
# cheeks; her right side (viewer's left) is grey-blue merle, her left side and left ear mostly black;
# amber-brown eyes; big black nose; white ruff.
import sys
OUT = sys.argv[1]

def hsh(x, y, s=9):
    h = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFFFF) / 4294967295

FIXED = {'O': '#26232c', 'W': '#f4f3ef', 'C': '#c8743a', 'E': '#7a4320', 'e': '#1d120a', 'w': '#ffffff', 'N': '#1b1c21'}
def color(k, x, y):
    if k == 'M':  # blue merle: silver, slate, black flecks (zoe.ts SILVER/SLATE/MERLE)
        h = hsh(x, y); return '#2b2c34' if h < 0.25 else '#6a7381' if h < 0.55 else '#aeb6c2'
    if k == 'K':  # her dark side: black with a few HEAD-grey flecks
        h = hsh(x, y, 3); return '#2b2c34' if h < 0.82 else '#454a55'
    return FIXED[k]

def outline(rows):
    W = max(len(r) for r in rows) + 2; H = len(rows) + 2
    g = [[None] * W for _ in range(H)]
    hole = set()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == ' ': hole.add((x + 1, y + 1))
            elif ch != '.': g[y + 1][x + 1] = ch
    out = [row[:] for row in g]
    for y in range(H):
        for x in range(W):
            if g[y][x] or (x, y) in hole: continue
            if any(0 <= x + dx < W and 0 <= y + dy < H and g[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = 'O'
    return out

def svg(grid, size):
    H = len(grid); W = len(grid[0]); ox = (size - W) // 2; oy = (size - H) // 2
    r = [f'<rect x="{x + ox}" y="{y + oy}" width="1" height="1" fill="{color(k, x, y)}"/>'
         for y, row in enumerate(grid) for x, k in enumerate(row) if k]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">' + ''.join(r) + '</svg>'

# D: front, 16 grid, true to the photo's asymmetry.
D = [
    ".KK..MWWM..KK.",
    "KKKK.MWWMM.KKK",
    "KKKKMMWWWMMKKK",
    "KKCMCMWWWMCKKK",
    "KCMeEMWWWKEeKK",
    "KC.MMWWWWWM.KK",
    "KK.CCWWWWWC.KK",
    "K..CCWWWWWC..K",
    "...CWWNNNWWCC.",
    "....WWNNNWW...",
    "....WWWWWWW...",
    ".....WWWWW....",
]
# E: front, 24 grid, with her white ruff.
E = [
    "........MMWWWKK.......",
    "......MMMMWWWWKKK.....",
    "....MMMMMMWWWWKKKKK...",
    "..MMMMMMMMWWWWKKKKKKK.",
    ".MMMMMMMMWWWWWWKKKKKKK",
    "MMMMMKCCMWWWWWWKCCKKKK",
    "MMMMMwEMMWWWWWWKEwKKKK",
    "MMMMMEeMMWWWWWWKeEKKKK",
    "MMMMMMMMWWWWWWWWKKKKKK",
    "MM.CCCCWWWWWWWWWCCCC.K",
    "M..CCCCWWWWWWWWWCCCCC.",
    "...CCCWWWWNNNNWWWCCCC.",
    "...CCWWWWWNNNNWWWWCCC.",
    "....CWWWWWWNNWWWWWCC..",
    "....CCWWWWWWWWWWWWCC..",
    "...WWCCWWWWWWWWWWCCWW.",
    "..WWWWCWWWWWWWWWWCWWWW",
    ".WWWWWWWWWWWWWWWWWWWWW",
]
# F: three-quarter, 24 grid, head turned to the viewer's left like the couch photo.
F = [
    "........WWWKKKK.......",
    "......MWWWWKKKKKK.....",
    ".....MMWWWWKKKKKKKK...",
    "....MMCWWWWKCCKKKKKK..",
    "...MMwEWWWWKwEKKKKKKK.",
    "...MMEeWWWWKEeKKKKKKKK",
    "..MMMMWWWWWKKCCKKKKKKK",
    ".NNWWWWWWWWCCCCCKKKK.K",
    "NNNWWWWWWWCCCCCCCKK..K",
    ".NWWWWWWWWCCCCCCCCK...",
    "..WWWWWWWWWCCCCCCC....",
    "...WWWWWWWWWCCCCC.....",
    "....WWWWWWWWWWCC......",
    "....WWWWWWWWWWWWW.....",
    "...WWWWWWWWWWWWWWW....",
    "..WWWWWWWWWWWWWWWWW...",
]
for name, rows, size in (('d', D, 16), ('e', E, 24), ('f', F, 24)):
    assert len({len(r) for r in rows}) == 1, (name, {len(r) for r in rows})
    s = svg(outline(rows), size)
    open(f'{OUT}/zoe-pixel-{name}.svg', 'w').write(s)
    print(name, len(s))
