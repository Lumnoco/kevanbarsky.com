# Zoë, strand by strand (KEV-563)

Still renders only. Nothing here goes to the site, and the game's Zoë is unchanged.

1. `strands.py` runs the game's build for its body and colors, then grows about 1.3 million hairs (about 2 minutes).
2. `scene.py` adds skin, eyes, whiskers, light, grass, and a pose, then renders with Cycles. Shots are in `SHOTS`.
3. `nose.py` sculpts the nose.

```
Blender -b -P blender/hyper/strands.py -- meshy.glb blender/master/hyper 1
Blender -b -P blender/hyper/scene.py -- blender/master/hyper OUT.png port yaw=-20 ground=0 hdri=PATH.exr turn=200
```

- Useful options: `yaw`, `pitch`, `roll` (her head), `size`, `spp` (quality), `ev` (brightness), `wb` (warmth), `crop`, `save=FILE.blend`.
- Outputs go to `blender/master/` and `blender/renders/`, both ignored by git.
- Lighting pictures: `meadow_2` and `autumn_field` from Poly Haven (CC0).
- One render crashed inside Blender's Metal compiler and one stalled. Running it again is the fix.

## The new head (round two)

Built from scratch, with none of the game's shape. `head.py` is the skull, lids, nose, and ears in metres; `match.py` finds the camera of IMG_5290; `coat.py` grows the hair and takes its color from the photo through that camera; `portrait.py` renders it; `check.py` shows the bare skin beside the photo.

```
Blender -b -P blender/hyper/check.py -- IMG_5290.jpeg OUT.png view=photo
Blender -b -P blender/hyper/portrait.py -- IMG_5290.jpeg OUT.png share=0.4 size=900 spp=20 thick=2.3
```

- That second line is the quick check (under a minute). Full quality is `share=1 size=1800 spp=160 noise=0.012 thick=1.7` (about 16 minutes).
- Each run also writes `OUT-vs.jpg`: photo, ours, and the two blended.
- The photo, and any render or .blend made from it, stay out of git.
