# Zoë favicon, redrawn from IMG_5290's proportions (KEV-434 D). usage: python3 gen4.py <outdir> <previewdir>
# Flat colours, hand-placed merle flecks, no noise. 16 grid so 32 px doubles cleanly.
import sys
OUT, PREV = sys.argv[1], sys.argv[2]
PAL = {
    'O': '#26232c',  # outline (sprite outline colour)
    'M': '#9aa8b8',  # blue merle, flat
    'm': '#6a7381',  # slate merle fleck
    'k': '#2b2c34',  # black merle fleck
    'K': '#2b2c34',  # black ear
    'G': '#d49a5e',  # tan ear fringe
    'C': '#c8743a',  # copper brows and cheeks
    'W': '#f4f3ef',  # blaze, muzzle
    'e': '#1d120a',  # eye (near-black brown)
    'N': '#1b1c21',  # nose
    'n': '#55565e',  # nose shine
    'p': '#e48f9a',  # tongue
    'd': '#3b2a26',  # mouth line
}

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

def place(g, size=16):
    H = len(g); W = len(g[0]); ox = (size - W) // 2; oy = (size - H) // 2
    return [(x + ox, y + oy, PAL[k]) for y, row in enumerate(g) for x, k in enumerate(row) if k]

def svg(px, size=16):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">' + \
        ''.join(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{c}"/>' for x, y, c in px) + '</svg>'

def silhouette(px, size=16):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">' + \
        ''.join(f'<rect x="{x}" y="{y}" width="1" height="1" fill="#222"/>' for x, y, c in px) + '</svg>'

# Front: narrow domed crown, ears flare out to eye level, tapering muzzle, big nose, tongue.
FRONT = [
    "....MMWWMM....",
    "...MmMWWMkM...",
    ".KK.MMWWMM.KK.",
    "KKGMCMWWMCMGKK",
    "KKGMeMWWMeMGKK",
    "KKGCMMWWMMCGKK",
    ".KKCCWWWWCCKK.",
    "..K.CWWWWC.K..",
    "....WWNNWW....",
    "....WWnNWW....",
    ".....dppd.....",
    "......pp......",
]
# Side: facing right like Polly's favicon. Ear hangs behind the eye, snout out to a black nose.
SIDE = [
    "...MMMM.......",
    "..MmMMMWW.....",
    ".KKMMMMWW.....",
    "KKKMCMMWWW....",
    "KGKMeMCWWWWW..",
    "KGKMMCCWWWWWNN",
    ".KKMCCCWWWWWNN",
    "..KMCCCWWWWdd.",
    "...MCCWWWWpp..",
    "...MWWWWWWp...",
    "..MWWWWWWW....",
    ".MWWWWWWWW....",
]
for name, rows in (('front', FRONT), ('side', SIDE)):
    assert len({len(r) for r in rows}) == 1, (name, [len(r) for r in rows])
    px = place(outline(rows))
    open(f'{OUT}/zoe-pixel-{name}.svg', 'w').write(svg(px))
    open(f'{PREV}/sil-{name}.svg', 'w').write(silhouette(px))
    print(name)
