# Bike model handoff

Last updated 2026-11-10 (review and merge of levers, frame fit and brakes). This file holds the current state only; rewrite it, don't append.

## Goal

A realistic, logo-free 3D model of Kevan's Santa Cruz Stigmata for kevanbarsky.com. It must be viewable from any angle, because visitors can orbit it. Later, the site should be able to animate a gear shift (derailleur moves, cage swings, paddle clicks).

- **Frame:** size L geometry from Santa Cruz's chart. Paint is Gloss Purple Granite.
- **Fork:** rigid carbon, axle-to-crown 430 mm, offset 45 mm.
- **Parts:** SRAM Rival eTap AXS HRD shift/brake levers (ED-RIV-D1), SRAM Rival eTap AXS D1 flat-mount calipers, SRAM HS2 centre-lock rotors (180 mm front, 160 mm rear), X0 T-Type 10-52 cassette (XS-1295) and derailleur, 42T ring with 170 mm cranks, Selle Italia SLR Boost saddle, Zipp bar and 70 mm stem, Reverb AXS dropper.
- **Kevan's direction (2026-11-09):** model every component as accurately as possible from manufacturer images and docs found online; don't stop after the derailleur.

## Where things are

- **Branch:** `bike-sculpt-wip`, pushed (7146eac holds levers, frame fit and brakes together; the side branches are merged and deleted). Not merged to main (needs Kevan's OK). Main has the older v4 model (a38296f).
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
  - `sram-manual/`: service-manual CAD views (cage, top plate, bolts and torques). `lever/`: lever photos and exploded views; `lever/sram-rival-d1/`: SRAM's four Rival lever product images. `rotor/`, `caliper/`: SRAM HS2 and Rival D1 caliper product images.

## Current approach (2026-11-09): scan-based parts

- Kevan scanned his derailleur and right brake lever with Apple Object Capture. The raw photos are rebuilt at full detail on the Mac with `PhotogrammetrySession` (a small Swift CLI; recreate it from Apple's docs if needed). Full scans: `reference/stigmata/<part>/scan-full/*.usdz` (gitignored).
- **His derailleur is a SRAM GX Eagle T-Type, not X0** (the scan shows the GX plate). Cassette model unconfirmed.
- **Derailleur:** the scan is levelled on its own lateral axis, turned 11.5 degrees about the axle per Kevan, then set so the scanned dropout's flat outer face sits on the model's (-84.5 mm). The mount is a U around the dropout end (bolt from the outer arm, through the frame, into the inner arm); the scan caught both arms.
  - Hanger, outer link, inner link and knuckle are cut from the scan, voxel-remeshed watertight (1.2 mm solidify, 0.45 mm voxels), smoothed, decimated, and coloured from the scan texture (black, silver, red, gold). Stored in `blender/parts/rd_scan_parts.blend` (committed); origins are pivots (link and knuckle pivots are estimates). The build appends them.
  - The cage and pulleys stay parametric in `gravel_bike.py` (the scanned cage is fused with the chain), from outlines and depths measured on the scan: upper pulley (-69.7, -134.7) mm from the axle, lower (-25.1, -213.6), pivot (-28, -117); outer plate y -55.5..-52.5, inner -40.5..-38.0.
  - Working file with the aligned scan: `blender/master/scanwork.blend` (gitignored, scene "ScanWork").
- The subdivision-retopology attempt failed: a thin scan shell, once thickened, tears itself when shrinkwrapped. Watertight voxel remesh plus smoothing worked instead.
- **Brake/shift levers (KEV-408, merged 2026-11-10): modelled clean, scan is the ruler only.** `blender/lever.py` draws the hood, body, blade and paddle as smooth lofts in the lever's own frame (x forward, y outboard, z up, mm) and places them with the frame fitted to the scan (rolled 21.8 degrees outboard, yawed 2.2). The right lever is the mirror.
  - Sources: side outlines from the silhouette of SRAM's side photo registered to the scan's side silhouette (6.6 px/mm, IoU 0.87); hood and body widths from the scan. Blade and paddle widths/thicknesses, the blade pivot and the paddle hinge are estimates.
  - Hood: a sleeve 0.6 mm outside the envelope, cut open along the hem so the body shows at the front, with SRAM's diagonal grip ribs as low ridges. About 13.6k triangles per lever (the scan-cut version was 67k).
  - Tools: `blender/tools/lever_scan_prep.py <usdz> <dir>` puts the scan in bike coordinates (`lever_scan.npz` plus four pictures); `blender/tools/lever_check.py <npz> <dir>` builds the lever alone in ~5 s, prints scan-to-model distances and renders check views, including a pull pose.
  - Shift lever (`ShiftPaddle_L/R`, per SRAM's service manual picture, `reference/stigmata/lever/manual-shift-lever.png`): a separate full-length lever. Its arm nests in a 3.2 mm channel in the back of the brake blade, from a hinge under the hood down to the paddle plate, which stands 1.6 mm clear behind the blade's rear edge.
  - Articulation: blade and shift lever objects carry the lever frame as their rotation. Blade: rotate about local Y at its origin, positive pulls toward the bar (both sides). Shift lever (child of the blade, so it follows under braking): about local X at its top, `lever.SHIFT_DEG` (about 3.3 degrees = 4 mm inboard at the paddle, per Kevan: it only presses a button); negative on the left lever, positive on the right.
  - The scan-cut parts (`lever_scan_parts.blend`, `make_lever_parts.py`) are deleted; they are in git history (14837df, 41e9684).
  - The bar bend and drop in `BAR_SIDE` follow the scanned bar (44 cm c-c at the hoods; scanned drop ~97 mm and reach ~55 mm, less than Zipp's listed 115/70: needs a tape-measure check).
- **Not done yet:** lever materials (hood is too light a grey, the blade is silver where SRAM's is gloss dark grey; hood ribs are thin ridges, SRAM's are wide bands); cleaner derailleur materials; the cassette, chainring and everything else are still the scripted versions.

## Wheels and tyres (2026-11-09)

- **Hubs:** Chris King R45D style (centre-lock, 12x100 / 12x142, XD driver body on the drive side): slim waisted shell, thin flanges with dark spoke-hole inserts, stepped end caps. Colour is `HUB_COLOR` (default `2e2e30` black, Kevan confirmed). Flange sizes are estimates, not Chris King's published numbers; spokes stay 24 per wheel. UNVERIFIED against CK's spoke-calculator dimensions.
- **Rims:** 30.0 mm deep (build log prints `rim profile radii hook 0.3132 bed 0.2832`), spokes, nipples and valves moved to match.
- **Tyres:** Silca Protocol RCG-1 700x50, about 50 mm wide, crown radius 0.3590, `WHEEL_R` 0.3600 (about 720 mm outside diameter). Tan sidewall (`TAN_COLOR` `9a7347`, eyeballed) with black bead band and shoulder as separate meshes (`Tire_*` black, `TireWall_*` tan). Tread: five columns of chevrons plus ramped shoulder blocks, tips forward at the top of the tyre; the pitches (360 rows, 180 shoulder blocks) are guesses, not counted from photos. Silca photos are in `reference/stigmata/tyre/` (gitignored).
- **Materials:** `wheel_*` entries with physically sane values; textures are baked by the build with numpy to `blender/textures/` (6 PNGs, about 780 kB) and pack into the glb. UVs: tyre and rim wrap around the wheel, rotor band is planar. The web decimation skips `Tire*` and `Rim_*` objects.
- **Verified:** build runs; Cycles views `hub_rear`, `hub_front`, `wheels`, `tread`, `rear_view`; `gltf-transform inspect` lists all 12 `Wheel_*` materials with normal and metallicRoughness textures and the clearcoat and specular extensions; the web glb (2.8 MB, was 1.3) loads and looks right in a local three.js page (Draco, RoomEnvironment).
- **Frame fit (2026-11-10, KEV-414, merged):** chainstays are now a 12 mm plate between tyre and 42T ring, the seat tube has a tyre scallop (`TYRE_ENV`, `TYRE_CLEAR` 6 mm), seat stays moved out 3 mm. Measured on the build: rear tyre clears the frame by 5.6 mm or more everywhere, chainring to stay 3.2 mm. Fork: one-piece crown, legs 118 mm outside at the top with a 68 mm gap (lateral widths are estimates, no front-on photo; Kevan to measure crown width, gap at tyre, dropout width), `LOWER_STACK` 3.6 mm levels the axles (wheelbase 1080.1). Not done: rear dropout faces are still at +/-74.5 mm (should be 71; tied to the derailleur scan alignment); the fork legs moved inboard about 3 mm after the brakes' flat-mount pad was placed, so the pad-to-leg joint needs re-placing in the brake rework (UNVERIFIED fit, `brake_front_back`).
- **Not done:** hub close-up from the non-disc side is hidden by the cassette on the rear.

## Brakes (2026-11-10, KEV-410): built, NOT accepted, needs rework

**Review 2026-11-10 (Kevan and a side-by-side with SRAM's photos): the rotor and caliper shapes do not match the sources.** Sizes, placement, pads, materials, views and the function structure below are sound and reusable; the outlines are not.

- **Rotor vs `rotor/hs2-160-cl.png`, `hs2-180-cl.png`:**
  - Outer edge is modelled as a plain circle. SRAM's is stepped: it drops inward in a notch wherever a slot runs out through the edge, giving a saw-tooth outline.
  - The six steel arms are modelled as thin straight strips. SRAM's are broad, curved, and flare smoothly into the track with large fillets, leaving rounded triangular windows.
  - The black recessed blades are straight strips; SRAM's are wide swept fins that fill most of each window.
  - Slots are one length on an even pitch; SRAM's alternate long and short and sit at two radii.
  - The band renders flat white in Cycles; it should read as brushed steel.
- **Caliper vs `caliper/rival-d1-*`:**
  - The body is one 2D outline extruded 35 mm with a scaled copy as a "facet", so it reads as a box. SRAM's is a sculpted casting: sloped and crowned faces, a waist, two rounded mount bosses, a cylindrical piston bulge on the inboard side.
  - The banjo and hose leave the top of the body pointing up the fork leg in SRAM's photos; the model's leaves the end.
  - The pad window, pad-pin boss and hex-head pin are far simpler than the photos.
- **How to redo it (lesson from this attempt):** a single traced side outline is not enough for these parts. Trace from the real pixels, not by eye: threshold the rotor PNG's alpha channel into outer edge, windows and slots, and build the band from those contours. For the caliper, build it as a lofted or subdivision-sculpted body checked against both the side and 3/4 photos (camera matched with fSpy), then compare overlays (`blender/tools/overlay_ref.py`) before calling it done. Done means an overlay on the SRAM photo, not "the build ran".

What was built:

Spec: `blender/specs/brakes-pbr-handoff.md`. References (gitignored): `reference/stigmata/rotor/` (SRAM HS2 160 and 180 mm photos), `reference/stigmata/caliper/` (SRAM Rival D1 caliper with short and long bracket, side and 3/4).

- **Rotors:** `rotor(c, label, rotor_y, diameter)`, sizes in `ROTOR_D` (front 0.180, rear 0.160). The build log prints `rotor Front outer 0.0903 inner 0.0743` and `rotor Rear outer 0.0803 inner 0.0643`.
  - Measured off the photos' alpha channel (0.146 mm/px), which corrected the spec: the track is 16 mm wide on both sizes, both have 24 slots, and the 3 small holes sit at the track's inner edge where every other arm lands. On the 160 every other slot runs out through the outer edge; on the 180 only three do.
  - Centre: steel hex ring with 6 rivets and 6 steel arms (part of `RotorBand_*`), recessed 1.6 mm black-painted blades (`RotorArms_*`), a smaller black alloy carrier inside the ring and a 35 mm lockring. Arm and blade outlines are by eye.
- **Calipers:** `caliper(c, rotor_y, label, pad_ang, u_ang, bracket)`. One body per wheel (`Caliper_Front`, `Caliper_Rear`) from the `CAL_BODY` outline traced off SRAM's side photo (scaled so the mount bolts are 34 mm apart), boolean-cut for the rotor slot and an open pad window. Pads (plate plus friction block, 0.3 mm off the rotor), pad spring, retention pin, banjo, bleed screw. `cal_frame()` gives the mount frame and is also used to place the fork pad.
  - Body depth across the rotor (35 mm outboard to inboard) and everything not visible in the side photo are estimates. The two silver body bolts the spec expected are not in SRAM's photos, so they are not modelled.
  - **Front:** pad centre 152 degrees about the axle, mount face along the leg's rear face, on an adapter plate (`BrakeAdapter`, 86 x 14 x 7.5 mm, two bolts) that sits on a flat pad added to the fork leg (replaces the old tab). UNVERIFIED: the Stigmata fork's native rotor size (Santa Cruz's page doesn't list it), so the plate is a generic long bracket, not confirmed as SRAM's "20" bracket.
  - **Rear:** no adapter; mount face level, 2 mm below the axle (the chainstay top there). The caliper is inboard of the chainstay (stay starts at y 0.068, caliper spans 0.036 to 0.074), so only about 5 mm of it is actually over the stay and the stay hides its lower half in a straight side view.
- **Materials:** `brake_*` entries next to the `wheel_*` ones (`Brake_Caliper`, `Brake_Adapter`, `Brake_Steel`, `Brake_PadPlate`, `Brake_Pad`, `Brake_RotorCarrier`, `Brake_Lockring`). The caliper body is gloss-black paint (metallic 0, `202022`, roughness 0.30) because SRAM's photos show paint; that is a little darker than the spec's `262626` floor. No new textures.
- **Web export:** `RotorBand_*` and `Caliper_*` skip decimation. glb is 2.8 MB.
- **Views:** `brake_front`, `brake_rear`, `brake_front_back`, `brake_rear_top`.
- **Verified:** full build and web export run; Cycles views above plus `hub_front` and `side`; front caliper clears the spokes and meets the fork pad with no gap (`brake_front_back`); rear caliper clears the seat stay and spokes (`brake_rear_top`); `gltf-transform inspect` lists all seven `Brake_*` materials plus `Wheel_RotorBand` (with its metallicRoughness texture) and `Wheel_RotorArm`; the glb in a local three.js page (Draco, RoomEnvironment) shows a brushed rotor with crisp slots and a black caliper with highlights, front and rear.
- **Not done:** heat tint on the rotor (optional in the spec); lockring serrations; the front-larger-than-rear comparison in one picture (the `side` view is from the drive side, where the cassette hides the rear rotor).

## Verified vs not

- **Verified 2026-11-10 on the merged branch (7146eac):** full build and web export run (`objects 73 triangles 2772368`, `exported web public/models/gravel-bike.glb 2.9 MB`, axles both at 76.0 mm, wheelbase 1080.1); Cycles renders at 32 samples of every default view plus `lv_*` were looked at: levers read as Rival eTap AXS next to SRAM's photos, rear tyre clears the seat tube and stays, one-piece fork crown, chain routed through both pulleys.
- **Unverified:** the merged web glb in three.js (each part was checked there separately before the merge, not together); lever articulation in the glb; blade and paddle widths (estimates); fork lateral widths (estimates); front caliper pad-to-fork joint after the fork legs moved; link/knuckle pivot positions.

## Next action

Rework the rotor and caliper geometry against SRAM's photos (see the review list under Brakes), in a fresh session on `bike-sculpt-wip`, with the strongest model available: the first attempt followed the spec but could not match shape from photos. Keep `ROTOR_D`, `cal_frame()`, the pads, the `brake_*` materials and the views; replace the outlines inside `rotor()` and the body in `caliper()`. Kevan decides when to merge to main and when to wire the model into the site hero.
