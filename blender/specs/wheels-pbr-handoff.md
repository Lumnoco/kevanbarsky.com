# Handoff: wheels and tyres, correct PBR materials

Written 2026-11-09 for a fresh session. Branch `bike-sculpt-wip`. Read `blender/HANDOFF.md` first for how to build and render.

## Goal

The wheels and tyres must look physically right in Cycles **and** in the exported glb (three.js).

Kevan's decisions:
- **Hubs:** based on Chris King hubs.
- **Rims:** carbon, about 30 mm deep.
- **Tyres:** Silca Protocol RCG-1 gravel tyre (https://silca.cc/products/protocol-rcg-1-gravel-tire).
- **Spokes and rotor:** generic is fine. Guesstimate; don't measure or scan anything.

## Tyres: Silca Protocol RCG-1

**From Silca's page:**
- sizes 700×45, 700×50 and 700×55 (ETRTO 45-622, 50-622, 55-622);
- 460 g at 45 mm;
- 120 TPI race casing with carbon bead.

**Tread:** low, ramped, directional centre tread, with raised, elongated side knobs for cornering.

**Not on the page:** knob dimensions, sidewall colour, and measured width. Get them from Silca's product photos:
- `rcg1sidesquare_…png` (side view);
- `rcg1square_…png` (3/4 view);
- the `Protocol_RCG1-*-preview` images.

The URLs are on the product page. Ask Kevan before downloading them, then save them to `reference/stigmata/tyre/`.

- **Size: 700×50 (Kevan, 2026-11-09).** The current profile in `tire()` is about 45 mm wide (±0.0225), so widen it to about 50 mm and make it about 2–3 mm taller, keeping the bead seat on the rim fixed.
  - The outside diameter grows to about 724 mm. Update `WHEEL_R` (currently 0.3595) to the new tread-top radius, so the bike still sits on the ground.
  - Silca's FAQ says measured width grows about 1 mm for every 2 mm of extra rim width, so 50 mm on a 25 mm-wide rim is about right.
  - **Clearance:** render a top view and a rear view, and check the 50 mm tyre clears the chainstays, seat stays and fork crown with a few millimetres to spare. Santa Cruz's published tyre clearance for the Stigmata is the limit; if the tyre hits anything, report it to Kevan rather than moving frame tubes.
- **Tread geometry:**
  - Replace the Rambler-like knobs in `tire()` with the RCG-1 pattern: a low, ramped, directional centre (chevron or arrow-shaped pieces pointing the right way for rotation, about 1 mm tall), plus elongated, taller shoulder knobs.
  - Count the pitches around the tyre from the side photo.
  - Make sure the direction is right on both wheels: the arrow tips point forward at the top of the tyre.
- **Sidewall: tan (Kevan, 2026-11-09).**
  - Only the casing sidewall is tan. The tread and the black rubber band around the bead and shoulder knobs stay black.
  - Match where the black stops, and the exact tan, to Silca's tan-wall photos.
  - The border should be crisp: a material boundary on the geometry, or a baked mask. No text or logos.

## Hubs: Chris King R45D style

The right Chris King model for this bike is the **R45D**, their road and gravel disc hub. Use the centre-lock, 12×100 mm front and 12×142 mm rear thru-axle versions, with an **XD driver** (SRAM's 10–52 T-Type cassette needs one). Build the shapes in the existing `HUB_F` / `HUB_R` lathe profiles.

- **Dimensions:** Chris King publishes flange diameter and centre-to-flange distances for spoke-length calculators. Use them for the flange radii and positions. Use the published spoke count (24 or 28) if one is listed; otherwise keep 24.
- **What makes it read as a Chris King:**
  - a slim shell that narrows smoothly from each flange to a waisted centre;
  - crisp, thin flanges with chamfered spoke holes;
  - a short, smooth-sided rear freehub body next to the drive-side flange;
  - stepped, machined end caps;
  - no logo (the bike is logo-free).
- **Finish:** Chris King anodising is glossy and even, more like polished-then-anodised than bead-blasted. Use metallic 1 and roughness about 0.2–0.25, with the end caps in the same colour.
- **Colour:** default to black (`#2e2e30` base). Chris King offers many colours, so make it one variable (`HUB_COLOR`) Kevan can change.

## Rims: about 30 mm deep carbon

The current rim profile in `rim()` already runs from radius 0.3132 at the bead hook to 0.2809 at the spoke bed: **about 32 mm deep.**

- Set it to **30 mm**. Raise the spoke-bed points so the innermost radius is about 0.2832.
- Keep a modern rounded U-shape about 25 mm wide externally. That matches the current ±0.0158 profile.
- Move the spoke end and nipple radius (`0.2800` and the `pr` lines in `wheel()`) by the same amount, so the spokes still end inside the rim.
- Keep the tyre's bead seat where it is, so the tyre and the wheel's outer diameter don't change.

## Constraint: another session may be editing `gravel_bike.py`

A brake-lever session may be working in the same file. Before starting, run `git pull` and check `git log -3`. Keep edits to:

- the `# ==== wheels` section (`tire`, `rim`, `wheel`, about lines 532–640);
- new wheel-only entries in the material dictionary `M`.

**Don't change shared materials** (`anod_black`, `alloy`, `steel`, `rubber`, `red`): the drivetrain and cockpit use them too. Create `wheel_*` copies instead. Commit small and often so conflicts stay trivial.

## Where things stand now

- **Geometry already exists:** a lathed tyre with a 240-pitch Rambler-like tread, a lathed carbon rim, lathed hubs, 24 spokes per wheel, nipples, a centre-lock rotor (steel band with holes, black arms), and valves with red caps.
- **Materials are flat Principled values with no textures.** `mat()` sets base colour, metallic, roughness and an optional clear coat. Nothing has UVs.
- **Physically wrong values today:**
  - `anod_black` uses metallic 0.7 on spokes, hubs and the rotor carrier. Metallic must be 0 or 1. Anodised aluminium is a metal: use metallic 1 with a dark base colour.
  - Black base colours are near zero (`0d0d0e`, `1d1b1a`). Real black rubber and carbon have an albedo of about 0.02–0.04 linear (sRGB around `#262626`–`#363636`). Darker than that renders as a void and looks CG.
  - Tyre, rim and rotor have uniform roughness, so they look like plastic toys.

## What to build

### 1. Materials

Values are starting points; tune them by eye against the references below.

| Material | Base colour (sRGB) | Metallic | Roughness | Other |
|---|---|---|---|---|
| Tyre tread rubber | `#2b2a29` | 0 | 0.80–0.92, varied by texture | Specular IOR level about 0.4. Knob tops slightly smoother (worn), about 0.72. |
| Tyre sidewall (tan) | `#b08a5c` to start; match Silca's photo | 0 | 0.70 | Faint moulded texture in the normal map (fine radial ribbing). No text or logos. |
| Rim (carbon, matte UD) | `#2a2a2c` | 0 | 0.45 | Clear coat 0.3, coat roughness 0.3. Subtle unidirectional fibre streaks in roughness and normal. No logos. |
| Spokes (black stainless) | `#3a3a3c` | 1 | 0.40 | |
| Nipples (alloy, black or silver) | `#3a3a3c` or `#c8c8c8` | 1 | 0.30 | |
| Hub shell and end caps (Chris King anodised) | `HUB_COLOR`, default `#2e2e30` | 1 | 0.20–0.25 | Glossy, even. |
| Thru-axle and lever (machined alloy) | `#c8c8c8` | 1 | 0.22 | Anisotropic roughness, if the glb path allows (see below). |
| Rotor braking band (stainless) | `#b4b4b6` | 1 | 0.30 | Concentric sanded roughness pattern. An optional faint blue/gold heat tint near the inner edge. |
| Rotor arms and carrier | `#2e2e30` | 1 | 0.35 | |
| Valve stem | `#c0c0c0` | 1 | 0.25 | |
| Valve cap | `#c4161c` | 0 | 0.40 | |

**Reference photos:** `reference/stigmata/santacruz-side-*.png`, the hub crops near pixel (705, 1195) and (2290, 1163), and `review-photos/`.

### 2. UVs

Add UVs so textures can map:

- **Tyre and rim:** cylindrical unwrap. U runs around the wheel; V runs across the profile. Lathe meshes make this easy: U = angle / 2π, V = profile index / count.
- **Rotor band:** planar projection, for the concentric pattern.
- Spokes, hubs and the valve need no textures.

Generate UVs in the build script (`lathe()` and `annulus()` can emit them), so the build stays reproducible.

### 3. Textures that survive glTF export

**Procedural shader nodes do not export to glTF.** Anything built from noise or wave nodes must be **baked to images**:

- tyre roughness and normal: one tileable strip, about 1024×128, repeated around the wheel;
- sidewall normal;
- rim fibre roughness and normal;
- rotor roughness.

Keep each image at 1k or smaller and pack them into the glb. The whole web glb is currently 1.3 MB; keep the wheels' added textures under about 1 MB. Bake in the build script, or bake once and commit the PNGs under `blender/textures/` (check their size first).

What the Blender glTF exporter does with Principled settings:

- Clear coat exports as `KHR_materials_clearcoat`.
- Specular IOR level exports as `KHR_materials_specular`.
- Anisotropy exports as `KHR_materials_anisotropy` (Blender 4.x). Three.js supports all three.
- Thin film, coat tint and similar inputs may not export: check before relying on them.
- Metallic and roughness must come from one texture (glTF packs them into one image), or from plain values.

### 4. Web export

The web pass decimates every object over 4,000 triangles, which can smear UVs on the tyre. If it does, exempt the tyres and rims from decimation and cut their lathe segment counts instead.

## Done means

1. The hubs read as Chris King R45Ds, and the rim is about 30 mm deep, checked by printing the profile's radii from the build log.
2. A Cycles close-up of the rear and front hubs, plus a 3/4 wheel view, looks right next to the reference crops. Add a `wheels` view to `VIEWS` for this.
3. `npx @gltf-transform/cli inspect public/models/gravel-bike.glb` lists the wheel materials, with their textures and extensions.
4. The glb renders correctly in a three.js viewer run locally. Use the three.js editor or a small local page with an HDR environment; don't upload the model to any website. Check the tyres aren't black voids, the rim has a soft sheen, and the rotor reads as brushed steel.
5. Before and after screenshots are sent to Kevan.
6. `blender/HANDOFF.md` is updated (rewritten, not appended). Commits are pushed to `bike-sculpt-wip`.

## Out of scope

Measuring real parts, exact knob dimensions, spoke lacing accuracy, and any animation rigging (see `accuracy-review.md`).
