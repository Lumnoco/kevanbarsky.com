# Third-party code, fonts and assets

| What | Version | License | Notes |
| --- | --- | --- | --- |
| [Astro](https://astro.build) | 7.4.12 | MIT | Site framework (build-time) |
| [three.js](https://threejs.org) | 0.187.0 | MIT | 3D rendering, including the RoundedBoxGeometry, MeshSurfaceSampler, BufferGeometryUtils and RoomEnvironment add-ons |
| [GSAP](https://gsap.com) | 3.15.1 | [GSAP Standard License](https://gsap.com/standard-license) | Free for all uses, but not an OSI open-source license. Only ScrollTrigger is used; easy to drop if a fully open-source stack matters |
| [Lenis](https://github.com/darkroomengineering/lenis) | 1.3.27 | MIT | Smooth scrolling for the scroll-camera scenes (bike/kit); loaded only on that path |
| [Rapier](https://rapier.rs) (@dimforge/rapier3d) | 0.21.0 | Apache-2.0 | Physics for the older hero pile and Zoë's game; the engine ships as a separate `.wasm` file |
| [vite-plugin-wasm](https://github.com/Menci/vite-plugin-wasm) | 3.6.0 | MIT | Build-time: lets Vite bundle Rapier's `.wasm` |
| [Special Gothic Expanded One](https://github.com/google/fonts/tree/main/ofl/specialgothicexpandedone) via @fontsource/special-gothic-expanded-one | 5.3.1 | SIL OFL 1.1 | Titles. Self-hosted, no Google Fonts request |
| [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) via @fontsource-variable/atkinson-hyperlegible-next | 5.3.1 | SIL OFL 1.1 | All other text. Self-hosted |
| [Permanent Marker](https://github.com/google/fonts/tree/main/apache/permanentmarker) | 1.001 | Apache-2.0 | Handwriting on the cinema camera's tape label, turned into 3D shapes when the model is built (`blender/fonts/`); the font itself is not served |
| [Barlow](https://github.com/jpt/barlow) Bold, Medium | 1.408, 1.422 | SIL OFL 1.1 | Lettering on the plasma light and telephoto, turned into 3D shapes when the model is built (`blender/fonts/`); the font itself is not served |

## 3D models

None to list. Zoë's model is covered by `CONTENT-LICENSE.md`. The other objects are our own: most are built in code from three.js primitives in `src/scenes/`,
and the realistic ones (KEV-553) are modelled by our Blender scripts in `blender/models/` and built
with `scripts/build-models.sh`. Photos and manuals used for measuring are not in the repo. If a
downloaded model is ever shipped, list it here with its source URL and license (CC0 preferred).

## Embedded projects

`public/apps/bag-designer/` is a copy of Kevan's own Bag Designer app (Lumnoco/bag-designer).
`public/apps/bag-designer/SOURCE.txt` records the commit it came from.
