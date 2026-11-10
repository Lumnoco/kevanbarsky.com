# Handoff: brake rotors and calipers, correct PBR materials

Written 2026-11-09 for a fresh session. Branch `bike-sculpt-wip`. Read `blender/HANDOFF.md` first for how to build and render, then `blender/specs/wheels-pbr-handoff.md` for the texture and glTF rules this work reuses.

## Goal

The brakes must look physically right in Cycles **and** in the exported glb (three.js).

Kevan's decisions (2026-11-09):
- **Rotors:** SRAM HS2 centre-lock (https://www.sram.com/en/sram/models/rt-hs-2-a1). **Front 180 mm, rear 160 mm.**
- **Calipers:** SRAM Rival flat-mount, front and rear. This replaces the "Force style" caliper in the script and the Force calipers listed in `HANDOFF.md`.
- Logo-free, like the rest of the bike: no RIVAL or SRAM wordmarks, no printed rotor text.

## Facts from SRAM's HS2 page

- 2.00 mm thick stainless rotor.
- Sizes 160, 180, 200 and 220 mm; 6-bolt or Center Lock. Use Center Lock, with SRAM's lockring.
- "Recessed spokes with thermal dissipating paint": the arms sit below the braking surface and are painted matt black.
- A new brake-track pattern (the slanted slots).

Everything else below about real parts is a hypothesis until a manufacturer photo or document confirms it.

## Where things stand now

All in `blender/gravel_bike.py`:

- **Rotor:** built inside `wheel()` (about lines 828–880), with every dimension hardcoded for 160 mm: wavy outer edge at radius 0.0792, inner edge 0.0585, 24 slanted slots centred at 0.0715, 3 small holes at 0.0735, 6 swept arms from 0.030 to 0.061, hex carrier, rivets, lockring. Traced by eye from `reference/stigmata/rotor/hs2-160-cl.png`.
- **Rotor materials:** `wheel_rotor_band` (stainless with the baked concentric roughness map `wheel_rotor_mr.png`) and `wheel_rotor_arm` (black paint). The lockring and carrier also use the paint material.
- **Caliper:** `caliper()` (about lines 908–934) is a generic faceted block: two half-bodies, a bridge, a hose boot and two bolt heads. It sits 66 mm from the axle on both wheels and uses the shared `anod_black` material, which is wrong (metallic 0.7, near-zero base colour).
- **Fork mount:** one `rbox` tab on the left fork leg (about line 520), placed for a 160 mm rotor.
- **Open from the wheels work:** the rotor has never been checked in three.js, and it has no heat tint.

## What to build

### 1. Rotor: one function, two sizes

Pull the rotor out of `wheel()` into `rotor(c, label, rotor_y, diameter)` and call it with 0.180 for the front and 0.160 for the rear.

- **Reference first.** Find SRAM's product photo of the 180 mm Center Lock HS2. Ask Kevan before downloading it, then save it to `reference/stigmata/rotor/`. Don't just scale the 160 mm drawing: larger rotors keep roughly the same braking-track width and get longer arms.
- **Starting numbers for 180 mm** (check each against the photo):
  - outer edge 0.0892 with the same 0.8 mm wave;
  - track width unchanged, so the inner edge is about 0.0685;
  - slot centres at about 0.0815, small holes at about 0.0835;
  - slot count taken from the photo (27 if it can't be counted, which keeps the 160 mm spacing);
  - arms reach from the same carrier out to the new inner edge.
- **Recessed arms.** The arms are 2.2 mm thick today, thicker than the 2.0 mm track. Make them about 1.6 mm and centred, so the track stands proud on both faces.
- **UV fix.** `planar_uv_obj(band, c, 0.082)` hardcodes the 160 mm half-width. Pass the rotor's outer radius plus 2 mm, or the 180 mm band's UVs fall outside 0–1 and the concentric texture wraps.
- **Print the result.** Log each rotor's outer and inner radius during the build, the way the rim profile is logged.

### 2. Calipers: SRAM Rival flat-mount

Rebuild `caliper()` from manufacturer photos, the same way the derailleur and cassette were done.

- **Which Rival?** There are two generations: Rival eTap AXS (D1, 2021) and the newer Rival AXS (E1). Default to D1. Ask Kevan for one phone photo of his rear caliper to confirm; it also gives a second viewing angle.
- **References.** SRAM's product photos plus bike-components.de's (outer, inner and top views), saved to `reference/stigmata/caliper/`. SRAM's service manual has an exploded view showing the two halves, pistons, pads and bolts. Ask Kevan before downloading.
- **What makes it read as a Rival caliper** (confirm against the photos):
  - a compact two-piece body, rounder and plainer than the faceted Force block, joined by two silver body bolts on the outboard face;
  - an open window on top with the pad backing plates, the pad spring and the pad retention pin visible;
  - a banjo bolt and hose leaving the inboard half;
  - a bleed screw near the top;
  - satin black finish.
- **Pads.** Model two thin pads, each a steel backing plate plus a friction block, either side of the rotor with about 0.3 mm of air. This is what sells a close-up.
- **Outlines.** Trace in the caliper's own frame (`Tn` along the rotor, `R` radial) and build with `bprism` and real bevels (0.5–1 mm). Keep the function returning `p, Tn, R`: the brake hoses further down attach to it.

### 3. Mounting for the two rotor sizes

- **Rear, 160 mm.** The caliper bolts straight onto the chainstay with no adapter. Keep it about where it is and check the pads sit fully on the braking track.
- **Front, 180 mm.** Move the caliper 10 mm further from the axle (0.066 → 0.076), so the pads sit on the larger track.
  - On a real bike, a flat-mount front caliper sits on a thin adapter plate that bolts to the fork, and going from 160 to 180 mm uses SRAM's "20" bracket. Check the Stigmata fork's native rotor size on Santa Cruz's site before modelling this.
  - Add the adapter plate between the fork tab and the caliper: a black anodised bar about 5 mm thick with two bolt heads.
  - Move or lengthen the fork tab at about line 520 only as far as needed to meet the plate. Don't reshape the fork leg.
- **Clearance.** Render both brakes from behind and from above. Check that the 180 mm rotor and the caliper clear the fork leg and spokes, and that the rear caliper clears the seat stay and spokes. If something collides, report it to Kevan rather than moving frame or fork tubes.

### 4. Materials

Values are starting points; tune them by eye against the photos. Metallic is always 0 or 1, and no base colour is darker than about `#262626`.

| Material (dictionary key) | Base colour (sRGB) | Metallic | Roughness | Other |
|---|---|---|---|---|
| Rotor braking band (`wheel_rotor_band`, exists) | `#b8b8ba` | 1 | 0.30 from the baked concentric map | Keep. Optional heat tint: see below. |
| Rotor arms, thermal paint (`wheel_rotor_arm`, exists) | `#26262a` | 0 | 0.60 (now 0.42) | Matt paint; specular 0.4. |
| Rotor carrier (`brake_rotor_carrier`, new) | `#2a2a2c` | 1 | 0.40 | Black anodised aluminium, not paint. |
| Lockring (`brake_lockring`, new) | `#2e2e30` | 1 | 0.35 | Black anodised aluminium. |
| Rotor rivets (`brake_steel`, new) | `#c2c2c4` | 1 | 0.30 | Shared with the caliper hardware. |
| Caliper body (`brake_caliper`, new) | `#2a2a2c` | 1 | 0.50 | Satin black anodised. If the photos show a painted look with soft, wide highlights, switch to metallic 0, roughness 0.5. |
| Adapter plate (`brake_adapter`, new) | `#2a2a2c` | 1 | 0.40 | |
| Body bolts, banjo, bleed screw, pad pin, mount bolts (`brake_steel`) | `#c2c2c4` | 1 | 0.30 | |
| Pad backing plate (`brake_pad_plate`, new) | `#8c8c8e` | 1 | 0.45 | |
| Pad friction block (`brake_pad`, new) | `#3a3632` | 0 | 0.90 | |
| Pad spring (`brake_steel`) | `#c2c2c4` | 1 | 0.30 | |
| Hose and boot | existing `gloss_black` | | | Leave as is. |

- **Don't change shared materials** (`anod_black`, `alloy`, `steel`, `rubber`, `gloss_black`): other parts use them. Add the new `brake_*` entries next to the `wheel_*` ones, with Blender material names `Brake_*`.
- **Textures.** Only the rotor band needs one, and it already has it. Plain values are right for the caliper; don't add UVs or baked maps to it unless a close-up render looks like plastic. If a texture is added, bake it with numpy in `wheel_textures()` style and keep the total added size under 300 kB (the web glb is 2.8 MB).
- **Heat tint (optional, last).** A faint straw-to-blue band near the inner edge of the braking track. Bake it into a base-colour image for the band rather than using thin film, which may not export to glTF. Skip it if it doesn't look convincing.
- **Procedural shader nodes don't export to glTF.** Anything that isn't a plain value must be a baked image.

### 5. Web export

The web pass decimates every object over 4,000 triangles. The slotted rotor bands and the calipers may be over that. If the slots or the caliper edges smear, exempt `RotorBand_*` and `Calipers` from decimation (the way `Tire*` and `Rim_*` are) and lower their segment counts instead.

## Constraints

- Another session may be editing `gravel_bike.py` (brake lever). Run `git pull` and `git log -3` first. Keep edits to the rotor block, `caliper()`, the fork tab line, the material dictionary and `VIEWS`. Commit small and often.
- `src/scenes/bike-parts.ts` is the older hand-built three.js bike. Leave it alone.
- Create a Linear issue before starting and link the commits.
- Use the cheapest model that can do the job (sonnet for the implementation). Send build output to a file and grep it.

## Done means

1. The build log prints rotor radii of about 0.090 (front) and 0.080 (rear).
2. New Cycles views `brake_front` and `brake_rear` (add them to `VIEWS`) look right beside the SRAM photos: Rival caliper shape, pads visible on the track, recessed black arms, brushed steel band.
3. A whole-bike side render shows the front rotor visibly larger than the rear, and the front caliper sitting on its adapter with no gap or overlap at the fork.
4. `npx @gltf-transform/cli inspect public/models/gravel-bike.glb` lists the `Brake_*` and rotor materials.
5. The glb renders correctly in a three.js page run locally (don't upload the model anywhere): the caliper is not a black void, the rotor band reads as brushed steel, and the slots are crisp.
6. Before and after screenshots are sent to Kevan, with a clear list of what was verified and what was only built.
7. `blender/HANDOFF.md` is rewritten (parts list says Rival calipers, 180/160 HS2 rotors). Commits are pushed to `bike-sculpt-wip`; nothing is merged to main.

## Out of scope

Measuring real parts, piston and seal internals, the brake levers and hoses beyond re-attaching the hose ends, and any animation rigging.
