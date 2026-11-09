# Bike model handoff

Last updated 2026-11-09. This file holds the current state only; rewrite it, don't append.

## Goal

A realistic, logo-free 3D model of Kevan's Santa Cruz Stigmata for kevanbarsky.com. It must be viewable from any angle, because visitors can orbit it. Later, the site should be able to animate a gear shift (derailleur moves, cage swings, paddle clicks).

- **Frame:** size L geometry from Santa Cruz's chart. Paint is Gloss Purple Granite.
- **Fork:** rigid carbon, axle-to-crown 430 mm, offset 45 mm.
- **Parts:** Force AXS shift/brake levers and flat-mount calipers, X0 T-Type 10-52 cassette (XS-1295) and derailleur, 42T ring with 170 mm cranks, Selle Italia SLR Boost saddle, Zipp bar and 70 mm stem, Reverb AXS dropper.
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
  - `sram-manual/`: service-manual CAD views (cage, top plate, bolts and torques). `lever/`: Force lever photos and exploded views.

## Current approach (2026-11-09): scan-based parts

- Kevan scanned his derailleur and right brake lever with Apple Object Capture. The raw photos are rebuilt at full detail on the Mac with `PhotogrammetrySession` (a small Swift CLI; recreate it from Apple's docs if needed). Full scans: `reference/stigmata/<part>/scan-full/*.usdz` (gitignored).
- **His derailleur is a SRAM GX Eagle T-Type, not X0** (the scan shows the GX plate). Cassette model unconfirmed.
- **Derailleur:** the scan is levelled on its own lateral axis, turned 11.5 degrees about the axle per Kevan, then set so the scanned dropout's flat outer face sits on the model's (-84.5 mm). The mount is a U around the dropout end (bolt from the outer arm, through the frame, into the inner arm); the scan caught both arms.
  - Hanger, outer link, inner link and knuckle are cut from the scan, voxel-remeshed watertight (1.2 mm solidify, 0.45 mm voxels), smoothed, decimated, and coloured from the scan texture (black, silver, red, gold). Stored in `blender/parts/rd_scan_parts.blend` (committed); origins are pivots (link and knuckle pivots are estimates). The build appends them.
  - The cage and pulleys stay parametric in `gravel_bike.py` (the scanned cage is fused with the chain), from outlines and depths measured on the scan: upper pulley (-69.7, -134.7) mm from the axle, lower (-25.1, -213.6), pivot (-28, -117); outer plate y -55.5..-52.5, inner -40.5..-38.0.
  - Working file with the aligned scan: `blender/master/scanwork.blend` (gitignored, scene "ScanWork").
- The subdivision-retopology attempt failed: a thin scan shell, once thickened, tears itself when shrinkwrapped. Watertight voxel remesh plus smoothing worked instead.
- **Brake/shift levers (branch `claude/lever-scan-498b60`):** hood, fixed lever body (the glossy front under the hood nose, split per SRAM photos and Kevan's pivot mark), blade and paddle cut from the full lever scan by `blender/parts/make_lever_parts.py` into `blender/parts/lever_scan_parts.blend` (appended by the build; right side is the mirror). The scan is shaped like a *left* lever (outboard view shows the nose on the left; logos read correctly), so the right lever's tiny SRAM logos are mirrored. The bar bend and drop in `BAR_SIDE` now follow the scanned bar (44 cm c-c at the hoods; scanned drop ~97 mm and reach ~55 mm centre to centre, less than Zipp's listed 115/70, worth a tape-measure check). Blade and paddle are fused in the scan and split by a plane; pivots are estimates. The hood's rear underside edge is ragged where the bar was cut away.
- **Not done yet:** cleaner materials (some silver speckle from scan reflections); the cassette, chainring and everything else are still the scripted versions.

## Verified vs not

- **Verified:** full build runs; Cycles renders `derailleur`, `drivetrain`, `three_quarter` show the scanned parts in place with the chain routed through both pulleys.
- **Unverified:** link/knuckle pivot positions (needed only for the shift animation); the web glb in three.js.

## Next action

Start a fresh session in `~/Developer/kevanbarsky.com` on `bike-sculpt-wip`, read this file, and do the brake lever the same way (scan-full/lever-full.usdz). Kevan decides when to merge to main and when to wire the model into the site hero.
