# Simplified tab favicons of the leap (KEV-434 D). Each piece outlined on its own, layered back to front.
import sys
OUT = '#1b1b24'; O = 2.4
BALL = ('<defs><radialGradient id="b" cx="0.35" cy="0.35" r="0.75"><stop offset="0" stop-color="#c6e5d1"/>'
        '<stop offset="0.6" stop-color="#8cc5a2"/><stop offset="1" stop-color="#3f7458"/></radialGradient></defs>')
layers = [  # back to front: (kind, geometry, width, tone)
    [('line', (8, 18, 2.5, 14.5), 3.0, 'tail')],
    [('line', (10, 21, 4, 27.5), 3.3, 'hind'), ('line', (12.5, 22, 9.5, 29), 3.3, 'hind')],
    [('line', (17, 15, 25.5, 16.5), 3.3, 'front'), ('line', (16, 17.5, 23.5, 21), 3.3, 'front')],
    [('line', (9.5, 20, 17.5, 12.5), 8.2, 'body')],
    [('poly', '16.2,8.5 17.2,2.8 20.6,6', 0, 'ear')],
    [('circle', (20.5, 9.2), 4.4, 'head'), ('line', (21.5, 9, 27.2, 7.2), 4.0, 'snout')],
]
def piece(kind, geo, w, fill, extra):
    if kind == 'line':
        x1, y1, x2, y2 = geo
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{fill}" stroke-width="{w + extra}" stroke-linecap="round"/>'
    if kind == 'circle':
        cx, cy = geo
        return f'<circle cx="{cx}" cy="{cy}" r="{w + extra / 2}" fill="{fill}"/>'
    return f'<polygon points="{geo}" fill="{fill}" stroke="{fill}" stroke-width="{1 + extra}" stroke-linejoin="round"/>'
TILT = -25  # head turned counter-clockwise, nose up toward the ball (Kevan, 2026-11-16)
def svg(tones):
    s = ''
    def draw(layer):
        return (''.join(piece(k, g, w, OUT, O) for k, g, w, _ in layer)
                + ''.join(piece(k, g, w, tones[t], 0) for k, g, w, t in layer))
    for layer in layers[:-2]:  # outline of the whole layer, then its fill
        s += draw(layer)
    head = draw(layers[-2]) + draw(layers[-1])
    head += '<circle cx="21.8" cy="8" r="1.1" fill="#1b1b24"/><circle cx="28.3" cy="6.9" r="1.45" fill="#1b1b24"/>'
    s += f'<g transform="rotate({TILT} 20.5 9.2)">{head}</g>'
    # ball balanced on the tip of her nose (nose ends near 26.6,3.8 after the turn)
    s += '<circle cx="29.2" cy="1.4" r="2.8" fill="url(#b)" stroke="#1b1b24" stroke-width="1.3"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -2.5 33 33">{BALL}{s}</svg>'
blue, white, black, copper, slate = '#9aa8b8', '#f4f3ef', '#2b2c34', '#c8743a', '#6a7381'
one = {'tail': blue, 'hind': blue, 'front': blue, 'body': blue, 'head': blue, 'snout': blue, 'ear': black}
two = {'tail': slate, 'hind': copper, 'front': white, 'body': blue, 'head': blue, 'snout': white, 'ear': black}
open('zoe-tab-a.svg', 'w').write(svg(one)); open('zoe-tab-b.svg', 'w').write(svg(two)); print('ok')
