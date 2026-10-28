# Hero concepts

The home page hero is swappable: each concept is one file in `src/scenes/` that returns a
three.js scene plus one camera pose per story chapter. Register it in `src/scenes/index.ts`
and set `heroScene` in `src/data/site.ts`. The page text never depends on the scene.

## 1. The kit (built, the v1 hero; still in `kit.ts`)

A high-speed cinema camera, a camera drone and a tripod LiDAR scanner stand in a line.
Scrolling flies the camera along it, one tool per chapter (high-speed imaging, aerial,
3D capture). In the last chapter the whole kit dissolves into a blue point cloud, as if
it had scanned itself, which leads into the patents and product work.

- Built entirely from three.js primitives: no downloaded models, no licenses to track.
- Easy upgrade path: swap any primitive object for a real glTF model later.

## 2. One frame at high speed

A rocket engine on a test stand, with a high-speed camera in the foreground. Scrolling
scrubs time: startup, the plume forming shock diamonds, shutdown. The kind of footage
Kevan shot at Vector Launch for the engineers.

- Strong, cinematic, unmistakably "high-speed imaging".
- Needs a procedural plume shader (doable, more work than concept 1).
- Worth a gut check: Kevan left Vector when it pivoted to weapons, and a rocket-first hero
  may read as aerospace or defense to some visitors.

## 3. Capture to stream (live: `bike.ts`, chosen 2026-10-27)

Built procedurally: Kevan's gravel bike made from three.js primitives, with no scan needed and no
logos. Frame geometry follows the maker's size chart (LG, his size); parts and paint follow his photo.
The scroll runs the pipeline backwards to match the product-first story: the finished bike;
streaming in behind a glowing seam (solid on one side, points on the other); next to a
blocky, heavy version (the miris.com/vs chapter); a rider's-view wireframe around a lit bike
computer (the Garmin app); and finally the point cloud, with the scanner that captured it.
A real scan of Kevan's bike (below) can replace the procedural model later.

Original idea: a real object from Kevan's own projects (the espresso machine or the bike) sits on a
turntable. A scanner sweep turns the photo-real object into points, then it streams back
in at increasing detail, echoing the patents on capture density, decimation and backfilling.

- Most personal, and closest to the grad-school research interest (capture designed for use).
- Needs a real capture: a phone scan (e.g. Scaniverse or Polycam) exported as a Gaussian
  splat, cleaned in SuperSplat, shown with Spark, compressed to a few MB.
- Could replace the point-cloud finale of concept 1 instead of being a separate hero.
