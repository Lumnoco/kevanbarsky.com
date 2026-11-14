"""Contact sheet of a level's pixel layers, for checking a render by eye (KEV-431).

blender -b -P preview.py -- OUTDIR [row_px]
Composites px_outside (tiled) behind px_room, cuts the strip into rows of row_px (default 1280),
stacks them, and writes OUTDIR/preview.png at 1×.
"""
import bpy, sys, os
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ROW = int(ARGS[1]) if len(ARGS) > 1 else 1280

def load(name):
    im = bpy.data.images.load(os.path.join(OUT, name))
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return a

room, out = load('px_room.png'), load('px_outside.png')
h, w, _ = room.shape
reps = -(-w // out.shape[1])
sky = np.tile(out, (1, reps, 1))[:, :w]
comp = np.where(room[..., 3:] > .5, room, sky)
comp[..., 3] = 1
rows = [comp[:, i:i + ROW] for i in range(0, w, ROW)]
rows = [np.pad(r, ((0, 4), (0, ROW - r.shape[1]), (0, 0))) for r in rows]
sheet = np.concatenate(rows, 0)
H, W, _ = sheet.shape
im = bpy.data.images.new('p', W, H, alpha=True)
im.pixels = sheet[::-1].ravel().tolist()
im.filepath_raw = os.path.join(OUT, 'preview.png'); im.file_format = 'PNG'; im.save()
print('wrote preview', W, H)
