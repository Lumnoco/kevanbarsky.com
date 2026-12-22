#!/bin/zsh
# Builds the site's 3D objects (KEV-553): Blender script -> glb -> compressed glb in public/models/objects.
#   scripts/build-models.sh still_camera [more names]     (one name per blender/models/<name>.py)
# Add DRAFT=1 for a quick untrimmed build. Add RENDERS=blender/renders for preview pictures (gitignored), and ONLY=site,rear for just those views.
set -e
cd "$(dirname "$0")/.."
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
mkdir -p blender/master public/models/objects
for n in "$@"; do
  out=${n//_/-}
  extra=(); [ -n "$RENDERS" ] && extra=(--renders "$RENDERS" ${ONLY:+--only} $ONLY)
  [ -n "$DRAFT" ] && extra+=(--draft 1)      # quick look: skips the hidden-face trim; never commit a draft
  "$BLENDER" -b --python-exit-code 1 -P blender/models/$n.py -- --out blender/master/$out.glb $extra | grep -E "MODEL|Error|Traceback" || { echo "$n failed"; exit 1; }
  npx --yes @gltf-transform/cli@4.5.1 optimize blender/master/$out.glb public/models/objects/$out.glb --compress meshopt --simplify false --palette false --flatten false > /dev/null
  ls -l public/models/objects/$out.glb | awk '{print $9, $5, "bytes"}'
done
