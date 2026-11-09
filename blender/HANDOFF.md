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

## Done this session (2026-11-09)

- **Frame (054ac21):** seat stays are straight (they sagged ~28 mm near the dropout). Both stays fuse into one carbon dropout lug traced from the frame-only photo, blended with a local smoothing pass. Checked from six angles.
- **Chainstays:** now the frame paint (Kevan, 2026-11-09); only the protector is black.
- **Derailleur (second pass):** a mechanic/modeller agent wrote `blender/specs/x0-ttype-spec.md` from SRAM's images. Key finding: the Santa Cruz side photo shows a cable **Apex** derailleur, not Kevan's X0, so the old layout trace was wrong. Layout now comes from SRAM's on-bike setup-mode render (3.9 px/mm): upper pulley (10, -108) mm from the axle, cage pivot (44, -127), lower pulley (3, -205). The cage is a rigid "7" (slim head bar to the upper pulley hub, wide arm, angular guard, inner strut). The P-knuckle is a block forward of the pivot with a black cap and red ring at the pivot. Links slope ~41 degrees; the outer link is a broad plate. The hanger arm tapers with a silver front bevel; the axle bolt is a round cap with an 8 mm hex.
- **Teeth:** new `sprocket2d()` (ISO 606 roller seat, straight flanks, flat tips) for the cogs, chainring and pulleys. The chainring is narrow-wide (1.9 / 3.0 mm teeth, 4 mm root band). Pulleys are 4.4 mm thick.
- **Cassette:** XS-1295 lattice cogs with red spider pins.

## Verified vs not

- **Verified:** frame dropout (workbench, six angles); derailleur (workbench, six angles, plus Cycles `derailleur`, `rd_front34`, `rd_rear` on the full bike); full build runs without errors.
- **Compared side by side** with SRAM's setup-mode render (outer view). Still approximate: the cage plate split and the parallelogram's inner details come from low-res images; tooth chamfers and cassette ramp teeth aren't modelled. fSpy wasn't used (it needs hand-placed points in its GUI).
- **Unverified:** the web glb has never been loaded in three.js.

## Remaining components (reference-driven, in this order)

1. Force AXS levers and flat-mount calipers (photos in `reference/stigmata/lever/`).
2. Crank and 42T chainring (Force XPLR / T-Type), and the chain (T-Type flattop).
3. Hubs and rotors (centre-lock), wheels.
4. Fork, saddle (SLR Boost), Reverb AXS seatpost, Zipp bar and stem.

## Next action

Start a fresh session in `~/Developer/kevanbarsky.com` on `bike-sculpt-wip`, read this file, and continue with item 1. Kevan decides when to merge to main and when to wire the model into the site hero.
