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
  T="npx --yes @gltf-transform/cli@4.5.1"; dest=public/models/objects/$out.glb; opts=(--simplify false --palette false --flatten false)
  [[ $n == scanner || $n == slate || $n == drone || $n == telephoto || $n == cinema_camera || $n == still_camera || $n == headset || $n == phone || $n == terminal || $n == clipboard || $n == monitor || $n == speaker || $n == sewing_machine || $n == bike_computer || $n == shears || $n == pi_board || $n == espresso_machine || $n == handlebars || $n == mini_rack || $n == cardboard_box ]] && opts+=(--join false)      # their moving parts stay separate, for animation (KEV-557)
  if [[ $n == headset || $n == terminal ]]; then      # big mirror-smooth glass: the usual rounding of surface directions makes its reflections jagged
    ${=T} optimize blender/master/$out.glb $dest --compress false $opts > /dev/null && ${=T} meshopt $dest $dest --level medium --quantize-normal 12 > /dev/null
  else
    ${=T} optimize blender/master/$out.glb $dest --compress meshopt $opts > /dev/null
  fi
  ls -l public/models/objects/$out.glb | awk '{print $9, $5, "bytes"}'
done
