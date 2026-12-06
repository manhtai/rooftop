# Cost Estimate — Rooftop Office + Solar + Battery Room (Da Nang)

**Price basis:** November 2026, VND, excluding VAT.
**Scheme:** Option C (developed scheme), as in `design-notes.md` and `scripts/build_summary.json`.

**Status: rough order-of-magnitude budget, not a quote.** I could not find current Da Nang unit rates for steel work, cement-board walls or solar systems, so the rates below are market-level assumptions. Steel tonnage depends on member sizes, which are still placeholders, so it is an ASSUMED figure. Replace every line with contractor quotes before committing.

## Headline

**≈ 340–570 million VND before VAT; most likely around 450 million.**

## Quantities used

| Item | Quantity | Source |
| --- | --- | --- |
| Enclosed building | 14.5 m² gross (office 7.9 m², battery room 3.96 m²) | `build_summary.json` |
| Sloped roof | ≈ 30 m² (5.38 m sloped length × ≈ 5.1 m wide) | `build_summary.json` roof data |
| Outside walls | ≈ 45 m² (ASSUMED average height ≈ 3.0 m) | model footprint |
| Glazing | ≈ 2.2 m² (rear 1.4 m² + side A 0.8 m²) | `design-notes.md` section 5 |
| Doors | office 900 mm, battery room 1,000 mm | `design-notes.md` section 5 |
| Steel | 7 columns, 3 main beams, rafters, purlins, bracing, raised-floor frame; ≈ 1.5 t (ASSUMED). The roof frame alone is about 0.76 t at the trial sizes from the screening check (Dec 2026), before connections; the rest allows for connections, base plates and the raised-floor frame | `design-notes.md` section 7, `analysis/frame_report.md` |
| PV | 8 × 410 Wp = 3.28 kWp | `build_summary.json` |
| Battery | 10–14 kWh LFP, 1 cabinet | `design-notes.md` section 5 |

## Breakdown (million VND)

| # | Item | Basis | Million VND |
|---|---|---|---|
| **A** | **Structure and enclosure** | | |
| 1 | Steel frame and raised-floor frame | ≈ 1.5 t × 40–55k/kg, made and installed | 60–80 |
| 2 | Insulated metal roof, gutter, 2 downpipes, fascia, flashing into the stair-hall parapet | ≈ 30 m² | 15–24 |
| 3 | Outside walls: cement board on steel studs, mineral wool, finished | ≈ 45 m² × 650–950k | 29–43 |
| 4 | Battery-room fire separation (lining and partition) | specification TBC | 8–15 |
| 5 | Raised-floor deck and finish, gratings, steps, mesh skirts | 14.5 m² plus extras | 14–21 |
| 6 | Insulated ceiling | 14.5 m² | 4–7 |
| 7 | Aluminium windows and 2 sun shades | 2.2 m² | 9–14 |
| 8 | Office door, and a steel door for the battery room | fire rating TBC | 16–28 |
| 9 | Waterproofing at column bases, anchors and penetrations | | 6–12 |
| 10 | Site costs: lifting materials to +7.5 m, protection, waste removal | | 8–15 |
| | *Subtotal A* | | *≈ 170–260* |
| **B** | **Building services** | | |
| 11 | Lighting, sockets, data, sub-board | | 12–20 |
| 12 | 12,000 BTU inverter split AC, installed | | 11–16 |
| 13 | Battery-room exhaust fan, smoke and temperature sensors | | 4–8 |
| | *Subtotal B* | | *≈ 27–44* |
| **C** | **Solar and storage** | | |
| 14 | 8 × 410 Wp panels | | 13–18 |
| 15 | Wind-rated rails and clamps | | 5–8 |
| 16 | 5 kW hybrid inverter | | 18–30 |
| 17 | 10–14 kWh LFP battery | | 40–70 |
| 18 | DC/AC cables, isolators, surge protection, earthing | | 7–12 |
| 19 | Installation and commissioning | | 6–10 |
| | *Subtotal C* | | *≈ 90–150* |
| **D** | **Design and approvals** | | |
| 20 | Structural engineer: survey, design, anchor pull-out checks | | 15–30 |
| 21 | Permit drawings and fees, if a permit is required (`design-notes.md` section 9, question 6) | | 5–15 |
| | *Subtotal D* | | *≈ 20–45* |
| | **Subtotal** | | **≈ 305–500** |
| | Contingency 10–15% | | 30–70 |
| | **Total, before VAT** | | **≈ 340–570** |

## Not included

- VAT (8–10%, if the contractor issues an invoice).
- Furniture and IT (desk, chair, shelving, monitors): about 20–40 M.
- A second battery cabinet: about +40–70 M.
- The generator and the ATS (automatic transfer switch); both are out of the current scheme.
- Any strengthening of the existing slab, beams or parapet that the engineer finds necessary. This is the largest unknown (`design-notes.md` section 10).

## What drives the cost and the range

- **Battery size and brand.** This is the biggest single swing. A 5 kWh battery now, with a second added later, saves about 20–35 M.
- **Steel tonnage.** The screening check (Dec 2026) gives trial roof-frame sizes of about 0.76 t, which fits inside the 1.5 t allowance, but the engineer's design (TCVN 2737 typhoon wind, connections, anchors) sets the final figure. Each extra 500 kg adds about 20–28 M. Strengthening the Grid 4 beam for the bracing uplift, if the engineer requires it, is not included.
- **Battery-room fire door and walls.** The cost depends on the tested system chosen; no fire rating has been specified yet.
- **Rooftop work.** Lifting materials to the terrace and working in a small space make the cost per m² high, roughly 12–18 M/m² for the building alone. That is about double a normal Da Nang house build (rough-shell work runs about 4.5–6.5 M/m²).

## Next steps

- Get 2–3 itemised quotes: one from a steel-and-enclosure contractor (after the engineer has sized the frame) and one from a solar installer.
- Ask the solar installer to name the inverter and battery models, the warranty and the mounting wind rating.
- Update this file with the quoted figures, and re-date it.

## Sources consulted

These searches gave background only; none of them gave usable 2026 unit rates.

- [VietnamNet – building costs in Da Nang (rough shell 4.5–6.5 M/m²)](https://vietnamnet.vn/xay-nha-tron-goi-tai-da-nang-giai-phap-tiet-kiem-thoi-gian-chi-phi-2536377.html)
- [VietTimes – Da Nang 2026 construction labour rates](https://viettimes.vn/da-nang-cong-bo-gia-nhan-cong-xay-dung-chua-theo-kip-thi-truong-post208865.html)
- [Alibaba VN – hybrid kits with a 10 kWh battery (≈ 63–68 M, supply only)](https://vietnamese.alibaba.com/g/hybrid-power-system-for-home.html)
- [Tuổi Trẻ – 2026 rooftop solar market](https://tuoitre.vn/chao-moi-lap-dien-mat-troi-lai-soi-dong-du-goi-gia-nguoi-dan-thac-thom-chat-luong-20260404224958849.htm)
- [Deye – solar battery cost](https://deye.com/vi/blog/solar-battery-cost/)
