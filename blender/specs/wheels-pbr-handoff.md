# Handoff: wheels and tyres, correct PBR materials

Written 2026-11-09 for a fresh session. Branch `bike-sculpt-wip`. Read `blender/HANDOFF.md` first for how to build and render.

## Goal

The wheels and tyres must look physically right in Cycles **and** in the exported glb (three.js). Kevan's decision: **generic rim, hub, spokes and rotor geometry is fine.** Guesstimate the shapes; don't measure or scan anything. The work is the materials.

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
| Tyre sidewall | `#2f2d2b`; or tan `#b08a5c` if Kevan says tan-wall | 0 | 0.70 | Faint moulded texture in the normal map (fine radial ribbing). No text or logos. |
| Rim (carbon, matte UD) | `#2a2a2c` | 0 | 0.45 | Clear coat 0.3, coat roughness 0.3. Subtle unidirectional fibre streaks in roughness and normal. No logos. |
| Spokes (black stainless) | `#3a3a3c` | 1 | 0.40 | |
| Nipples (alloy, black or silver) | `#3a3a3c` or `#c8c8c8` | 1 | 0.30 | |
| Hub shell (black anodised) | `#2e2e30` | 1 | 0.35 | |
| Hub end caps and axle (machined alloy) | `#c8c8c8` | 1 | 0.22 | Anisotropic roughness, if the glb path allows (see below). |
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

1. A Cycles close-up of the rear and front hubs, plus a 3/4 wheel view, looks right next to the reference crops. Add a `wheels` view to `VIEWS` for this.
2. `npx @gltf-transform/cli inspect public/models/gravel-bike.glb` lists the wheel materials, with their textures and extensions.
3. The glb renders correctly in a three.js viewer run locally. Use the three.js editor or a small local page with an HDR environment; don't upload the model to any website. Check the tyres aren't black voids, the rim has a soft sheen, and the rotor reads as brushed steel.
4. Before and after screenshots are sent to Kevan.
5. `blender/HANDOFF.md` is updated (rewritten, not appended). Commits are pushed to `bike-sculpt-wip`.

## Out of scope

Measuring real parts, tread or rim shape accuracy, spoke lacing accuracy, and any animation rigging (see `accuracy-review.md`).
