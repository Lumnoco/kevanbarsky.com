#!/bin/zsh
# Makes the lighter toys phones get in Zoë's game (KEV-562), from the finished models in public/models/objects.
#   scripts/slim-toys.sh     (run again after rebuilding one of these models)
# A toy is some 100 points wide on a phone. ERROR is how far a surface may move, as a part of its size: under a pixel there.
set -e
cd "$(dirname "$0")/.."
T="npx --yes @gltf-transform/cli@4.5.1"; ERROR=${ERROR:-0.002}
mkdir -p public/models/toys
for n in still-camera graphics-card headset drone cinema-camera; do
  ${=T} optimize public/models/objects/$n.glb public/models/toys/$n.glb --compress meshopt --palette false --simplify true --simplify-ratio 0 --simplify-error $ERROR > /dev/null
done
ls -l public/models/toys | awk 'NR > 1 {print $9, $5, "bytes"}'
