# Da Nang Rooftop Office + Solar + Battery Room — Concept Design Notes

**Current decision (03 Dec 2026):** Option C (Technical-first) is the developed scheme, **revised to keep the existing rear floor drains clear** (see section 1a). **The generator has been removed for now:** no pad, enclosure, exhaust or conduit is modelled. `INCLUDE_GENERATOR = False` in `build_scene.py`; set it to `True` to bring the provisions back. The future ATS stays in the electrical room as a placeholder.

**Revision 04 Dec 2026 (drainage confirmed by the owner):** the terrace is one surface draining to the two rear floor drains, with the two D27 overflows as backup. The pipe run along Grid A is below the slab. The TH D42 vents end 500 mm above the terrace. A 900 mm brick parapet runs around the terrace. As a result, the building now stands on a **raised floor (+250) with an open void underneath**, so water from the forecourt can still flow under the building to the rear drains (see section 1a).

**Owner confirmations, 04 Dec 2026 (second round):**
- The pipe run along Grid A is in floor 2, well below this slab, so **this slab can be drilled**.
- The 1,150 mm light well beyond Grid 5 belongs to the owner. The gutter can project over it, and the roof could be extended over it.
- The parapet has reinforced-concrete edge members, which the owner expects can carry the new side walls.
- The vents are built into the parapet, so they don't conflict with the new roof or the rear window.

**Decision, 04 Dec 2026: roof extended over the light well.**
- The mono-pitch roof runs past Grid 5 over the owner's light well, with the gutter at its outer edge. **Shortened later the same day from 1,150 to 600 mm** (see "Typhoon resistance" in section 7).
- PV went to 3 rows (2.46 kWp, up from 1.64). The front extension below then took it to 4 rows.
- Trade-off: the floors below lose some daylight from the light well. Since the shortening, about half of it is open again.

**Decision, 04 Dec 2026: roof also extended forward to the stair hall.** The owner supplied the long section, and the stair-hall (tum) heights are taken from it:
- Terrace +7.480. Stair-hall RC roof +11.100, which is 3.62 m above the terrace. Its parapet top is +12.200, 4.72 m above the terrace.
- The stair-hall roof slab edge was scaled at about x = 4,750 (±50 mm). The beam depth (about 300) is scaled and to be confirmed.
- The new roof now runs from x = −600 to x = 4,700. Its high edge is about 4.0 m above the terrace (≈ +11.5). That is above the stair-hall slab and below its parapet top, so the roof stops 50 mm short of the stair-hall parapet and is **flashed into the parapet**. Because the roof falls to the rear, no gutter is needed at that edge.
- It covers the forecourt, the 900 mm access strip, the existing terrace door and both new doors, so the separate door canopies were removed.
- Two new columns stand on the Grid 4 beam (x = 4,250, y = 175 and 4,825), carrying a new beam. The roof cantilevers about 450 mm past it to the stair hall.
- PV is now **4 rows × 2 = 8 × 410 Wp = 3.28 kWp**. A 5th row doesn't fit with 300 mm edge clearance.

**Decision, 06 Dec 2026: typhoon screening check and trial steel sizes.**
- A FreeCAD/CalculiX screening check of the steel frame against TCVN 2737:2023 wind for Da Nang (all inputs ASSUMED) now runs as part of the build (`scripts/build.sh analysis`). Its resize loop wrote trial sections to `scripts/steel_sizes.json`, and the model now uses them (see section 7).
- Owner decision: rear-to-front stability comes from **side X-bracing on sides A and B** (front columns to Grid 4 columns), with pinned column bases.
- The roof-plane X-bracing was moved off the cantilevers into the two bays between the rear beam and the front header.
- This is a screening check, **not** a structural verification.

**Status: architectural visualisation concept only.** This is not a construction drawing, not an electrical design, and not a structural safety certification.

- **Blender file:** `blend/rooftop-office.blend`. It has two scenes: `Rooftop_Main` and `Plans_Compare`.
- **Scripts:** `scripts/build_scene.py` rebuilds the whole scene from editable parameters. `scripts/render_views.py` renders every view into `renders/`. `scripts/frame_analysis.py` runs the steel screening check into `analysis/`.

## 1. Reconstructed existing structure (from `references/mat-bang-dam-tang-3.png`)

**Drawing frame:**
- X runs from Grid 5 to Grid 1, i.e. rear to front.
- Y runs from Grid A to Grid B.
- The origin is at Grid 5 / Grid A.
- Z = 0 is the top of the terrace slab.

**Calibration:** the drawing scale was measured from the grid lines at 0.0909 px/mm. The overlay render `01b_compare_overlay_on_drawing.png` places the model's beams (red), columns (blue) and grid lines (green) on top of the original drawing. Every beam and grid line lands on its drawn position.

| Grid | X (mm) | | Grid | Y (mm) |
|---|---|---|---|---|
| 5 | 0 | | A | 0 |
| 4 | 4,250 | | B | 5,000 |
| 4' | 5,150 | | right-side split | 1,700 / 3,300 |
| 3 | 6,650 | | | |
| 2 | 9,200 | | | |
| 1' | 12,300 | | | |
| 1 | 14,350 | | | |
| right edge | 15,750 | | | |

**Beams.** The cross-sections are taken from the drawing labels. Each beam is a separate object, and its tag is stored as a property.

- **Perimeter beams on Grid A and Grid B:**
  - 200×350 in bay 5–4.
  - 200×400 from Grid 4' to the right edge.
- **Transverse beams:**
  - D1T3 200×350 on Grid 5 and Grid 4.
  - D2T3 200×400 on Grid 4' and Grid 1'.
  - D3T3 200×400 on Grid 3 and Grid 2.
  - D1AT3 200×350 on Grid 1.
  - D4T3 200×350 on the right edge.
- **Internal beams:**
  - D7T3 200×400.
  - D8T3 100×400.
  - D5T3 and D10T3, both 200×350.
- **Variable-depth beams:**
  - D6T3 is labelled 200×350~400 and is modelled at 400 deep.
  - D9T3 is ambiguous: its tag says 200×350~400 and the dimension below it says 200×400. It is modelled at 400 deep.

**Marked as approximate:**
- Every column size. These were scaled from the drawing symbols because columns are not dimensioned.
- The positions of D5T3, D7T3, D8T3 and D10T3, also scaled from the drawing.
- The 4–4' segments of the A-line and B-line beams, which have no section label.
- The lower-right outline of the slab.

**Slabs.** Only the hatched regions were modelled:
- The terrace bay, 5–4.
- The strip between Grid 4 and Grid 4'.
- The front bay, from Grid 1' to the right edge.

The slab thickness of 100 mm is a visual placeholder, because the drawing doesn't give it.

**Not interpreted:**
- The black wedge at Grid 3 / Grid B.
- The "2Ø16 GC" note. This is a reinforcement-type annotation; no reinforcement is modelled or claimed.
- The bow-tie symbols at Grid 4' and Grid 1'.
- The bays between Grid 4' and Grid 2, and between Grid 2 and Grid 1', which have no hatch. They are labelled "stair / void / other level – TBC".

**Small crossed squares** in strip 4–4' and bay 1' next to Grid A were read as *probable* floor drains or penetrations. These are to be verified.

**Terrace design bay:** 4,250 × 5,000 mm = **21.25 m²**, highlighted in `02_terrace_bay_highlight_top.png`.

## 1a. Existing door and drainage

Sources:
- `references/mat-bang-tang-tum-kien-truc.png`: architectural plan of the stair-head level. The terrace (sân thượng) is at +7.480; the hall and Kho are at +7.500.
- `references/mat-bang-thoat-nuoc-san-thuong.png`: terrace drainage plan.

Positions were scaled from the drawings and are approximate (±50 mm). In the model they're in the `Existing_Walls` and `Existing_Drainage` collections.

- **Terrace door:** about 800 mm wide, in the Grid 4' wall at y ≈ 630–1,430. It is hinged at the Grid A end and opens outward onto the 900 mm strip. People therefore arrive at the **Grid A end of the strip**.
- **Opening in the Kho wall** facing the terrace, at y ≈ 3,010–3,850. Its type and sill height are to be confirmed.
- **Floor drains:** two, both at the Grid 5 rear edge, x ≈ 300:
  - TNM D60 at y ≈ 4,680 (Grid B corner).
  - TNM D90 with two TH D42 vents at y ≈ 330 (Grid A corner).
- **Overflows:** two D27 (chảy tràn) through the rear parapet into the 1,150 mm void beyond Grid 5, at y ≈ 570 and 4,520. They take over if the two drains can't keep up.
- **Terrace surface (confirmed):** the terrace is open to the rain and is a single surface. It drains only to the two floor drains, with the two overflows as backup. There are no other drains, so **water from the whole terrace, forecourt included, has to reach the Grid 5 edge.**
- **Parapet (confirmed):** a 900 mm brick parapet runs around the terrace on Grid 5, Grid A and Grid B. Its height is confirmed; the 110 mm thickness is **assumed**.
- **Vents (confirmed):** the two TH D42 vents are **built into the Grid A parapet** near the 5/A corner and end 500 mm above the terrace.
- **Stack transfer (chuyển trục):** the TNM D90 and two TH D42 lines come up at the Grid 4'/A corner. From there a TNM D60 line at 2% fall and a TH D42 line run along Grid A **in floor 2, well below this slab (confirmed)** to the 5/A corner, about 250–700 mm in from the A edge. The model assumes nothing rises above the terrace at 4'/A.
- The crossed square read earlier as "drain?" in strip 4–4' is this stack.

**What this changed:** Options A and B, and the first version of C, all covered both rear floor drains with the building. The revised Option C pulls the building 650 mm off Grid 5. The frame columns stay on the D1T3 beam, so that strip is roofed but open, and both drains and overflows stay outdoors and reachable. Each roof downpipe now drops into the floor drain below it.

**What the 04 Dec answers changed:**
- **Raised floor, open void:** the building would otherwise dam the forecourt water against its front wall. The floors now sit at **+250**, on joists that run with the fall, supported on pedestals, with about 80 mm clear underneath. The front and rear walls stop 80 mm above the terrace, behind removable mesh skirts. Water passes under the whole building to the rear strip; debris and animals are kept out, and the skirts lift out for cleaning.
  - Open-grating steps (2 × 125 mm) at both doors keep the water path open.
  - The battery room floor is now 250 mm above the terrace surface, which also keeps it above any ponding.
  - The roof was raised 230 mm (eave 3,180) so interior heights stay as before.
- **Side walls on the parapet:** the new A and B side walls start on top of the existing 900 mm parapet. The parapet becomes the lower part of these walls, so the building can use the full 5,000 mm width.
- **Columns:** the three rear columns moved to y = 700, 2,500 and 4,300 to stay clear of the drains and the vents. The front columns moved 75 mm inboard of the parapet.
- **Vents:** these are inside the parapet, so they don't conflict with the new roof or the rear window (owner).
## 2. Orientation and sun

- The rear-to-front axis (drawing +X) has a bearing of **015°**. The opposite direction is 195°.
- `SITE_Root` is rotated 75° about Z, so **world +Y is true North**.
- The model is authored in drawing coordinates.
- Two world-aligned compass overlays are included: `Compass_Plan` and `Compass_Roof`. Each shows N, E, S and W, with the building axis drawn in red.
- **What each face of the building faces:**
  - Grid 5 rear face: **195° (SSW)**. This is the best orientation for solar.
  - Grid A side: 105° (ESE), which gets morning sun.
  - Grid B side: 285° (WNW), which gets hot afternoon sun.
  - Front face, toward Grid 4: 015°.
- **Sun:** set for Da Nang at 16.054°N, 108.202°E, UTC+7. The position was computed with the NOAA approximation. The current setting is 20 March, 15:30, giving azimuth ≈ 258° and elevation ≈ 35°. Edit `P["sun_datetime"]` to change it.

## 3. Assumptions

1. The new building is placed only within bay 5–4.
2. The 900 mm strip between Grid 4 and Grid 4' stays clear as the access route from the existing terrace door.
3. Options A and B: the exterior walls sit over the perimeter beams on Grid 5, Grid A and Grid B, with outer faces 25 mm inside the grid lines. Option C (revised): the side walls stand on the existing A and B parapets, while the rear wall (x = 650) and front wall (x = 3,550) stand on the raised-floor frame, with an open void below.
4. Walls are cement board on steel studs with mineral-wool insulation. This is a conceptual, acoustic build-up only.
5. The equipment is generic placeholders:
   - Battery cabinet: 650×500×1100.
   - Inverter: 500×200×700.

   Real sizes, clearances and ventilation depend on the manufacturer.
6. A 900 mm service zone is used *as an indicative check only*, in front of the battery and inverter.
7. The drawings don't show neighbouring buildings, the floor-to-floor height, the exact falls, the parapet thickness or the overflow inlet level. All are unknown; the parapet thickness is modelled as 110 mm.

## 4. Three layout options

The floor plans are in `03_three_options_plans_side_by_side.png` and `03a`–`03c`; they now also show the existing door, drains and pipe run. The 3D blockouts are `04a`–`04c`, all rendered from the same camera. The plans and blockouts no longer show the generator; the table keeps the earlier feasibility findings for reference.

| | A – Office-first | B – Balanced | C – Technical-first (revised, selected) |
|---|---|---|---|
| Building gross | 4.225 × 3.875 = 16.4 m² | 3.525 × 4.95 = 17.5 m² | 2.9 × 4.95 = **14.4 m²** |
| Office net | **12.0 m²** (L-shape) | **11.1 m²** (main zone 3.2×2.6 + book/lounge nook) | **7.8 m²** (rectangle 2.6 × 3.0) |
| Battery room net | 1.63 m² (1275×1275) | **3.37 m²** (1775×1900) | **3.90 m²** (2600×1500) |
| Service depth in front of battery | **775 mm < 900 – CONFLICT** | 1,400 mm | 1,000 mm |
| Existing rear floor drains | **covered by building – CONFLICT** | **covered by building – CONFLICT** | kept clear in a roofed 650 mm strip |
| Generator in bay (earlier check; generator now removed) | **No – not feasible** | Yes – tight (pad 550×1,000) | Yes, before the revision; after it, about 700 × 1,000 at the Grid A end of the forecourt (TBC) |
| Outdoor space | 1.1 m strip along the B side | 0.7 m forecourt + existing strip | 650 mm rear strip + 700 mm forecourt + existing strip |

**A – Office-first**
- *Advantages:*
  - The largest and brightest office.
  - The simplest frame, because the walls sit on all four bay-edge beams.
- *Disadvantages:*
  - The battery room is too small for a normal service clearance, and the inverter only just fits.
  - There is **no compliant generator space**. (Earlier check: the only candidate was on the front terrace, Grid 1' to the right edge.)

**B – Balanced**
- *Advantages:*
  - Both rooms hit their targets.
  - The battery room has a dedicated outward-opening door onto the forecourt, under a small canopy.
  - Had room for the generator outdoors at the Grid A end, about 2 m from the battery door (earlier check).
  - The desk faces a solid wall, with daylight from the side.
- *Disadvantages:*
  - The forecourt is only 700 mm deep.
  - The open battery door swings over the existing strip.
  - Generator servicing shares the access strip.

**C – Technical-first (selected; revised for drainage)**
- *Advantages:*
  - Leaves both existing floor drains and overflows clear and reachable.
  - Both rooms are simple rectangles.
  - All the battery equipment sits in one run along the B wall, with space reserved for a second cabinet.
- *Disadvantages:*
  - The office drops to 7.8 m². That still fits a 1.5 m desk, but it is the smallest office of the three options.
  - The rear wall no longer sits on the Grid 5 beam.

## 5. Developed scheme (Option C, revised)

- **Footprint:** x = 650–3,550 by y = 0–5,000 (side walls on the parapets), i.e. 2,900 × 5,000 mm = 14.5 m² gross.
- **Floor:** raised to +250 above the terrace, with an open void and mesh skirts, so forecourt water flows under the building to the rear drains. There are two 125 mm grating steps at each door.
  - Rear drainage strip: 650 mm, roofed.
  - Forecourt: 700 mm, plus the existing 900 mm strip.
  - Arrival is from the existing door at the Grid A end of the strip.
- **Office (7.9 m² net, 2,600 × 3,025 mm, on the Grid A side):**
  - 1,500×700 desk against the solid Grid A wall (daylight from the side), ergonomic chair, two monitors and PC.
  - Low storage cabinet under the rear window, and 350 mm-deep tall shelving on the rear wall.
  - Split AC indoor unit on the rear wall. The outdoor unit is on brackets on the outside of the rear wall (y 2,090–2,890, between the rear window and the battery room), over the roofed drainage strip, discharging toward the light well. The strip floor and drains stay clear, and the unit is away from the battery-room door louvre and exhaust (ASSUMED bracket height ~1.2–1.75 m above the floor, TBC).
  - Linear LED pendant over the desk, plus general lighting.
  - Sockets and data outlets at the desk. Conceptual routes for AC power (grey) and network cable (blue) run at high level.
  - Entry door 900 mm, at y 1,800–2,700.
- **Glazing** is kept moderate: about 1.4 m² on the rear (SSW, over the roofed strip) and about 0.8 m² on side A (ESE). Both windows have external aluminium sun shades. There is no glazing on the WNW side.
- **Battery / electrical room (3.96 m² net, 2,600 × 1,525 mm, full length along the B side):**
  - In one run along the B wall: LFP cabinet (10–14 kWh), a space for a second cabinet, the hybrid inverter, the AC distribution board and the DC isolator.
  - SPD box, future ATS placeholder and earth bar on the rear wall.
  - Smoke detector and temperature sensor.
  - About 1,025 mm of service depth in front of the battery and inverter (target 900 mm, indicative).
  - High-level exhaust grille, and a low-level louvre in the door. **Ventilation is manufacturer-dependent.**
  - 1,000 mm outward-opening door onto the forecourt (y 3,575–4,575), under a small canopy.
- **Fire separation:** all four battery-room walls and the door use distinct "FireWall / FireDoor *Concept_TBC*" materials. **No fire rating is claimed.** The rating must come from a tested system.
- **Cable routes:** PV DC (orange) comes through a roof penetration to the inverter. Battery-to-inverter DC, AC to the board and the office circuit are run at high level.
- **Pipe run:** it is in floor 2, well below this slab, so this slab can be drilled and anchored. Raised-floor pedestals still sit on protection pads, so they don't damage the waterproofing.

## 6. Roof and solar PV

**Primary roof:** an insulated metal mono-pitch roof.
- Pitch: 10°, falling to the rear (Grid 5).
- The down-slope faces **195°, which is 15° off true South**. The output penalty compared with due South is expected to be small; confirm it with a PVGIS or similar run.
- Rear eave: at x = −600, over the light well. Rafter top about 3,074 mm there, and about 3,180 mm at Grid 5 as before.
- High edge at x = 4,700, flashed into the stair-hall parapet.
- Rise: about 935 mm.
- Sloped length: about 5.38 m. Four PV rows still fit, with the 300 mm edge clearance.
- The roof is made of five separate 1 m panels.
- A rear gutter feeds two downpipes. Each drops into the existing floor drain beneath it (D60 at the Grid B corner, D90 at the Grid A corner). The connection detail and the drains' capacity for the extra roof area (about 18 m²) are to be checked.

**PV, mono-pitch:**
- **8 × 410 Wp = 3.28 kWp**: four rows of two panels, landscape, each 1,722×1,134. The extensions over the light well and to the stair hall made room for the extra rows.
- Aluminium rails and brackets, with roughly 140 mm of ventilation gap.
- 300 mm edge clearance.
- A maintenance aisle of about 900 mm on the B side. Edge clearance up and down the slope is about 570 mm.

To reach about 2.3 kWp, the parameters can be changed to 4 × 575 Wp large-format modules, but the aisle is then lost.

**Editable controls:**
- `PV_Array_Pivot_MonoPitch["in_plane_rotation_deg"]` (driven).
- Module size, count and Wp in the `P` dictionary.
- Roof data on `Roof_Controls`.

**Alternative flat roof:** the collections `Roof_Flat_Alt` and `PV_FlatRoof_South_Alt` hold an array tilted 10° and facing **true South (180°)**.
- It is driven by `PV_Array_Pivot_FlatSouth["array_azimuth_deg"]`.
- With the deck extended over the light well, **4 modules (1.64 kWp)** fit with 300 mm edge clearance. Fewer fit than on the mono-pitch roof because the array has to rotate 15° against the deck.

**Conclusion:** the mono-pitch roof, at 15° off South, gives twice the capacity of the flat roof facing due South (3.28 vs 1.64 kWp). It is the recommended concept.

**Views:** `08a`, `08b` (mono-pitch) and `08c`, `08d` (flat alternative).

## 7. Steel frame (trial sizes from a screening check)

The frame follows revised Option C. The three rear columns stay on the Grid 5 beam (D1T3) and stand free in the roofed drainage strip, at y = 700, 2,500 and 4,300, clear of the drains and the vents. The two front columns sit at the 3,550 mm building face, just inside the parapets.

**What's modelled:**
- Five columns: three on Grid 5 (over the D1T3 beam) and two at the front corners. Columns stop under the main beams.
- Two main roof beams: one at the rear eave and one front header. There is no column at the front mid-span. The rear beam cantilevers about 525 mm past the end columns to the A and B rafters.
- Three rafters and five purlins.
- Bracing (all tension-only rods):
  - roof-plane X-bracing in two bays between the rear beam and the front header. It was moved off the cantilevers (2026-12-06), where it did no work;
  - X-bracing between the rear columns (side-to-side stability);
  - **side X-bracing on sides A and B between the front columns and the Grid 4 columns (rear-to-front stability, owner decision 2026-12-06)**. Column bases are taken as pinned.
- Base plates.
- Two columns on the Grid 4 beam and a third main beam there, carrying the roof extension to the stair hall.
- Raised floor: joists running with the fall, edge channels, pedestals, mesh skirts and grating steps.

**Trial member sizes** (`scripts/steel_sizes.json`, written by the screening check's resize loop and read by `build_scene.py`). They are TRIAL sizes, TBC by the structural engineer:

| Group | Trial section | Screening utilisation (ULS) |
|---|---|---|
| Columns (rear and front) | SHS 120×120×4 | 0.80 |
| Grid 4 columns | SHS 120×120×3 | 0.90 |
| Main beams | SHS 100×100×3 | 0.84 |
| Rafters | SHS 90×90×3 | 0.84 |
| Purlins | SHS 60×60×2 | 0.89 |
| Roof and rear X-bracing | Rod M12 | 0.37 / 0.43 |
| Side X-bracing (A and B) | Rod M24 | 0.90 |

Roof-frame steel is about 760 kg (the raised-floor frame is not included). View: `11_structural_frame.png`.

**Typhoon resistance (Da Nang): screening check, not a verified result.** `scripts/frame_analysis.py` (FreeCAD 26.3 with CalculiX) loads a beam model of the frame with gravity and TCVN 2737:2023 wind for Da Nang (zone III, W0 = 125 daN/m² per QCVN 02:2022, terrain B, h ≈ 11.6 m), in 14 load combinations including minimum dead load plus full uplift from four wind directions. Every load value is ASSUMED. With the trial sizes above, every member group passes the screening criteria (strength, buckling, deflection and drift). Full results, assumptions and sources: [`analysis/frame_report.md`](analysis/frame_report.md). The handover model for the engineer is `analysis/rooftop-frame.FCStd`.

This does **not** show that the roof will survive a typhoon. Connections, anchors, the existing RC, roof-sheet fixings and PV clamps are not checked (report section 8), and the inputs need an engineer's confirmation. What the screening shows:
- Peak characteristic net uplift on the roof is about 2.0–2.9 kPa (edges and corners), against about 0.4 kPa of dead load. **Uplift governs, not weight.**
- The side X-bracing turns the rear-to-front wind into large vertical forces at the front and Grid 4 columns: up to about 76 kN uplift (ULS) on each Grid 4 column. The anchors and the Grid 4 beam must take this (section 10). The engineer may prefer another stability system (for example portal frames or fixed bases).

The weak points of a roof like this in a typhoon, and how the concept handles them:
- **Overhangs:** wind gets under an open overhang and lifts it from below while it is also sucked from above. The rear overhang was cut from 1,150 to 600 mm for this reason. The front edge is closed against the stair-hall parapet. The side overhangs are kept to the fascia only.
- **Roof sheet fixings:** most roof failures start at the edges and corners. Specify through-fixings or clips at closer spacing in those zones, with load-spreading washers, as the panel maker's wind tables require.
- **Load path down to the concrete:** each purlin-to-rafter, rafter-to-beam and column-base joint must be designed for **uplift** as well as weight. The column anchors into the existing RC must be checked for pull-out against the reactions in section 10.
- **PV:** clamps and rails rated for the design wind, fixed into purlins (not just the sheet). Panels stay at least 300 mm from every roof edge.
- **Bracing:** roof-plane, rear and side X-bracing are modelled and screened. The steep side-brace bays (775 mm wide) produce the large column forces noted above.
- **Stair-hall joint:** the flashing must be fixed so it can't peel off. The roof must not hang on the parapet unless the engineer confirms the parapet can take the load. The screening model assumes it does not bear on the parapet.

## 8. Generator

**Removed from the model for now.** Earlier findings, kept for when it comes back:
- Option C had the most room: a pad of about 800×1,300 mm at the Grid A end of the forecourt, serviced from the existing strip.
- The exhaust would need a vertical stack above the roof edge, away from the office windows, the battery-room intake, the AC unit and neighbours' openings.
- No fuel may be stored in the battery room.

If a generator is added later, the Grid A end of the forecourt is the reserved spot. After the revision it is only about 700 mm deep, and it is next to where people arrive from the existing door. Generator feasibility has to be re-checked if it comes back.

## 9. Unresolved questions

1. Is the 900 mm strip a walkway? The existing door confirms that it is the arrival route.
2. Do the A and B sides face neighbours, which would rule out windows and generator exhaust? The parapet has RC edge members and the owner expects it can carry the side walls; the engineer should confirm the fixing detail.
3. **Existing drainage** (confirmed: single surface, 2 drains + 2 overflows, pipe run in floor 2, vents in the parapet at +500):
   - Can the D60 and D90 drains take the new roof's downpipes on top of the terrace water? The overflows remain as backup.
   - At what level do the D27 overflows start? It should stay below the 80 mm clear void under the new floor.
4. **Roof over the light well (owner's land, confirmed):** the roof now overhangs it by 600 mm, shortened from 1,150 mm to reduce typhoon uplift. Originally: extending the roof over the light well would make room for a third PV row (about +0.8 kWp), but it would cut daylight to the floors below, which is what the light well is for. It is not modelled.
5. Which battery and inverter models? (And, if it returns, which generator?) Their clearances and ventilation rules depend on that.
6. What height limits apply, and is a planning permit needed? The new roof's high edge (≈ +11.5) stays below the stair-hall parapet (+12.2).
7. The drains now take about 29 m² of roof on top of the remaining open terrace. Check their capacity, with the overflows as backup.

## 10. Structural items requiring engineering verification

- The capacity of the existing slab, beams and columns, and the load path for the new frame, roof, PV and battery cabinet (likely 120–150 kg or more; more if a second cabinet is added).
- Point loads from the columns, especially the two front columns on the A and B beams and the rear-mid column on D1T3.
- The anchorage and base-plate connections to the existing reinforced concrete.
- The roof cantilevers about 0.8 m past the rear beam over the light well (shortened from about 1.3 m), and about 450 mm past the Grid 4 beam at the stair hall. Check the rafters, uplift and deflection, and add struts if needed. Check the flashing detail at the stair-hall parapet and the bearing of the Grid 4 columns on that beam.
- Wind uplift during Da Nang typhoons on the roof, the PV array and the canopies. This covers the roof-hook and clamp design, the bracing and the overturning of the frame.
- Steel member sizes, bracing and connections. The trial sizes in section 7 come from a screening check (`analysis/frame_report.md`), not a design. Confirm or replace the wind and load assumptions, the stability system (pinned bases with side X-bracing) and every connection.
- Column-base reactions from the screening check (kN, worst case, pinned bases), for the anchors and the existing RC:

  | Base | Stands on | Uplift, ULS | Compression, ULS | Shear, ULS | Uplift, characteristic |
  |---|---|---|---|---|---|
  | Rear columns (3) | Grid 5 beam (D1T3) | 10.6–18.0 | 9.5–11.7 | 4.3 | 3.3–7.6 |
  | Front columns (2) | A/B perimeter beam, inside parapet | 44.5 | 63.9 | 11.3 | 15.1 |
  | Grid 4 columns (2) | Grid 4 beam | **75.6** | 54.8 | 14.9 | 35.1 |

  The Grid 4 uplift comes from the side X-bracing. Check anchor pull-out, edge distance and the Grid 4 beam's capacity for it.
- The column sizes, the slab thickness and the variable-depth beams (D6T3 and D9T3), confirmed against as-built information.
- Waterproofing at every penetration: column bases, the PV cable gland and the downpipes.
- Revised Option C bears its rear and front walls on the raised-floor frame, with pedestals on the slab. The side walls bear on the existing parapets, which sit over the A and B beams. Check the pedestal point loads, the parapet capacity and ties, and how the side walls fix to the parapet's RC edge members.
