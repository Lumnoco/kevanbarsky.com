# Bike model handoff

Last updated 2026-11-07. This file holds the current state only; rewrite it, don't append.

## Goal

A realistic, logo-free 3D model of Kevan's Santa Cruz Stigmata for kevanbarsky.com. It must be viewable from any angle, because visitors can orbit it. Later, the site should be able to animate a gear shift (derailleur moves, cage swings, paddle clicks).

- **Frame:** size L geometry from Santa Cruz's chart. Paint is Gloss Purple Granite.
- **Fork:** rigid carbon, axle-to-crown 430 mm, offset 45 mm.
- **Parts:** Force AXS shift/brake levers and flat-mount calipers, X0 T-Type 10-52 cassette and derailleur, 42T ring with 170 mm cranks, Selle Italia SLR Boost saddle, Zipp bar and 70 mm stem, Reverb AXS dropper.

## Where things are

- **Branch:** `bike-sculpt-wip`, commit 2845098, pushed. Not merged to main. Main has the older v4 model (a38296f).
- **Build script:** `blender/gravel_bike.py`.
  - Full build: `blender -b -P blender/gravel_bike.py -- --renders blender/renders` (about 5 minutes).
  - `--views a,b` renders only those views and skips the web export. The derailleur check views are `rd_ortho`, `rd_front34`, `rd_rear` and `derailleur`.
- **Outputs:**
  - Master files: `blender/master/` (gitignored, about 95 MB .blend and 65 MB glb).
  - Web model: `public/models/gravel-bike.glb` (1.3 MB, Draco). The site doesn't load it yet.
- **References:** `reference/stigmata/` (gitignored).
  - Santa Cruz 3000 px side photos.
  - A gridded derailleur crop. Its coordinates: crop origin 640,1380 at 3x zoom; rear axle at image px 734,1409; 0.728 mm per px.
  - SRAM service-manual CAD images (`sram-manual/`).
  - Force lever photos and exploded views (`lever/`).
  - Derailleur studio shot (`derailleur/sram-x0-ttype-studio.png`) and review photos (`review-photos/`).
- **Source manuals:**
  - [SRAM Eagle Transmission user manual](https://docs.sram.com/en-US/publications/5jblJ4SRpeHwjcuWG1vPy4/UM%20-%20Transmission)
  - [SRAM Road AXS shift-brake service manual](https://docs.sram.com/en-US/publications/3AypAkC43AlFBouXgIFsDD/SM%20-%20Road%20AXS%20and%20XPLR%20AXS%20Shift-Brake%20System%20Service%20Manual)

## Tools installed (2026-11-07)

- **Blender MCP:** `mcp-for-blender`, registered in Claude Code as `blender` (user scope) with `DISABLE_TELEMETRY=true`.
  - Blender must be open; the add-on serves on localhost:9876 and starts when Blender opens.
  - Verified: the socket answered `get_scene_info`.
- **fSpy 1.0.3:** in `/Applications`. It's an Intel app running via Rosetta; it launches.
- **fSpy importer:** the `fspy_blender` add-on is enabled in Blender 5.2.

## Verified vs not

- **Verified (rendered and compared with the photos):**
  - Size L geometry.
  - Rigid fork side profile: measured from the purple photo; the crown is within 3 mm of the 430 mm axle-to-crown.
  - Hood side profile: traced from SRAM's side photo. Hoods are now wider (22 mm nose, 33 mm grip) and the grip rises about 5°.
  - Derailleur side silhouette: within a few mm of the photo.
- **Not right yet (Kevan's notes, 2026-11-07):**
  1. Seat stays and chainstays don't join at the dropout. This is a frame modelling bug.
  2. The derailleur's axle mounting bolt is wrong: it should be a round cap with a hex socket, not a hex nut.
  3. The derailleur parallelogram (outer and inner links) isn't recognisable.
  4. The cage doesn't match SRAM's.
  5. Overall, the parts only read right from the side. They're extruded 2D tracings, not sculpted 3D forms.
- **Facts confirmed from SRAM's diagrams:**
  - The red bolt is the upper pulley bolt (2 N·m).
  - The cage pivot is the centre of the knuckle drum, under the round cage cover.
  - The cage's top plate bolts over the drum end, then steps in to the chain line.
- **Unverified:** the web glb has never been loaded in three.js.

## Next action

Open Blender, then start a new Claude Code session in this repo on `bike-sculpt-wip`, and work through the following:

1. **Camera-match the references:** use fSpy plus the importer on the Santa Cruz side photo and SRAM's CAD views.
2. **Fix the frame:** join the stays at the dropout.
3. **Rebuild the derailleur interactively** in Blender MCP, with real modelling operations, checked from at least three angles against the references.
   - Keep it as separate parts with pivots: hanger, outer link, inner link, knuckle, cage, pulleys.
   - Kevan approves it before moving on.
4. **Bring it into the build:** port it into `gravel_bike.py`, or append it from a saved .blend. Rebuild, send renders, commit and push to the branch.
5. **Repeat for every other component,** using manufacturer service diagrams first: levers and calipers, cassette, crank and chainring, chain, rotors and hubs, frame, fork, saddle, seatpost, bar and stem.

Kevan decides when to merge to main and when to wire the model into the site hero.
