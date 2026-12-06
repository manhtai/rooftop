# AGENTS.md

This file is for coding agents working in this repository. Read it before changing anything.

## What this is

This is a parametric Blender model and concept design for a small rooftop office, a battery/electrical room and a solar roof. They sit on the leftmost terrace bay of a townhouse in Da Nang (bay Grid 5–4 × Grid A–B, 4,250 × 5,000 mm, terrace level +7.480).

Everything is generated from Python. Nothing is modelled by hand, so **always change the scripts, never the `.blend`**: the `.blend`, the renders and the web model are build outputs that get overwritten.

This is an **architectural visualisation concept**, not a construction drawing, not an electrical design, and not a structural certification. Keep it that way (see "Honesty rules").

## Repository layout

| Path | What it is |
| --- | --- |
| `scripts/build_scene.py` | The model. Its parameters (`P`, `OPTIONS`, existing-building constants) are at the top. It writes `blend/rooftop-office.blend` and `scripts/build_summary.json`. |
| `scripts/render_views.py` | Renders every view into `renders/`. Extra arguments are name prefixes, used to render only some views. |
| `scripts/export_web.py` | Exports the developed scheme to `docs/model.glb` and `docs/model.js` (the same GLB, base64-encoded in a script). |
| `scripts/steel_sections.py` | Plain-Python steel catalogue (SHS/RHS boxes, threaded rods) and section properties. `load_sizes()` is used by both the model and the analysis. |
| `scripts/steel_sizes.json` | **The single source of the steel member sizes**, per group (`column`, `grid4_column`, `main_beam`, `rafter`, `purlin`, `roof_brace`, `wall_brace`, `side_brace`). Written by the resize step, read by `build_scene.py`. Trial sizes, TBC. |
| `scripts/frame_geometry.json` | Output of `build_scene.py`: the steel frame as a wireline (members, supports, roof, walls, PV extents) for the analysis, from the same variables that place the Blender members. |
| `scripts/wind_loads.py` | TCVN 2737:2023 wind, gravity loads and the 14 load combinations. Every value carries a source and an ASSUMED status. `python3 scripts/wind_loads.py` prints the pressures. |
| `scripts/frame_analysis.py` | Typhoon **screening check** of the steel frame, run by FreeCAD's `freecadcmd`. It writes a CalculiX deck directly, solves it, checks the members and writes `analysis/`. `FRAME_RESIZE=1` re-sizes the groups and writes `steel_sizes.json`. |
| `analysis/` | Output: `frame_report.md` (results, base reactions, assumptions, not-checked list), `frame_results.json`, `rooftop-frame.FCStd` (handover model for the engineer), `ccx/` (solver decks). |
| `scripts/build.sh` | Runs the steps above: `scene`, `analysis`, `resize`, `renders`, `web` or `all`. |
| `docs/index.html` | three.js viewer (r147 UMD from jsDelivr): saved camera views, layer switches, sun shadows, compass. |
| `design-notes.md` | Design record: decisions, owner confirmations, assumptions, open questions, engineer checklist. **Keep it in step with the model.** |
| `grid-notes.md` | Concept plan for connecting the battery and solar to the house as backup to the grid, with grid charging. Mermaid diagrams. Not an electrical design. |
| `cost-estimate-2026-11.md` | Rough cost estimate (VND, Nov 2026 price basis) for Option C. Not a quote. Update it if quantities change a lot. `cost-estimate-2026-11.vi.md` is the Vietnamese version; keep the two in step. |
| `references/` | Owner drawings: third-floor beam plan, stair-head architectural plan, terrace drainage plan. |
| `renders/` | Output PNGs (Workbench plans and EEVEE perspectives). |
| `blend/rooftop-office.blend` | Output. Scenes `Rooftop_Main` and `Plans_Compare`. |
| `docs/.nojekyll` | Tells GitHub Pages to serve `docs/` as plain files. |
| `.claude/launch.json` | `web-viewer`: serves `docs/` on port 8765 for preview. |

## Build

You need Blender 5.3 (it was built and tested with 5.3.0 on macOS). Set `BLENDER` if Blender isn't at `/Applications/Blender.app`. The analysis needs FreeCAD 26.3 (tested with its bundled CalculiX 2.23). Set `FREECAD` to the `freecadcmd` binary if FreeCAD isn't at `/Applications/FreeCAD.app`.

```bash
scripts/build.sh all            # scene, frame analysis, all renders (~40 s), then the web model
scripts/build.sh scene          # model only
scripts/build.sh analysis       # steel screening check of the current model, into analysis/
scripts/build.sh resize         # re-size the steel, write steel_sizes.json, then run all
scripts/build.sh renders 03 05  # only renders whose names start with 03 or 05
scripts/build.sh web            # refresh docs/model.glb + docs/model.js from the current .blend
```

The analysis step fails the build if the model doesn't solve or equilibrium is off by more than 1 %. Members that fail the check do **not** fail the build: they are reported as `FAIL` in `analysis/frame_report.md`, so read it after any change to the frame, the roof or the loads.

After changing the model, run `all` (or `scene`, then `web`) so the renders and the web viewer don't go stale. To preview the viewer, serve `docs/` (for example `python3 -m http.server 8765 --directory docs`) and open http://localhost:8765. Browsers cache `index.html` hard, so add `?v=N` when re-checking.

## Conventions

- **Units and frame:** everything is authored in **millimetres**, in the **drawing frame**:
  - X runs Grid 5 → Grid 1 (rear → front), and Y runs Grid A → Grid B.
  - The origin is Grid 5 / Grid A.
  - Z = 0 is the top of the existing terrace slab.
  - Helpers (`box`, `multibox`, `rod`, `polyline`, `wall`, …) scale by `MM = 0.001`.
- **Geography:** `SITE_Root` is rotated 75° about Z, so world +Y is true North. The building's rear-to-front axis is at **bearing 015°**, and the roof slopes down toward 195° (SSW).
- **Mono-pitch roof parts** are children of the `Roof_Slope_Frame` empty, with local axes u (along the slope), y, and w (normal to the slope). The high side is the front.
- **Option C is the developed scheme** (`DETAIL_OPTION = "C"`). Options A and B are still built as blockouts for the comparison renders. The generator is off (`INCLUDE_GENERATOR = False`).
- **Raised floor:** the detailed building is lifted by `P["floor_lift"]` (230 mm, so the finished floor is +250). `build_layout(detail=True)` builds in pre-lift coordinates and then raises every object except those named in its `outside` tuple. Anything added later inside the rooms (cables, lights, cameras) must add `FL` itself.
- **Code style:** keep comments minimal. Add a comment only for a non-obvious *why*, and never put ticket numbers in comments.

## Current design state (keep this and design-notes.md in agreement)

- **Building:** x 650–3,550, y 0–5,000.
  - The side walls stand on the existing 900 mm parapet.
  - The rear and front walls stand on the raised-floor frame, with an 80 mm open void underneath so terrace water flows to the rear drains.
- **Rooms:** office 7.9 m², battery room 3.96 m² (2,600 × 1,525, linear equipment run along the B wall).
- **Roof:**
  - Rear eave over the light well at x = −600 (shortened from −1,150 for typhoon uplift).
  - High edge at x = 4,700, flashed into the stair-hall parapet.
  - Pitch 10°.
- **PV:** 4 rows × 2 modules of 410 Wp = 3.28 kWp.
- **Steel (trial, from the screening check, TBC):** columns SHS 120×120×4, Grid 4 columns SHS 120×120×3, main beams SHS 100×100×3, rafters SHS 90×90×3, purlins SHS 60×60×2, roof and rear X-bracing M12 rods, side X-bracing M24 rods. About 760 kg of roof-frame steel.
- **Stability (owner decision, 06 Dec 2026):** pinned column bases. Rear-to-front: X-rods on sides A and B between the front columns (x = 3,475) and the Grid 4 columns (x = 4,250). Side-to-side: X-rods between the rear columns. The roof-plane X-bracing sits in the two bays between the rear beam and the front header, off the cantilevers.
- **Steel:** five columns plus two on the Grid 4 beam. Rear columns at y = 700 / 2,500 / 4,300, clear of the drains.
- **Owner-confirmed facts** (don't "re-open" these without new information):
  - The terrace is one surface draining to 2 floor drains, with 2 D27 overflows as backup.
  - The pipe run along Grid A is in floor 2, so this slab may be drilled.
  - The TH vents are inside the parapet, at +500.
  - The parapet is 900 mm high, with RC edge members.
  - The 1,150 mm light well beyond Grid 5 is the owner's land.
  - The stair-hall roof is at +11.100, with its parapet top at +12.200.
- **Open questions:** `design-notes.md` section 9. **Engineer checklist:** section 10.

## Honesty rules (from the owner's brief)

- The frame analysis is a **screening check**. Never describe it as a structural design or verification, and keep every load input's source and ASSUMED status in `wind_loads.py`.
- Don't invent reinforcement, member sizes, fire ratings or ventilation requirements. Steel sizes are trial sizes from a screening check (change them only through `steel_sizes.json` or the resize step), and battery-room fire materials are named `*_Concept_TBC`.
- Mark scaled or assumed dimensions as such (`TBC`, `ASSUMED`, `±50 mm`) in object properties and in the notes.
- Report conflicts instead of hiding them. Never claim the structure is verified, for example for typhoon wind.
- If a build step fails, say so. Don't describe a model or render that wasn't produced.

## Known pitfalls

- **Blender 5.3 crashes** if you call `bpy.ops.export_scene.gltf` inside `bpy.context.temp_override(...)`, and if you toggle `exclude` on children of an already-excluded layer collection. `export_web.py` avoids both. Keep it that way.
- glTF camera nodes come out with a `_1` suffix (`CAM_08_Office_Interior_1`). The viewer strips it.
- In the web export, the PV material's procedural texture becomes white. The viewer recolours `PV_Cell`.
- **claude.ai artifact hosting:** a `.glb` file isn't served, and `fetch`/XHR (including `data:` URIs) is blocked by the page's security policy. That's why the model ships as `docs/model.js`, which sets `window.MODEL_GLB_B64`, and is parsed with `GLTFLoader.parse`. GitHub Pages works with the same files.
- **Frame analysis (`frame_analysis.py`):**
  - FreeCAD's own FEM beam writer gave wrong deflections in 26.3 (704 mm vs 89 mm by hand on a test cantilever), so the script writes the CalculiX `.inp` itself. FreeCAD is used only for the `.FCStd` handover. The report's self-test compares a simply supported beam with the hand formula on every run.
  - CalculiX `BOX` beam sections only work with `B32R` elements. The first BOX dimension lies along local axis 1, which the `n1` vector on the section card sets.
  - Section forces need `*EL FILE, SECTION FORCES, OUTPUT=2D` plus `S`. They are averaged over every element at a node, so joint nodes and the midside nodes next to them are polluted: read clean interior nodes and extrapolate to the member ends.
  - Element and node set names get truncated: keep them short (`M12`, `S3`).
  - Loads applied on restrained DOFs don't appear in the reactions, so the script adds them to the reported reactions itself.
  - `*EQUATION` ties between members gave unexplained hinge behaviour. Bearings are short eccentric stubs instead.
  - Tension-only rods: a rod in compression is removed and the case re-solved, but never both diagonals of one X pair (both went slack under gravity and the frame swayed 37 mm).
  - The resize loop only lets sizes grow after pass 3, to stop it oscillating.
- `render_views.py` hides plan-only labels in EEVEE renders through name prefixes (`PlanMark_`, `Lbl_…`) and whitelists the existing-context labels that plans should show. New label objects need adding there.

## Publishing

- **GitHub Pages:** the site is served from the `docs/` folder of the default branch (repository settings → Pages → "Deploy from a branch", folder `/docs`). There is no build on GitHub, so commit the regenerated `docs/model.js` and `docs/model.glb` with any model change. `docs/` holds only the viewer: GitHub serves everything in it publicly.
- **claude.ai artifact (optional):** "Rooftop Office 3D", slug `d3b96afb-d16b-429f-aeb2-ab6868a4d632`, shared with the owner's organization. Republish `docs/index.html` and `docs/model.js` with the artifact tools (`publish_files`, `shared_live: "org"`).

## Checking your work

- After any geometry change, look at least at `renders/03d_developed_plan_option_C.png`, `05_south_facing_exterior.png`, `06_isometric_entire_rooftop.png` and `11_structural_frame.png`. Check `scripts/build_summary.json` for areas, PV count and roof data.
- After a web change, load the viewer and click every view button. Check the console for errors, and check a phone-width viewport (375 px).
- After a change to the frame, the roof or the loads, read `analysis/frame_report.md`: every group should pass, equilibrium and the self-test should match, and the base reactions in `design-notes.md` section 10 must be updated if they changed.
