# Bike model handoff

Last updated 2026-11-09. This file holds the current state only; rewrite it, don't append.

## Goal

A realistic, logo-free 3D model of Kevan's Santa Cruz Stigmata for kevanbarsky.com. It must be viewable from any angle, because visitors can orbit it. Later, the site should be able to animate a gear shift (derailleur moves, cage swings, paddle clicks).

- **Frame:** size L geometry from Santa Cruz's chart. Paint is Gloss Purple Granite.
- **Fork:** rigid carbon, axle-to-crown 430 mm, offset 45 mm.
- **Parts:** SRAM Rival eTap AXS HRD shift/brake levers (ED-RIV-D1: the scan and SRAM's photos match; earlier notes said Force) and flat-mount calipers, X0 T-Type 10-52 cassette (XS-1295) and derailleur, 42T ring with 170 mm cranks, Selle Italia SLR Boost saddle, Zipp bar and 70 mm stem, Reverb AXS dropper.
- **Kevan's direction (2026-11-09):** model every component as accurately as possible from manufacturer images and docs found online; don't stop after the derailleur.

## Where things are

- **Branch:** `bike-sculpt-wip`, pushed. Not merged to main (needs Kevan's OK). Main has the older v4 model (a38296f).
- **Build script:** `blender/gravel_bike.py`.
  - Full build: `blender -b -P blender/gravel_bike.py -- --renders blender/renders` (about 5 minutes).
  - `--views a,b` renders only those views and skips the web export. Derailleur views: `derailleur`, `rd_front34`, `rd_rear`; drivetrain: `drivetrain`.
  - Fast part checks: run the script up to a section marker headless and render workbench views around one part (about 10–30 s). The helper used on 2026-11-09 lived in the session scratchpad; recreate it as `blender/tools/` if it's needed again.
- **Outputs:** `blender/master/` (gitignored .blend and full glb); web model `public/models/gravel-bike.glb` (the site doesn't load it yet).
- **References:** `reference/stigmata/` (gitignored).
  - Santa Cruz complete-bike side photos (3000 px).
  - `frame-only/`: Santa Cruz frameset photos (MY26/27, 3200 px, 0.659 mm/px), UDH hanger, chainstay protector. The black UDH hanger in these photos is removed on Kevan's bike (the X0 full-mount replaces it), so it isn't modelled.
  - `derailleur/`: SRAM studio shot plus `bc/` (outer, inner and rear-3/4 photos from bike-components.de).
  - `cassette/`: XS-1295 photos (front, 3/4, back, side) from bike-components.de.
  - `sram-manual/`: service-manual CAD views (cage, top plate, bolts and torques). `lever/`: lever photos and exploded views; `lever/sram-rival-d1/`: SRAM's four Rival lever product images (left/right, side and 3/4, 1336 px) from sram.com/en/sram/models/ed-riv-d1.

## Current approach (2026-11-09): scan-based parts

- Kevan scanned his derailleur and right brake lever with Apple Object Capture. The raw photos are rebuilt at full detail on the Mac with `PhotogrammetrySession` (a small Swift CLI; recreate it from Apple's docs if needed). Full scans: `reference/stigmata/<part>/scan-full/*.usdz` (gitignored).
- **His derailleur is a SRAM GX Eagle T-Type, not X0** (the scan shows the GX plate). Cassette model unconfirmed.
- **Derailleur:** the scan is levelled on its own lateral axis, turned 11.5 degrees about the axle per Kevan, then set so the scanned dropout's flat outer face sits on the model's (-84.5 mm). The mount is a U around the dropout end (bolt from the outer arm, through the frame, into the inner arm); the scan caught both arms.
  - Hanger, outer link, inner link and knuckle are cut from the scan, voxel-remeshed watertight (1.2 mm solidify, 0.45 mm voxels), smoothed, decimated, and coloured from the scan texture (black, silver, red, gold). Stored in `blender/parts/rd_scan_parts.blend` (committed); origins are pivots (link and knuckle pivots are estimates). The build appends them.
  - The cage and pulleys stay parametric in `gravel_bike.py` (the scanned cage is fused with the chain), from outlines and depths measured on the scan: upper pulley (-69.7, -134.7) mm from the axle, lower (-25.1, -213.6), pivot (-28, -117); outer plate y -55.5..-52.5, inner -40.5..-38.0.
  - Working file with the aligned scan: `blender/master/scanwork.blend` (gitignored, scene "ScanWork").
- The subdivision-retopology attempt failed: a thin scan shell, once thickened, tears itself when shrinkwrapped. Watertight voxel remesh plus smoothing worked instead.
- **Brake/shift levers (branch `claude/lever-scan-498b60`, KEV-408): modelled clean, scan is the ruler only.** `blender/lever.py` draws the hood, body, blade and paddle as smooth lofts in the lever's own frame (x forward, y outboard, z up, mm) and places them with the frame fitted to the scan (rolled 21.8 degrees outboard, yawed 2.2). The right lever is the mirror.
  - Sources: side outlines from the silhouette of SRAM's side photo registered to the scan's side silhouette (6.6 px/mm, IoU 0.87); hood and body widths from the scan. Blade and paddle widths/thicknesses, the blade pivot and the paddle hinge are estimates.
  - Hood: a sleeve 0.6 mm outside the envelope, cut open along the hem so the body shows at the front, with SRAM's diagonal grip ribs as low ridges. About 13.6k triangles per lever (the scan-cut version was 67k).
  - Tools: `blender/tools/lever_scan_prep.py <usdz> <dir>` puts the scan in bike coordinates (`lever_scan.npz` plus four pictures); `blender/tools/lever_check.py <npz> <dir>` builds the lever alone in ~5 s, prints scan-to-model distances and renders check views, including a pull pose.
  - Shift lever (`ShiftPaddle_L/R`, per SRAM's service manual picture, `reference/stigmata/lever/manual-shift-lever.png`): a separate full-length lever. Its arm nests in a 3.2 mm channel in the back of the brake blade, from a hinge under the hood down to the paddle plate, which stands 1.6 mm clear behind the blade's rear edge.
  - Articulation: blade and shift lever objects carry the lever frame as their rotation. Blade: rotate about local Y at its origin, positive pulls toward the bar (both sides). Shift lever (child of the blade, so it follows under braking): about local X at its top, `lever.SHIFT_DEG` (about 3.3 degrees = 4 mm inboard at the paddle, per Kevan: it only presses a button); negative on the left lever, positive on the right.
  - The scan-cut parts (`lever_scan_parts.blend`, `make_lever_parts.py`) are deleted; they are in git history (14837df, 41e9684).
  - The bar bend and drop in `BAR_SIDE` follow the scanned bar (44 cm c-c at the hoods; scanned drop ~97 mm and reach ~55 mm, less than Zipp's listed 115/70: needs a tape-measure check).
- **Not done yet:** cleaner materials (some silver speckle from scan reflections); the cassette, chainring and everything else are still the scripted versions.

## Verified vs not

- **Verified (derailleur, earlier):** Cycles renders `derailleur`, `drivetrain`, `three_quarter` show the scanned derailleur parts in place with the chain routed through both pulleys.
- **Verified (levers, 2026-11-09):** full build runs with the modelled levers (`objects 64 triangles 2759228`); Cycles renders `lv_right`, `lv_front`, `lv_left_top` looked at after the last change: smooth hood wrapping the bar, body under the hem, satin blade, shift lever as a separate arm in the blade's channel with the paddle clear of the blade. `lever_check.py`: scan-to-model distance median 0.57 mm on the hood (p95 3.2), 0.69 body, 1.35 blade, 1.11 paddle; pose with the blade pulled 15 degrees and the shift lever pushed 4 mm shows no collision.
- **Unverified:** blade and paddle widths/thicknesses (estimates, need calipers); blade pivot and paddle hinge positions; lever articulation in the exported glb (only tested in the check tool, not in three.js); the full default render set and web export were not re-run after the lever change (only `lv_*` and `cockpit`); link/knuckle pivot positions; bar drop/reach.
- Known gaps on the lever: hood ribs are thin ridges (SRAM's are wide bands with narrow grooves) and stop short of the rear logo area; no logos, battery door or reach-adjust screw; the blade is a solid section (the real one is open at the back).

## Next action

Kevan: look at `blender/renders/lv_right.png`, `lv_front.png`, `lv_left_top.png`; if the levers are good, merge `claude/lever-scan-498b60` into `bike-sculpt-wip` (the main checkout has uncommitted wheel work, so commit that first). Optional refinement: caliper the blade width/thickness at pivot, middle and tip, the paddle width/height/thickness and the paddle gap, and put them in the `BLADE` / `PADDLE_*` tables in `blender/lever.py`.
