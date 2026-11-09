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
- **Derailleur:** rebuilt as separate parts with pivots (RD_Hanger, RD_OuterLink, RD_InnerLink, RD_Knuckle, RD_Cage, RD_Pulley_Upper/Lower).
  - Axle bolt is a round cap with a 6 mm hex socket in a silver ring.
  - Arm with brushed-silver trim and recessed panel; battery with red release tab; faceted motor body with AXS button and LED.
  - Parallelogram: broad angular outer link (bright top edge, window) and an inner link below it, with pins, plus the gold return spring.
  - Cage: round cover on the knuckle drum, head plate with the red 2 N·m upper-pulley bolt, slotted arm stepping in to the chain line, inner strut, angular guard around the lower pulley (shape from SRAM's CAD), silver lower bolt. Bolts now move with the cage.
- **Cassette:** XS-1295 style: big cogs are open lattices of rounded cells (deeper webs on the 52T), red alloy spider pins, near-black large cogs and gunmetal small cogs.

## Verified vs not

- **Verified:** frame dropout (workbench, six angles); derailleur (workbench, six angles, plus Cycles `derailleur`, `rd_front34`, `rd_rear` on the full bike); full build runs without errors.
- **Not yet compared closely:** derailleur against the photos at matched camera angles (fSpy wasn't used: it needs hand-placed points in its GUI). The cage's inner/outer plate split is a best reading of low-res photos.
- **Unverified:** the web glb has never been loaded in three.js.

## Remaining components (reference-driven, in this order)

1. Force AXS levers and flat-mount calipers (photos in `reference/stigmata/lever/`).
2. Crank and 42T chainring (Force XPLR / T-Type), and the chain (T-Type flattop).
3. Hubs and rotors (centre-lock), wheels.
4. Fork, saddle (SLR Boost), Reverb AXS seatpost, Zipp bar and stem.

## Next action

Start a fresh session in `~/Developer/kevanbarsky.com` on `bike-sculpt-wip`, read this file, and continue with item 1. Kevan decides when to merge to main and when to wire the model into the site hero.
