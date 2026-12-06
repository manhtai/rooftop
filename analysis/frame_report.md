# Rooftop steel frame: typhoon screening check

Generated 2026-12-06 by `scripts/frame_analysis.py` (FreeCAD 26.3.0, CalculiX). Do not edit by hand; re-run `scripts/build.sh analysis`.

> **Screening check, not a structural design.** It checks whether the *trial* member sizes are in a reasonable range for Da Nang typhoon wind and gravity, under the assumptions listed below. It does **not** verify the structure. Connections, base plates, anchors, the existing slab, beams and parapet, roof-sheet fixings and PV clamps are **not** checked. Every load value is ASSUMED until a licensed structural engineer confirms it. Nothing here may be used for construction.

**Result: all member groups pass the screening criteria with the sizes below.**

## 1. Trial steel sizes

| Group | Section | kg/m | Max utilisation (ULS) | Governing | Worst deflection / limit | Local slenderness | Status |
|---|---|---|---|---|---|---|---|
| column | SHS 120x120x4 | 14.6 | 0.80 | Column_4, ULS_uplift_th180 (N+M) | 0.81 (drift, Column_2, SLS_uplift_th180: 8.3 mm vs 10.2 mm) | ok | pass |
| grid4_column | SHS 120x120x3 | 11.0 | 0.90 | Column_7, ULS_down_th0 (N+M) | 0.62 (drift, Column_6, SLS_uplift_th180: 7.8 mm vs 12.6 mm) | ok | pass |
| main_beam | SHS 100x100x3 | 9.1 | 0.84 | MainBeam_Front_Header, ULS_uplift_th180 (N+M) | 0.23 (span, MainBeam_Front_Header, SLS_gravity: 5.3 mm vs 23.2 mm) | ok | pass |
| rafter | SHS 90x90x3 | 8.2 | 0.84 | Rafter_Mid, ULS_uplift_th90 (N+M) | 0.27 (cantilever, Rafter_Mid, SLS_uplift_th0: 2.8 mm vs 10.5 mm) | ok | pass |
| purlin | SHS 60x60x2 | 3.6 | 0.89 | Purlin_4, ULS_uplift_th270 (N+M) | 0.22 (span, Purlin_3, SLS_gravity: 2.5 mm vs 11.6 mm) | ok | pass |
| roof_brace | Rod M12 | 0.9 | 0.37 | RoofBrace_2_a, ULS_uplift_th180 (tension) | - | ok | pass |
| wall_brace | Rod M12 | 0.9 | 0.43 | RearBrace_2_b, ULS_uplift_th270 (tension) | - | ok | pass |
| side_brace | Rod M24 | 3.6 | 0.90 | SideBrace_B_b, ULS_uplift_th180 (tension) | - | ok | pass |

Steel mass of the modelled members: about **756 kg**, plus 10 % for connections in the load (not in this figure).

## 2. Column-base reactions (input for the anchor and existing-RC checks)

Forces at the top of each base plate, kN. Uplift = upward pull on the anchors. Factored values are the worst over all ULS combinations; characteristic values are the worst SLS wind uplift.

| Base | Stands on | Max uplift, ULS | Max compression, ULS | Max shear, ULS | Max uplift, characteristic |
|---|---|---|---|---|---|
| Column_1 | Grid 5 beam (D1T3) | 17.7 (ULS_uplift_th90) | 11.7 (ULS_down_th270) | 4.2 (ULS_down_th90) | 7.3 (SLS_uplift_th90) |
| Column_2 | Grid 5 beam (D1T3) | 10.6 (ULS_uplift_th90) | 9.5 (ULS_down_th0) | 4.3 (ULS_uplift_th270) | 3.3 (SLS_uplift_th90) |
| Column_3 | Grid 5 beam (D1T3) | 18.0 (ULS_uplift_th270) | 11.4 (ULS_down_th90) | 4.2 (ULS_down_th270) | 7.6 (SLS_uplift_th270) |
| Column_4 | slab / A-B perimeter beam, inside parapet | 44.2 (ULS_down_th0) | 63.9 (ULS_uplift_th180) | 11.3 (ULS_down_th0) | 14.8 (SLS_uplift_th0) |
| Column_5 | slab / A-B perimeter beam, inside parapet | 44.5 (ULS_down_th0) | 63.7 (ULS_uplift_th180) | 11.3 (ULS_down_th0) | 15.1 (SLS_uplift_th0) |
| Column_6 | Grid 4 beam | 75.6 (ULS_uplift_th180) | 54.7 (ULS_down_th0) | 14.9 (ULS_uplift_th180) | 35.1 (SLS_uplift_th180) |
| Column_7 | Grid 4 beam | 75.6 (ULS_uplift_th180) | 54.8 (ULS_down_th0) | 14.9 (ULS_uplift_th180) | 35.1 (SLS_uplift_th180) |

First-order results for pinned bases (no base moment). The front and Grid 4 columns carry the side-brace forces, so their uplift and compression are much larger than at the rear. Check the anchors' pull-out and the existing beams (Grid 4 beam especially) for these values.

## 3. Wind basis (TCVN 2737:2023)

| Item | Value | Source | Status |
|---|---|---|---|
| W0_kPa | 1.25 | QCVN 02:2022/BXD Table 5.1: Da Nang city districts (excl. parts of Hoa Vang) in wind zone III; TCVN 2737:2023 Table 7: zone III W0 = 125 daN/m2 | ASSUMED - engineer to confirm |
| gamma_T | 0.852 | TCVN 2737:2023 cl. 10.2.2: 20-year to 10-year conversion, W3s,10 = 0.852 W0 | ASSUMED - engineer to confirm |
| terrain | B | TCVN 2737:2023 Table 8. B (relatively open) chosen as conservative for a dense townhouse street; C may apply if obstacles >= 10 m hold for 30h around the site | ASSUMED - engineer to confirm |
| Gf | 0.85 | TCVN 2737:2023 cl. 10.2.7.2: rigid structure (T1 <= 1 s) | ASSUMED - engineer to confirm |
| gamma_f | 2.1 | TCVN 2737:2023 cl. 10.1.6: reliability factor for main wind load | ASSUMED - engineer to confirm |
| gamma_n | 1.0 | TCVN 2737:2023 Annex H, Table H.1: consequence class C2 (ordinary); ULS only | ASSUMED - engineer to confirm |
| ci | 0.2 | TCVN 2737:2023 F.12.2: opening ratio <= 5 %, ci = +/-0.2, sign taken as the worse case | ASSUMED - engineer to confirm |
| c_under_open | 0.8 | Open strips under the roof (rear drainage strip, front access strip) facing the wind: underside pressure taken as the windward-wall value +0.8 (TCVN 2737:2023 Table F.4 zone D; EN 1991-1-4 7.2.1 overhang rule). Conservative simplification | ASSUMED - engineer to confirm |
| wall_D | 0.8 | TCVN 2737:2023 Table F.4, zone D (windward wall), h/d ~ 1 | ASSUMED - engineer to confirm |
| wall_E | -0.5 | TCVN 2737:2023 Table F.4, zone E (leeward wall), h/d ~ 1 | ASSUMED - engineer to confirm |

Roof height above ground h = 11.63 m (terrace +7.480 plus roof top), so k(ze) = 1.033 (formula 12, terrain B). Characteristic pressure per unit coefficient: W3s,10 x k x Gf = 0.935 kPa; design (x gamma_f 2.1, x gamma_n 1.0) = 1.964 kPa.

External coefficients: Table F.3a/F.3b (mono-pitch), interpolated to 10.0 degrees:

- th0_neg: F -1.30, G -1.00, H -0.45
- th0_pos: F 0.10, G 0.10, H 0.10
- th180: F -2.40, G -1.30, H -0.85
- th90: Fup -2.25, Flow -1.85, G -1.85, H -0.70, I -0.60

Peak characteristic net pressures on the roof (negative = uplift), kPa:

- th0 (wind from the rear (low edge, over the light well) blowing toward the front): -1.96 to -0.42
- th180 (wind from the front (high edge, stair hall) blowing toward the rear): -2.24 to -0.80
- th90 (wind from side A blowing toward side B): -2.85 to -0.75
- th270 (wind from side B blowing toward side A): -2.85 to -0.75

Coefficients are for the overall roof (TCVN gives a single set). Small areas such as sheet fixings and PV clamps see higher local peaks; size them to the manufacturers' wind tables.

## 4. Gravity loads and factors

| Load | kPa | Source | Status |
|---|---|---|---|
| panel | 0.18 | 80 mm insulated metal panel, mineral-wool core (~18 kg/m2) | ASSUMED - engineer to confirm |
| services | 0.05 | lights, cable trays, fixings hung from the roof | ASSUMED - engineer to confirm |
| pv | 0.15 | 410 Wp modules ~21.5 kg / 1.95 m2 + rails and hooks, over the array footprint | ASSUMED - engineer to confirm |
| live | 0.3 | TCVN 2737:2023 Table 4, zone H: roof not in use, maintenance access only | ASSUMED - engineer to confirm |
| steel self-weight | from sections x 1.1 | 78.5 kN/m3 (TCVN 2737:2023 Table A.1), +10 % connections | ASSUMED |

| Factor | Value | Source |
|---|---|---|
| steel | max 1.05 / min 0.9 | TCVN 2737:2023 Table 1 (metal) and cl. 7.3 (0.9 where less weight is worse) |
| panel | max 1.2 / min 0.9 | TCVN 2737:2023 Table 1, item 1c factory-made layers; cl. 7.3 |
| services | max 1.3 / min 0.0 | TCVN 2737:2023 Table 1, item 1c site-made (ASSUMED); ignored when it helps |
| pv | max 1.1 / min 0.9 | ASSUMED equipment factor; cl. 7.3 for the minimum |
| live | max 1.3 / min - | TCVN 2737:2023 cl. 8.3.5a |
| psi_2 | 0.9 | TCVN 2737:2023 cl. 6.4: second short-term load |

## 5. Load combinations

- **ULS_gravity** (ULS): max dead + roof live. Factors: steel 1.05, panel 1.20, services 1.30, pv 1.10, live 1.30
- **ULS_uplift_th0** (ULS): min dead + wind uplift, wind from the rear (low edge, over the light well) blowing toward the front. Factors: steel 0.90, panel 0.90, services 0.00, pv 0.90, live 0.00; wind th0 x 2.10
- **ULS_uplift_th180** (ULS): min dead + wind uplift, wind from the front (high edge, stair hall) blowing toward the rear. Factors: steel 0.90, panel 0.90, services 0.00, pv 0.90, live 0.00; wind th180 x 2.10
- **ULS_uplift_th90** (ULS): min dead + wind uplift, wind from side A blowing toward side B. Factors: steel 0.90, panel 0.90, services 0.00, pv 0.90, live 0.00; wind th90 x 2.10
- **ULS_uplift_th270** (ULS): min dead + wind uplift, wind from side B blowing toward side A. Factors: steel 0.90, panel 0.90, services 0.00, pv 0.90, live 0.00; wind th270 x 2.10
- **ULS_down_th0** (ULS): max dead + wind (pressure / internal suction) + 0.9 live, wind from the rear (low edge, over the light well) blowing toward the front. Factors: steel 1.05, panel 1.20, services 1.30, pv 1.10, live 1.17; wind th0 x 2.10 (pressure / internal suction variant)
- **ULS_down_th180** (ULS): max dead + wind (pressure / internal suction) + 0.9 live, wind from the front (high edge, stair hall) blowing toward the rear. Factors: steel 1.05, panel 1.20, services 1.30, pv 1.10, live 1.17; wind th180 x 2.10 (pressure / internal suction variant)
- **ULS_down_th90** (ULS): max dead + wind (pressure / internal suction) + 0.9 live, wind from side A blowing toward side B. Factors: steel 1.05, panel 1.20, services 1.30, pv 1.10, live 1.17; wind th90 x 2.10 (pressure / internal suction variant)
- **ULS_down_th270** (ULS): max dead + wind (pressure / internal suction) + 0.9 live, wind from side B blowing toward side A. Factors: steel 1.05, panel 1.20, services 1.30, pv 1.10, live 1.17; wind th270 x 2.10 (pressure / internal suction variant)
- **SLS_gravity** (SLS): dead + roof live (characteristic). Factors: steel 1.00, panel 1.00, services 1.00, pv 1.00, live 1.00
- **SLS_uplift_th0** (SLS): dead + characteristic wind uplift, wind from the rear (low edge, over the light well) blowing toward the front. Factors: steel 1.00, panel 1.00, services 0.00, pv 1.00, live 0.00; wind th0 x 1.00
- **SLS_uplift_th180** (SLS): dead + characteristic wind uplift, wind from the front (high edge, stair hall) blowing toward the rear. Factors: steel 1.00, panel 1.00, services 0.00, pv 1.00, live 0.00; wind th180 x 1.00
- **SLS_uplift_th90** (SLS): dead + characteristic wind uplift, wind from side A blowing toward side B. Factors: steel 1.00, panel 1.00, services 0.00, pv 1.00, live 0.00; wind th90 x 1.00
- **SLS_uplift_th270** (SLS): dead + characteristic wind uplift, wind from side B blowing toward side A. Factors: steel 1.00, panel 1.00, services 0.00, pv 1.00, live 0.00; wind th270 x 1.00

Tension-only rods that went slack in at least one combination (removed and re-solved): RearBrace_1_a, RearBrace_1_b, RearBrace_2_a, RearBrace_2_b, RoofBrace_1_a, RoofBrace_1_b, RoofBrace_2_a, RoofBrace_2_b, SideBrace_A_a, SideBrace_A_b, SideBrace_B_a, SideBrace_B_b.

## 6. Checks and criteria

- Steel: fy = 235 MPa, gamma_M = 1.05, f = 224 MPa (ASSUMED; confirm grade and code, e.g. TCVN 5575).
- Members: |N|/(chi A f) + |M_strong|/(W_strong f) + |M_weak|/(W_weak f) <= 1 (linear interaction, conservative), and shear V/(A_v f/sqrt3) <= 1. Flexural buckling curve c (alpha 0.49); columns K = 2.0 (sway, pinned base); other members buckling length = largest span between their supports.
- Rods: tension only, net area 0.78 A (threaded), N/(A_net f) <= 1. A rod in compression is removed and the case re-solved, but never both diagonals of one X: when both are compressed (column shortening under gravity) the less compressed one stays in, standing in for brace pretension.
- Local slenderness of box walls: columns (b-3t)/t <= 42; beams flange <= 42 and web <= 124 (EN 1993-1-1 Table 5.2 class 3 limits used as a reference).
- Deflection (SLS): roof members L/200 under gravity and L/150 under wind, measured from the chord between the member's supports; cantilevers with L = 2 x outreach, measured from the extended chord of the adjacent span (TCVN 2737:2023 Table G.1 gives L/120 to L/150 for visible roofs of 1-3 m span: the limits used here are stricter, ASSUMED). Column drift hs/300 (Table G.5, item 3, single-storey building with flexible wall connections).

## 7. Model and idealisations

- Wireline built from `scripts/frame_geometry.json`, which `build_scene.py` writes from the same variables that place the Blender members (30 members, 1257 nodes, 623 member elements, 24 bearing stubs).
- Members sit at their real levels: main beams under the rafters, purlins on top of the rafters (offsets from the member depths). Each bearing is a short solid stub (40 mm square under rafters, 30 mm under purlins, ASSUMED): stiff axially, nearly pinned in bending, like a bolted cleat. Column heads are rigid to the main beams.
- **Stability system (owner decision):** column bases pinned. Rear-to-front: X-rod bracing on sides A and B between the front columns and the Grid 4 columns, fed by the rafters and the roof-plane X-bracing (rear beam to front header). Side-to-side: X-rods between the rear columns, plus the front and Grid 4 column-to-beam frames. The roof bracing stays off the cantilevers.
- Beams: CalculiX B32R with box sections. Rods: T3D2. Linear elastic, first-order (no P-delta).
- Roof pressure is integrated over each purlin's tributary area and applied to the purlin nodes. Wall wind: the top half of each wall's load reaches roof level and is applied at the rafters near the walls.
- The roof does not bear on the stair-hall parapet (flashing only), and the walls do not brace the frame.

## 8. Not checked (engineer to do)

- Connections: column heads (moment connections to the main beams assumed), rafter and purlin bearings, brace end plates, gussets and turnbuckles.
- The steep side-brace bays (775 mm wide): the brace pull reaches the Grid 4 and front columns as large uplift and compression (section 2). The engineer may prefer another bracing layout.
- Base plates and anchors into the existing RC, including pull-out under the uplifts in section 2 and edge distance on the Grid 5, A/B and Grid 4 beams.
- The existing slab, beams, columns and parapet under the new point loads.
- Lateral-torsional and local buckling beyond the slenderness screen, web crippling at supports, and second-order effects.
- Roof-sheet fixings, PV rails, clamps and hooks, flashings and gutters under local peak pressures.
- Fatigue and loosening of fixings under repeated typhoon gusts, corrosion allowance in the coastal climate, fire.
- Construction-stage stability and erection.

## 9. Solver checks

- Self-test (simply supported RHS 200x100x5, 4 m, 2 N/mm through the same writer and solver): deflection 2.10 mm vs 5qL^4/384EI = 2.09 mm (+0.8%); midspan moment 4.00 vs 4.00 kNm (-0.0%).
- Equilibrium: applied loads equal the base reactions in every combination (worst error 1.99e-06).
- FreeCAD handover model: analysis/rooftop-frame.FCStd (members, sections, pinned bases). Solver decks: analysis/ccx/.
