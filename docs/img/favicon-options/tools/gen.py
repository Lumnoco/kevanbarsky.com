# Pixel Zoë favicon variants (KEV-434 D). usage: python3 gen.py <outdir> <ingame-rows-file>
import sys
OUT, INGAME = sys.argv[1], sys.argv[2]

def hsh(x, y, s=9):
    h = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFFFF) / 4294967295

# zoe.ts palette (SILVER/SLATE/MERLE/HEAD/WHITE/COPPER/NOSE/EYE) + polly-sprites ZOE_PAL outline.
PAL = {
    'O': '#26232c', 'K': '#2b2c34', 'L': '#6a7381', 's': '#aeb6c2', 'W': '#f4f3ef', 'X': '#f3f1ec',
    'C': '#c8743a', 'R': '#b5662f', 'G': '#d9a35b', 'E': '#5a321c', 'e': '#24140a', 'N': '#1b1c21', 'w': '#ffffff', 'S': '#5b6470',
}
def merle_head(x, y):  # her darker head merle: HEAD base, black patches, slate flecks
    h = hsh(x, y)
    return '#2b2c34' if h < 0.28 else '#454a55' if h < 0.8 else '#6a7381'
def merle_body(x, y):  # ZOE_PAL.C at 1x
    h = hsh(x, y)
    return '#2a2d34' if h < 0.3 else '#7c8894' if h < 0.62 else '#a9b3bc'

def outline(rows):
    W = max(len(r) for r in rows) + 2; H = len(rows) + 2
    g = [[None] * W for _ in range(H)]
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.': g[y + 1][x + 1] = ch
    out = [row[:] for row in g]
    for y in range(H):
        for x in range(W):
            if g[y][x]: continue
            if any(0 <= x + dx < W and 0 <= y + dy < H and g[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = 'O'
    return out

def svg(grid, merle, size):
    H = len(grid); W = len(grid[0])
    ox = (size - W) / 2; oy = (size - H) / 2
    rects = []
    for y, row in enumerate(grid):
        for x, k in enumerate(row):
            if not k: continue
            c = merle(x, y) if k == 'H' or k == 'C' and merle is merle_body else PAL[k]
            if k == 'H': c = merle(x, y)
            rects.append(f'<rect x="{x + ox:g}" y="{y + oy:g}" width="1" height="1" fill="{c}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">' + ''.join(rects) + '</svg>'

# A: front face on a 16 grid (1 px = 1 px at tab size).
A = [
    "....HHWWHH....",
    "...HHHWWHHH...",
    ".KKHHHWWHHHKK.",
    "KKGKKHWWHHHGKK",
    "KGGCCHWWHCCGGK",
    "KGCeECWWCEeCGK",
    "KGCCCWWWWCCCGK",
    ".KCCWWWWWWCCK.",
    "..CWWWNNWWWC..",
    "...WWWNNWWW...",
    "...WWWWWWWW...",
    "....WWWWWW....",
]
# B: front face on a 24 grid, eye highlights and more merle.
B = [
    "......HHHHWWHHHH......",
    ".....HHHHHWWHHHHH.....",
    "....HHHHHHWWHHHHHH....",
    "..KKHHHHHHWWHHHHHHKK..",
    ".KKKKHHHHHWWHHHHHKKKK.",
    "KKGGKKKKHHWWHHHHHKGGKK",
    "KGGGKKKCHHWWHHCCCKGGGK",
    "KGGGHCCCCWWWWCCCCHGGGK",
    "KGGHCEEECWWWWCEEECHGGK",
    "KGGHCEwECWWWWCEwECHGGK",
    "KGGCCCCCWWWWWWCCCCCGGK",
    ".KGCCCCWWWWWWWWCCCCGK.",
    ".KKCCCWWWWWWWWWWCCCKK.",
    "..KCCWWWWNNNNWWWWCCK..",
    "...CWWWWWNNNNWWWWWC...",
    "...WWWWWWWNNWWWWWWW...",
    "....WWWWWWWWWWWWWW....",
    ".....WWWWWWWWWWWW.....",
    "......WWWWWWWWWW......",
]
for name, rows in (('A', A), ('B', B)):
    assert len({len(r) for r in rows}) == 1, (name, {len(r) for r in rows})

# C: her head from the in-game Polly's Escape sprite (side view, like Polly's favicon).
g = [l.rstrip('\n') for l in open(INGAME)][1:]
# head region of the 40x32 idle frame (above the body line), old outline stripped, re-outlined
sub = [''.join('.' if ch == 'O' else ('H' if ch == 'C' else ch) for ch in r[25:39]) for r in g[2:12]]
C = outline(sub)

files = {
    'zoe-pixel-a': svg(outline(A), merle_head, 16),
    'zoe-pixel-b': svg(outline(B), merle_head, 24),
    'zoe-pixel-c': svg(C, merle_body, 16),
}
for n, s in files.items():
    open(f'{OUT}/{n}.svg', 'w').write(s)
    print(n, len(s))
