# Bike model handoff

Last updated 2026-11-09 (wheels). This file holds the current state only; rewrite it, don't append.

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
- **Not done yet:** brake lever (full scan ready, 83k triangles); cleaner materials (some silver speckle from scan reflections); the cassette, chainring and everything else are still the scripted versions.

## Wheels and tyres (2026-11-09)

- **Hubs:** Chris King R45D style (centre-lock, 12x100 / 12x142, XD driver body on the drive side): slim waisted shell, thin flanges with dark spoke-hole inserts, stepped end caps. Colour is `HUB_COLOR` (default `2e2e30` black, Kevan confirmed). Flange sizes are estimates, not Chris King's published numbers; spokes stay 24 per wheel. UNVERIFIED against CK's spoke-calculator dimensions.
- **Rims:** 30.0 mm deep (build log prints `rim profile radii hook 0.3132 bed 0.2832`), spokes, nipples and valves moved to match.
- **Tyres:** Silca Protocol RCG-1 700x50, about 50 mm wide, crown radius 0.3590, `WHEEL_R` 0.3600 (about 720 mm outside diameter). Tan sidewall (`TAN_COLOR` `9a7347`, eyeballed) with black bead band and shoulder as separate meshes (`Tire_*` black, `TireWall_*` tan). Tread: five columns of chevrons plus ramped shoulder blocks, tips forward at the top of the tyre; the pitches (360 rows, 180 shoulder blocks) are guesses, not counted from photos. Silca photos are in `reference/stigmata/tyre/` (gitignored).
- **Materials:** `wheel_*` entries with physically sane values; textures are baked by the build with numpy to `blender/textures/` (6 PNGs, about 780 kB) and pack into the glb. UVs: tyre and rim wrap around the wheel, rotor band is planar. The web decimation skips `Tire*` and `Rim_*` objects.
- **Verified:** build runs; Cycles views `hub_rear`, `hub_front`, `wheels`, `tread`, `rear_view`; `gltf-transform inspect` lists all 12 `Wheel_*` materials with normal and metallicRoughness textures and the clearcoat and specular extensions; the web glb (2.8 MB, was 1.3) loads and looks right in a local three.js page (Draco, RoomEnvironment).
- **Frame fit (2026-11-10, KEV-414, branch `bike-frame-fit`):** chainstays are now a 12 mm plate between tyre and 42T ring, the seat tube has a tyre scallop (`TYRE_ENV`, `TYRE_CLEAR` 6 mm), seat stays moved out 3 mm. Measured on the build: rear tyre clears the frame by 5.6 mm or more everywhere, chainring to stay 3.2 mm. Fork: one-piece crown, legs 118 mm outside at the top with a 68 mm gap (lateral widths are estimates, no front-on photo; Kevan to measure crown width, gap at tyre, dropout width), `LOWER_STACK` 3.6 mm levels the axles (wheelbase 1080.1). Not done: rear dropout faces are still at +/-74.5 mm (should be 71; tied to the derailleur scan alignment); the fork's flat-mount pad and hose port were left where they were for the brakes work (KEV-410) to place.
- **Rotors:** SRAM HS2 160 mm centre-lock, rebuilt from SRAM's product photo (`reference/stigmata/rotor/`, gitignored): 2.0 mm track with wavy edge, 24 slanted slots, 3 small holes, 6 swept painted arms, hex carrier with rivets. Outline traced by eye, so tilt and arm shape are approximate; Cycles-checked, not three.js-checked.
- **Not done:** thin-film heat tint on the rotor; hub close-up from the non-disc side is hidden by the cassette on the rear.


## Verified vs not

- **Verified:** full build runs; Cycles renders `derailleur`, `drivetrain`, `three_quarter` show the scanned parts in place with the chain routed through both pulleys.
- **Unverified:** link/knuckle pivot positions (needed only for the shift animation); the web glb in three.js.

## Next action

Start a fresh session in `~/Developer/kevanbarsky.com` on `bike-sculpt-wip`, read this file, and do the brake lever the same way (scan-full/lever-full.usdz). Kevan decides when to merge to main and when to wire the model into the site hero.
