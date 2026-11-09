# Bike model accuracy review (2026-11-09)

A senior-modeller review of `bike-sculpt-wip` (b67b9ff). It covers how to get each part close to a 1:1 copy of Kevan's Stigmata, ready to animate.

## What the check found

A side silhouette of the build, overlaid on Santa Cruz's purple side photo and aligned on the axles (`blender/tools/overlay_ref.py`), shows:

- **Frame, fork and wheels match within a few mm.** The geometry-chart approach worked; don't rebuild the frame from scratch.
- **The top tube is a few mm high or thick at the seat end.**
- **The saddle sits about 25 mm higher than in the catalog photo.** That's fine if it's Kevan's own saddle height; measure it.
- **The scanned derailleur looks like crumpled foil.** Voxel remesh plus smoothing gives lumpy, wrinkled reflections, which give a CNC or cast part away instantly. Of everything visible, this is the largest realism gap.
- **The chain is a flat sawtooth ribbon.** It reads wrong up close and can't animate.
- **The cockpit hoses are silver loops under the stem.** On the real bike, the black hydraulic hoses run out of the bar tape into the front of the head tube.
- **The hoods and lever blades are generic blocks.** The catalog bike's levers are a different model from the Force AXS in the spec, so photos won't settle it.
- **The tyre tread is a large MTB knob.** The catalog tyre is a Maxxis Rambler, with fine, low, closely packed knobs.
- **The crank and chainring are generic** (a four-arm star, grey boxy arms).
- **The paint is pastel pink; the photo is lilac.** Gloss Purple Granite has metallic flake.

## Rule 0: model the bike in the garage, not the catalog

The scan showed a GX T-Type derailleur, not the X0 in the spec. Assume other parts differ too. Before modelling any more, make a parts inventory: photograph each part's printed model name, and note the following (about 30 minutes with the bike):

- Levers: Force AXS generation 1 or 2, Rival, or Apex. The hood shapes are very different.
- Cranks and chainring (8-bolt T-Type or direct mount), and the tooth count.
- Cassette: XS-1295 (X0) or XS-1275 (GX). They differ in finish and spider.
- Wheels: rim depth, spoke count, straight-pull or J-bend, hub brand.
- Tyre model and width, and the width as actually mounted.
- Rotor sizes, front and rear.
- Saddle, seatpost or dropper, bar width, stem length, and stack spacers.

Store it as a table in this folder. Every part's model then names its source.

## Source-of-truth ladder (best first)

1. **Calipers on the real part** (a $20 digital caliper is the best tool you can buy for this). Exact, and settles every argument.
2. **Manufacturer CAD and spec drawings.** SRAM service manuals (already in `sram-manual/`), Zipp and Santa Cruz geometry and spec sheets, and SRAM's frame-fit PDFs.
3. **Your scans, as measurement guides only**, and only once their scale is checked (see below).
4. **Product photos, with the camera recovered by fSpy** (free, open source, has a Blender importer). This turns a 3/4 photo into a usable blueprint. Without it, a perspective photo is off by several percent.
5. Community CAD (GrabCAD and similar), as a cross-check only; check the licence before shipping any of it.

## Scans: use them as a stencil, not as the final mesh

Object Capture is excellent for proportions and pivot locations, but poor at crisp edges and flat faces.

- **Check scale every time.** Measure two known features on the scan, such as the 12 mm thru-axle bore and the pulley diameter, against calipers. Correct any error with one uniform scale factor. Next time, put a printed ruler or checkerboard in the scan.
- **Hard parts (derailleur body, links, knuckle, lever blades, caliper, crank): rebuild over the scan.** Slice the scan with planes every 3–5 mm. Fit clean 2D outlines to the slices and the three orthographic silhouettes, then build with the script's existing `prism`/`slab`/`loft` helpers plus real bevels (0.3–1 mm). The parametric cage already proves this works; it looks better than the scanned body beside it.
- **Soft parts (hood rubber, saddle, bar tape): a remeshed scan is acceptable.** Smooth it harder, retopologise it to clean quads, and bake the scan detail into a normal map.
- **Colour:** bake the scan texture into proper materials (anodised black, polished silver, red and gold accents) instead of vertex colour. That removes the silver speckle.

## Part by part

| Part | Target | How |
|---|---|---|
| Frame | Keep it. Fix the top-tube rear end. Make tube cross-sections correct. | Tubes aren't round. Caliper the width and height every 50 mm along each tube on the real frame and loft from that table. Add the down-tube panel, cable ports and bottle bosses. Use the fSpy-matched frame-only photos for front and top views. |
| Paint | Lilac Gloss Purple Granite | Sample the mid-tone from a colour-checked photo of the real bike, in daylight with a grey card. Use a clearcoat over a base with fine metallic flake (a noise-driven normal plus metallic layer). |
| Fork | Already matches | Add the axle lever and hose port. Check the crown shape from the front. |
| Wheels | Real rim, spokes and hub | Spoke count, lacing (usually 2-cross) and nipple position from the real wheel. Rim depth and width with calipers. |
| Tyres | Correct tread | Model one tread pitch from a tyre photo and array it around the tyre (a radial array, or geometry nodes). Use the mounted width. |
| Derailleur | Clean hard surface with real pivots | Rebuild over the scan (see above). Solve the pivots from the two poses you already scanned (see Animation). |
| Cassette | Correct model and finish | Confirm XS-1275 or XS-1295. Count teeth per cog from the real cassette and check the spider pattern from the back. |
| Chain | Real links | Model one inner and one outer link (12.7 mm pitch, plates, rollers, pins), then instance them along the chain path with geometry nodes. It must be able to move. |
| Crank and ring | Correct model | Photograph the arm side-on and from above with a ruler beside it. Crank length 170 mm, Q-factor and ring offset from SRAM's spec. |
| Levers (the current session) | Correct generation; blade and paddle pivots | Hood as a smoothed scan; blade and paddle rebuilt hard-surface. Measure the hood angle on the bar and the distance from the stem centreline on the real bike. |
| Cockpit | Hoses, bar shape | Take bar reach, drop and flare from Zipp's spec sheet. Route black hoses out of the tape into the head-tube port, matching the photo. |
| Brakes | Caliper and rotor | Flat-mount caliper from SRAM's dimensions. Rotor diameter and spider from the real part. |
| Saddle and post | Kevan's setup height | Measure from the BB centre to the top of the saddle along the seat tube. |

## Wheels and tyres in detail

1. **Inventory first.** Record the rim model, depth, inner and outer width, spoke count, and straight-pull or J-bend spokes. Add the hub model, how the rotor mounts (centre-lock or 6-bolt), and the tyre model and size. The bike may not be stock.
2. **Rim.** Measure the cross-section with calipers (outer width, depth, bead shape) and lathe it around the axle. Add spoke holes and nipples.
3. **Hub and spokes.** Take flange diameters and spacing from the hub spec or calipers. Lay the spokes out procedurally: count, cross pattern (usually 2-cross), heads in or out, leading or trailing.
   - Model the dish. The rear drive side and the front rotor side are asymmetric, so their spoke angles differ.
   - Check the spoke count against a photo of the real wheel.
4. **Tyre profile.** Measure the mounted width and height at riding pressure, on Kevan's rim; a wider rim spreads the same tyre wider.
   - **Rollout check:** chalk the tyre, roll one full turn and measure the distance. Divide by π to get the true outside diameter, and compare it with the model's 719 mm (`WHEEL_R` 0.3595).
5. **Tread.** Replace the generic MTB knob.
   - Model one repeat (pitch) of the pattern from a flat-on photo of the tread with a ruler beside it.
   - Take knob height from a side photo.
   - Count the pitches around the tyre and radial-array them.
6. **Sidewall.** No logos. Put the moulded texture and casing colour (tan or black) in a normal map and material, not geometry.
7. **Animation.**
   - Each wheel's origin sits on the axle. The cassette rotates with the rear wheel (freehub).
   - Keep tyres perfectly round: a flattened contact patch would wobble when the wheel rotates.
   - At high RPM on the site, swap the spokes for a blurred-disc texture to avoid flicker.
8. **Web budget.** Tyres and spokes are the heaviest geometry. Keep silhouette-visible knobs but make each one low-poly, and bake fine detail into normal maps. Instance knobs and spokes (glTF `EXT_mesh_gpu_instancing`) instead of exporting copies.

## Making it animatable (decide this now; retrofitting costs more)

- **Every moving part is its own object, with its origin on the real pivot axis:** wheels and cassette (axle), crank and ring (BB axis), steering (fork, stem, bar and levers rotate about the 69.5° head-tube axis), dropper (slides along the seat tube), lever blade and shift paddle (their pivots), and the derailleur links, knuckle and cage.
- **Derailleur pivots, solved exactly:** you scanned the derailleur in two gear positions (`derailleur-full.usdz` and `derailleur-50T-full.usdz`). Align both scans on the hanger, then fit the rigid transform each link made between the poses. Each transform's rotation axis is that link's true pivot. This replaces the current estimated pivots with measured ones.
- **Have one "gear" value (1–12) drive everything:** the parallelogram angle, cage swing, chain path and paddle click. Use Blender drivers for rendering, and the same maths in three.js on the site.
- **Chain:** a path plus instanced links, offset along the path, so pedalling moves it.

## Right-size the accuracy

At hero size on the site (bike about 1,200 px wide), 1 mm is about 0.7 px. Errors under 2 mm are invisible in the full view. Spend the precision only where the camera gets close: the derailleur, the levers, the crank and cassette, and anywhere the shift animation zooms in (aim for 0.5 mm there). Everything else at ±2 mm is done.

For the web, keep the 1–2 MB glb budget. Use a high-detail master in Blender, bake small detail (tread, knurling, texture) into normal maps, compress meshes (Draco or meshopt), and keep about 150–300k triangles total.

## Suggested order

1. Parts inventory plus a caliper session on the real bike (Kevan; about 1 hour).
2. Lever (in progress): correct generation, scan-guided hard-surface blade.
3. Derailleur: rebuild hard-surface over the scan, and solve pivots from the two scans.
4. Chain as instanced links.
5. Cockpit hoses and paint colour (cheap, large visual gain).
6. Crank, ring, cassette and tyres from the inventory.
7. Frame cross-sections from the caliper table.
8. Rig plus a test gear-shift animation, then the web export.
