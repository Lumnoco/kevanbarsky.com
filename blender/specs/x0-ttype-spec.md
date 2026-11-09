# SRAM X0 Eagle T-Type (Transmission) geometry spec for gravel_bike.py

Frame: mm from the rear axle centre, X forward, Z up, drive side = -Y, dropout outer face y = -84.5, chain line y = -48.5.
Written 2026-11-09. Every number is tagged: **[M]** measured from an image, **[S]** spec/standard, **[E]** estimate.

## 0. Sources and honesty about the gap

- Studio shot `reference/stigmata/derailleur/sram-x0-ttype-studio.png` (outboard 3/4), `bc/*.jpg` (outer / inner / rear 3/4), `sram-manual/*` (SRAM service-manual renders, near side-on, cage in purple), `cassette/086f52237b998a55.jpg` (XS-1295 face on).
- **Scale for the studio shot [M]:** the lower pulley (14 T, outer diameter about 60 mm, see D) measures about 220 px, giving **3.67 px/mm**. Cross-check: axle bolt to lower-pulley centre = 196 mm, equal to the code's |L| (195.7 mm), and axle bolt to red ring = 133 mm, equal to the code's |PIV| (133.5 mm). Two independent matches, so the scale is good to about 5 %. The shot is 3/4, so lengths across the view (Y direction) are foreshortened; treat in-plane numbers as +/-5 mm.
- Web: SRAM's service page lists RD-X0-E-B1, 466 g with battery, aluminium cage, steel pulley bearings, T-Type chain, max 52 T (https://www.sram.com/en/service/models/rd-x0-e-b1). It links the user manual (https://docs.sram.com/en-US/publications/5jblJ4SRpeHwjcuWG1vPy4/UM%20-%20Transmission, a JS viewer; WebFetch returned only the title) and a 72 MB 2026 spare-parts catalogue (https://www.sram.com/globalassets/document-hierarchy/spare-parts/spare-parts-catalog/2026-sram-spare-parts-catalog.pdf, not downloaded). **No service manual with dimensions or exploded diagram was readable. This spec comes from the images.** I saved the frame-fit PDF (`reference/stigmata/derailleur/web/eagle-transmission-frame-fit.pdf`); I could only render its cover, so it is unread and may hold chain-line numbers worth checking.
- No tooth-height or thickness figures for XS-1295 / X-SYNC exist on retailer pages (searched); section D uses ISO 606 geometry plus estimates.

## A. Anatomy (what a mechanic calls things)

Drive side (outboard) view, bike facing right. Top to bottom:

1. **Full mount / hanger arm** (SRAM "full mount"): a tapered black arm with a brushed-silver bevelled front edge and an "X0" logo. It bolts **on the axle**, no separate hanger and no B-screw. Its top is a round boss with the **axle bolt** (8 mm hex, 35 N-m; the studio shot prints "8mm 35Nm" on it). Fixed to the frame.
2. **Battery** (AXS): black block clipped to the **rear** (-X) of the arm's lower end, with a release latch (red on some colourways, see bc/8cb03...). Fixed.
3. **B-knuckle / motor housing**: black block hanging off the arm's lower end. Holds the motor and gear train. The small round **AXS pairing button** is on its outboard face. Fixed relative to the arm. Parallelogram **upper-rear pivots** are on it.
4. **Outer link** (outboard, thicker, black, with a lighter bevelled top edge): runs from the B-knuckle forward and down to the P-knuckle. Two pins, one each end.
5. **Inner link** (inboard of the outer link, partly hidden): same length, parallel. Carries the gold/brass **spring** visible in the studio shot (a return spring along the link). The motor drives the parallelogram, so the P-knuckle slides sideways across the cassette.
6. **P-knuckle** (big black housing with the eagle logo on its outboard face): holds the clutch/damper and the **cage lock**. It is a rounded block, **not** a drum centred on the cage pivot (see B).
7. **Cage pivot boss**: a small round boss at the **lower-rear end of the P-knuckle**, with a **red ring** around its screw in the studio shot (black in SRAM's renders) and red "A/B" marks beside it. The cage rotates about this axis.
8. **Cage** (aluminium, one rigid piece in two plates): the long **outer plate** runs from the pivot boss down to the lower pulley and ends in an angular **foot guard** that wraps the lower pulley on the outside. An **inner plate/bridge** (an open loop in the render) joins the pivot area to the foot on the inboard side and carries the upper-pulley bolt.
9. **Upper pulley**: 12 T (E: counted ~12 teeth in studio shot; SRAM page does not list it; the claim is not verified). Sits **between the plates, right behind the pivot boss**, mostly hidden behind the P-knuckle in outboard view. Its bolt head is small and black (visible in the manual's Setup-mode render).
10. **Lower pulley**: 14 T (E, same caveat), at the foot. Silver/gunmetal bolt through the outer plate. Both pulleys are black with deep roots, thick teeth, and open spokes/windows.

Moves: parallelogram pivots (4 pins, axes along Y) swing the P-knuckle forward/inboard-outboard; cage rotates about the pivot boss (chain tension from the clutch). Fixed: arm, battery, B-knuckle. Colour: all black anodised; silver bevel on the arm's front edge and a silver ring/trim on the arm's inner panel; red ring at pivot; gold spring; steel pulley bolts.

## B. Part geometry (side outlines, mm from axle)

All outlines [E] from the studio shot at 3.67 px/mm unless noted. Y extents are the current script's values kept unless I say otherwise (they look plausible; I have no section view to check them).

**Hanger arm.** Boss circle centre (0,0), R 15, y -84.8 to -99.5 (bolt stands to -104). Arm outline CCW: (-14,-6) rear top, (-27,-56) rear bottom, (-13,-62) bottom chamfer, (11,-56) front bottom, (16,-4) front top. So it **tapers from 30 mm wide at the boss to 38 mm wide at the bottom and leans rearward ~8 degrees**, and the front edge is the silver bevel (a 3 mm wide 45 degree chamfer along it, brushed silver). Thickness y -85.5 to -97.2. Current model: arm is a near-vertical blob with the boss at the **wrong width ratio** (too narrow at the bottom) and the trim is a centre panel instead of a front-edge bevel.

**Battery.** Block x -50..-27, z -22..-56 [M, studio px 245-330 / 175-300]. Corners rounded R 4 mm, front face flush against the B-knuckle. y -68.5 to -93.5. Current BATT outline is near this; fine. Release latch at its rear-lower corner, 8 mm wide.

**B-knuckle / motor housing.** x -27..+3, z -33..-68, a rounded rectangle with the top-front corner chamfered to meet the arm; y -64 to -90.5. AXS button at (-12,-57), R 3 mm (current code puts it at (-9,-68), too low). A raised flat panel on the outboard face with a slight recess round the button.

**Outer link.** Pins: upper (19,-52), lower (71,-86) [M, from studio]. Length 62 mm, slope **33 degrees below horizontal (current model 45 degrees: too steep)**. Body is a long straight bar, 16 mm deep (perpendicular), with a flat bevelled upper face and a lighter chamfer, y -91.2 to -96.2 (5 mm thick, kept). Ends are rounded R 8. A lightening window is **not** visible on the outer link; current code cuts a slot there (remove). Pin heads R 3.5, silver.

**Inner link.** Pins (9,-66) and (61,-100) (parallel to outer, 10 mm below it, inboard). y -66.5 to -75, 15 mm deep, plain black. Spring: along the **upper face of the inner link**, 6 turns, brass, R 3 mm, visible between the links. Current spring lies at y -81.5 with a 3 mm radius; keep y but shorten to ~35 mm.

**P-knuckle.** A big rounded block, centre about (78,-101) [M], ~38 mm long x 34 mm deep, outer face rounded and slightly domed with the eagle logo, y -60 to -90.5. It overhangs forward of the cage pivot boss by ~20 mm. **Current model centres a round drum on the pivot (60,-119): wrong.** The lower-rear lobe of the block carries the cage pivot boss.

**Cage pivot boss.** At **PIV = (54..60, -121..-119)** (agrees with the code: 133 mm from the axle in both). Cylinder axis Y, R 12, y -90.5 to -96.5, black, with a red ring (R 4.5, 1 mm wide) around a small screw. Not a 15 mm cover.

**Cage outer plate.** Pivot boss -> lower pulley L: a straight tapered arm 18 mm wide near the pivot to 24 mm at the foot, 4 mm thick, y -57.8 to -55.2 at the foot, stepping inboard from the boss (y -96) down to -57 by an angled jog (the slotted section of the current model does this). Cut-outs: one long slot (about 6 x 28 mm) in the upper half, as the current model has (the studio shot shows 2 slots: keep). **Foot guard**: angular quad with one cut corner, 62 x 44 mm, wrapping L with windows between the pulley spokes.

**Cage inner plate/bridge.** y = chain line +6 to +9 (-42.4 to -39.4 is inboard... the code adds this to CHAIN_Y, giving -42.4..-39.4; keep). A loop from the pivot area to the foot, 10 mm wide, with the upper-pulley bolt at U.

**Pulleys.** 12 T / 14 T [E], tooth width 3.4 mm at tip narrowing in the root; the ring is 5.4 mm wide between faces (current 2.8 mm thick: **too thin**, make it 4.0-4.5 mm), spokes thicker than 2 mm.

### Where the current positions are wrong

Cage-internal geometry measured on two independent images (studio shot, and the manual's Setup-mode render, scaled with axle->pivot = 133 mm):

| Segment | Studio | Manual render | Code now |
|---|---|---|---|
| pivot -> upper pulley | 38 mm | 41 mm | **26 mm** |
| upper -> lower pulley | 87 mm | 94 mm | **79 mm** |
| pivot -> lower pulley | 82 mm | 84 mm | **103 mm** |
| turn at U (PIV->U->L) | 109 deg | 116 deg | **27 deg** |

Reading: the cage is a rigid body with a **sharp ~70 degree interior angle at U** (it makes a "7" shape: short upper arm going rearward from the pivot, then the long arm going down). The code's PIV, U, L are nearly collinear and PIV->L is 20 mm too long, so it cannot be a rigid cage. Axle->PIV = 133 mm matches (keep PIV = (60.2,-119.2)). The measured L (-16.2,-188.8) and U (35.9,-128.9) came from the Santa Cruz side photo and must be wrong by 10-25 mm (probably read off the wrong pulley/bolt, since the red ring was read as the **upper-pulley bolt** instead of the cage pivot).

**Recommended fix:** define the cage in local coordinates from the studio shot, PIV at origin: U = (-36,+12), L = (-33,-75) (cage hanging near vertical), then rotate the whole cage about PIV by an angle chosen so the chain runs straight from the 10T-52T cog tangent to the lower pulley; at the chain-lines in the render this is roughly 20-30 degrees rearward. Then keep U and L as derived, not as pasted numbers.

## C. Ranked differences (render vs real) and fixes

1. **Cage is a straight stick, real cage is a bent "7".** Upper pulley sits right behind the pivot boss, tucked under the P-knuckle, and the long arm goes down from there. Fix: rebuild the cage from the rigid local coordinates in B; move U to ~38 mm from PIV.
2. **P-knuckle is a round drum on the pivot.** The real one is a large rounded block (about 38 x 34 mm) centred ~20 mm up and forward of the pivot, with the pivot boss at its lower-rear lobe. Fix: new block outline at (78,-101); round pivot boss R 12 at PIV with a red ring.
3. **Parallelogram too steep and too heavy.** Links slope ~33 degrees (not 45), are 62 mm long, outer link is a clean bar with no slot, inner link is thinner and darker, with the gold spring above it. Fix: re-pin to (19,-52)->(71,-86) and (9,-66)->(61,-100).
4. **Hanger arm shape.** Tapered and leaning rearward, silver on the **front bevel**, 38 mm wide at the bottom; the current arm is a vertical blob. Fix: outline in B.
5. **Body/motor housing is a faceted blob.** It is a rounded rectangle x -27..+3, z -33..-68 with the button at (-12,-57). Fix: simplify to a rounded box, button higher.
6. **Red parts are in the wrong places.** The red ring belongs at the pivot boss; the upper-pulley bolt is small and black; the lower-pulley bolt is silver. The current model has a big red cap on the upper pulley.
7. **Pulleys too thin and too small-toothed.** 4.0-4.5 mm wide, deeper roots, see D.
8. **Cage plate step.** The long outer plate jogs inboard to the chain line near the lower end; keep, but start from y = -96 at the boss.

## D. Tooth profiles

### D1. Chain and sprocket basics [S]

Chain 1/2" x 11/128" (12-speed): pitch p = 12.7 mm, roller diameter d1 about 7.75 mm (ISO 606 for 1/2" pitch: 7.75/7.77), inner width about 2.18 mm (11/128"), outer plate gap about 3.2-3.6 mm [E]. Pitch radius Rp = p / (2 sin(pi/N)) (the script's `pitch_r` is right).

- **Roller seat** radius rs about 0.5 x (1.005 d1 + 0.076) = **3.93 mm** (ISO 606 minimum seat diameter; maximum is about 0.2 mm more). Seat centre sits **on the pitch circle**, one per tooth gap.
- **Root radius** Rr = Rp - rs (about Rp - 3.93).
- **Seating arc**: ISO 606 gives an included seating angle of 120 - 90/N to 140 - 90/N degrees; use half-angle beta = 60 degrees - 45/N.
- **Tooth height** above the pitch circle: ISO gives max addendum of about 0.625p - 0.5 d1 + 0.8p/N, about **4.4 mm**, but bicycle teeth are **short**: tip radius Rt = Rp + 2.2 mm (small cogs, 10-16 T) to Rp + 2.6 mm (large) [E, from the cassette photo: tooth height about 0.3 x pitch, scaled from a 12.7 mm link in the photo].
- **Flank**: straight line from the seat arc end, at about 17-20 degrees from the radial direction at the tooth tip, ending in a flat or rounded tip; tip width 1.0-1.4 mm.

### D2. What differs on SRAM parts [E unless noted]

- **Cassette (XS-1295, X-SYNC 2, 10-52 T)**: 12 steel cogs, tall narrow teeth with square-ish corners, **tip chamfered on both faces**, teeth are narrow-wide only on the chainring (cogs are not). Cog tooth thickness about 1.7-1.9 mm at the root, 1.2-1.4 mm at the tip; plate 1.6 mm thick (script uses 1.6, fine). Cog spacing: script uses 3.85 mm [E, not verified]. The big cogs (52, 44, 38, 32, 28) are **open lattices** with a rim only ~6 mm radial (the script's cells are about right). The tip is **radially flat with a 0.3-0.5 mm corner round**, not pointed. Ramp teeth (shift pickups) every 3rd-4th tooth are shorter by 0.8 mm; add if cheap.
- **T-Type flattop chainring (42 T, direct mount, X-SYNC)**: **narrow-wide**: alternate teeth are narrow (about 1.8-1.9 mm thick, enters inner link) and wide (about 2.9-3.1 mm, enters outer link); because N is even (42), every other tooth is wide. Ring plate about 4.0-4.5 mm at the root, tooth zone about 3.0 mm at the wide teeth. **Tall, thick, rounded tooth tips** with a 0.4-0.6 mm radius and 0.6-0.8 mm face chamfer on both sides; tooth height above pitch circle about 2.4-2.8 mm. Teeth are **square-shouldered** (flat top 1.4 mm), not triangular. Current model: ring plate **3.2 mm** thick: close; no narrow-wide.
- **Pulleys (12/14 T)**: same seat geometry, taller teeth (Rp + 3.2 mm, since there is no chain-retention duty), thick teeth (2.6 mm wide), flat faces, narrow-wide on the upper pulley only [E]. Keep the open windows.

### D3. Parametric 2D recipe (per-sprocket polygon)

Inputs: N, p = 12.7, rs = 3.93, beta = 60 deg - 45/N, ha (tip height above pitch circle, 2.2-2.8), wt (tip flat width, 1.2), rt (corner round, 0.4), s (samples per arc, 8).

```
Rp = p / (2 sin(pi/N));  Rt = Rp + ha
for i in range(N):
    phi = 2*pi*i/N                                  # seat (roller) centre angle
    C = Rp*(cos phi, sin phi)
    # 1. seat arc: lower half of the roller circle, facing the axis
    for t in linspace(-beta, +beta, s):
        a = phi + pi + t                            # direction pointing inward from C
        P_seat.append(C + rs*(cos a, sin a))
    # 2. flank: from the seat end to the tip corner
    phi_t = phi + pi/N                              # tooth centre angle (between seats)
    dphi = (wt/2) / Rt
    T0 = Rt*(cos(phi_t - dphi), sin(phi_t - dphi))  # tip corner, trailing
    T1 = Rt*(cos(phi_t + dphi), sin(phi_t + dphi))
    # polyline: seat_end(i) -> T0 -> arc along r = Rt -> T1 -> seat_start(i+1)
    # round T0, T1 with radius rt (chaikin once or twice)
```

Per-face thickness: the polygon is the **wide** profile; narrow teeth are made with a second thinner prism (y-width 1.85 mm) or by cutting a chamfer: for the chainring, for each tooth i (even = wide, odd = narrow), extrude the polygon from y0 - w_i/2 to y0 + w_i/2 where w_wide = 3.0, w_narrow = 1.85, and the root band (r < Rr + 0.5) at full plate thickness 4.0. Add 0.5 mm 45-degree chamfers at the tip faces (cut a 2D offset polygon at Rt - 0.5 and loft). For cogs use constant 1.7 mm thickness with the same chamfer.

Sample counts: s = 8 per seat arc gives N x (8 + 4) points (42 T -> about 500 points; 52 T -> about 620). `annulus()` needs matching ring vertex counts on the inner circle (use the same count).

### D4. What is wrong with `gear2d`

```python
s = 0.5 + 0.5*cos(TAU*frac) -> smoothstepped; r = rp - d_in + (d_in+d_out)*s
```

1. **Crest at the pitch point, not the root.** `frac = 0` is at angle i*2pi/N and gives s = 1 (crest). A roller centre sits on the pitch circle at the **gap** (seat), so the teeth are half a pitch out of phase. Fix: shift by pi/N, or generate the seat at phi_i as in D3.
2. **Wave, not a seat.** It is a single radial cosine: no circular roller seat (rs = 3.93, r_root = Rp - 3.93), no straight flanks, no flat tip. The root is set by `d_in` = 3.4 (too shallow by 0.5 mm) and the tip by `d_out` = 2.0 mm, which suits a 2.2-2.6 mm height only by luck.
3. **No narrow-wide, no chamfers, no ramp teeth**; every tooth is identical and symmetrical.
4. **Same profile for cog, ring and pulley**: ring should be narrow-wide with chamfers; cogs squarer; pulleys taller (3.2 mm) and thicker.
5. **Too coarse at `per = 8`** for seat arcs, producing facets; the chainring at 8 samples/tooth is visibly polygonal.
6. **Pulley ring thickness** 2.8 mm and spoke thickness 2.2-3.2 mm are too thin.

## E. References I added

- `reference/stigmata/derailleur/web/eagle-transmission-frame-fit.pdf` (SRAM frame-fit specifications, unread beyond cover; https://www.sram.com/globalassets/document-hierarchy/frame-fit-specifications/mtb/eagle-transmission-and-dh-transmission-frame-fit-specifications.pdf).
- No images downloaded (SRAM's pages are JS viewers; retail photos were not retrievable in the tool budget).
