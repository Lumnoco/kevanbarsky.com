# D with more blue merle on both sides (KEV-434). usage: python3 gen3.py <outdir>
import sys, importlib.util
spec = importlib.util.spec_from_file_location('g2', sys.argv[0].replace('gen3.py', 'gen2.py'))
OUT = sys.argv[1]
sys.argv = [sys.argv[0], '/dev/null/x']  # gen2 writes on import; point it nowhere harmless
src = open(spec.origin).read().split('for name, rows, size in')[0]
ns = {}; exec(src, ns)
hsh, outline, D, FIXED = ns['hsh'], ns['outline'], ns['D'], ns['FIXED']

def make(blue, dark_mix, rows=None, mirror=False):
    # blue: share of the merle that is light blue-grey; dark_mix: share of her black side that is merle
    def color(k, x, y):
        if mirror: x = min(x, W - 1 - x)  # same flecks on both sides
        if k == 'M':
            h = hsh(x, y)
            return '#2b2c34' if h < 0.22 else '#6a7381' if h < 0.22 + (1 - 0.22) * (1 - blue) else ('#9fb0c4' if hsh(x, y, 5) < 0.5 else '#aeb6c2')
        if k == 'K':
            h = hsh(x, y, 3)
            if h < dark_mix:
                return '#6a7381' if hsh(x, y, 7) < 0.5 else '#9fb0c4'
            return '#2b2c34'
        return FIXED[k]
    g = outline(rows or D); H = len(g); W = len(g[0]); ox = (16 - W) // 2; oy = (16 - H) // 2
    r = [f'<rect x="{x + ox}" y="{y + oy}" width="1" height="1" fill="{color(k, x, y)}"/>' for y, row in enumerate(g) for x, k in enumerate(row) if k]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges">' + ''.join(r) + '</svg>'

for name, blue, mix in (('d2', 0.55, 0.3), ('d3', 0.7, 0.45)):
    open(f'{OUT}/zoe-pixel-{name}.svg', 'w').write(make(blue, mix)); print(name)
# D4: D3's left side (her right) mirrored across, Kevan's ask.
D4 = [r[:7] + r[:7][::-1] for r in D]
open(f'{OUT}/zoe-pixel-d4.svg', 'w').write(make(0.7, 0.45, D4, True)); print('d4', *D4, sep='\n')
