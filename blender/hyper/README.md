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
