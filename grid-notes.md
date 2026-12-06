# Grid, solar and battery connection: concept plan

**Status:** concept proposal only. It is not an electrical design. No cable, breaker or protection size here has been calculated, and everything marked TBC needs the electrician.

**Source:** owner's power-supply plans `MẶT BẰNG CẤP NGUỒN` sheets E-01 to E-04 of 25 (floor 1, floor 2, floor 3, roof). Those four sheets don't include the single-line diagram, so the phase count, the main breaker and the feeder sizes are unknown. A **single-phase 220 V** supply is assumed (TBC).

The diagrams use [Mermaid](https://mermaid.js.org/). GitHub and VS Code (with a Mermaid extension) draw them; you can also paste a block into https://mermaid.live.

## 1. Existing supply (from the drawings)

| Item | Where |
| --- | --- |
| EVN supply entry | Front, at the Grid 1/A corner, from the sidewalk |
| Earth rods | Front yard, D16 × 2.4 m, R ≤ 4 Ω |
| **TĐ-T1** main board | Floor 1, Grid A wall near Grid 1, H = 1500 |
| **TĐ-T2** | Floor 2, near Grid 2, H = 1500 |
| **TĐ-T3** | Floor 3, at the stair core between Grid 3 and Grid 2, H = 1400. About 5–6 m from the battery room (8–10 m of cable route, TBC) |
| Roof +11.100 | Standby supplies for the booster pump (bơm tăng áp) and the water treatment system |
| Front yard | Pump supply (cấp nguồn bơm) |

```mermaid
flowchart LR
    EVN(["EVN grid<br/>sidewalk, Grid 1/A"]) --> MTR["EVN meter"]
    MTR --> T1["TĐ-T1 main board<br/>floor 1"]
    T1 --> F1["Floor 1 circuits"]
    T1 --> T2["TĐ-T2<br/>floor 2"]
    T1 --> T3["TĐ-T3<br/>floor 3, stair core"]
    T3 --> F3["Floor 3: altar room, storage, terrace"]
    T3 --> RF["Roof: booster pump,<br/>water treatment"]
    T1 --> PMP["Front yard pump"]
    E[("Earth rods<br/>front yard")] -.- T1
```

The drawings don't say which board feeds the roof supplies; the model assumes TĐ-T3 (TBC).

## 2. Proposed connection

A **hybrid inverter** in the battery room, with an **essential loads board (TĐ-DP)** on its backup output. The rest of the house stays on the grid.

```mermaid
flowchart TB
    subgraph G["Floor 1"]
        EVN(["EVN grid"]) --> MTR["EVN meter"]
        MTR --> SM["Smart meter / CT<br/>on the main incomer"]
        SM --> T1["TĐ-T1 main board"]
        T1 --> F1["Floor 1: water heater, induction cooktop,<br/>ACs, other sockets<br/>(grid only)"]
        T1E["TĐ-T1 essential section<br/>own N bar + RCD<br/>lights, fridge, router"]
    end

    subgraph S2["Floor 2"]
        T2["TĐ-T2<br/>(grid only)"]
        T2E["TĐ-T2 essential section<br/>own N bar + RCD<br/>lights"]
    end

    subgraph BR["Battery room, rooftop"]
        PV["PV 3.28 kWp<br/>8 × 410 Wp"] -->|DC| INV
        BAT[("LFP 10–14 kWh<br/>48 V")] <-->|DC| INV
        INV["Hybrid inverter ~5 kW<br/>GRID port / BACKUP port"]
        BYP{"Bypass switch I-0-II<br/>I = inverter<br/>II = grid direct"}
        DP["TĐ-DP essential board"]
        INV -->|BACKUP out| BYP
        BYP --> DP
    end

    T1 --> T2
    T1 -->|"existing T3 feeder, re-terminated<br/>(or new feeder, TBC)"| INV
    T1 -.->|"grid, for bypass"| BYP
    SM -.->|RS485| INV

    DP --> T3["TĐ-T3: floor 3"]
    DP --> OFF["Rooftop office<br/>PC, network, lights, 1 AC"]
    DP --> RF["Roof: booster pump,<br/>water treatment"]
    DP ==>|"stage 2: essential riser"| T1E
    DP ==>|"stage 2"| T2E

    classDef grid fill:#eeeeee,stroke:#888
    classDef backup fill:#d9f2d9,stroke:#2e7d32
    classDef dc fill:#fff3cd,stroke:#b8860b
    class EVN,MTR,SM,T1,F1,T2 grid
    class DP,T3,OFF,RF,T1E,T2E,BYP backup
    class PV,BAT,INV dc
```

Grey is grid only, green is on backup, yellow is the solar/battery equipment. Thick arrows are stage 2.

### Key decisions

1. **Re-use the TĐ-T1 → TĐ-T3 feeder.** It now ends on the inverter's GRID port, and TĐ-T3 is fed from TĐ-DP. Floor 3, the office and the roof pumps go on backup with almost no new cable. The feeder rating has to be enough (roughly ≥ 32 A, TBC); if it isn't, run a new feeder from TĐ-T1.
2. **The meter goes on the TĐ-T1 incomer, not at TĐ-T3.** The inverter then sees the whole house, so solar and battery power cover floors 1 and 2 too, with zero export to EVN. With the meter at TĐ-T3, solar would be throttled whenever floor 3 is idle.
3. **Bypass switch.** If the inverter fails or needs servicing, switch to II and the essential loads run straight from the grid.
4. **Not on backup:** water heaters, the induction cooktop and the other ACs. The inverter's backup output and grid pass-through are limited (about 5 kW and about 35–40 A for a typical 5 kW model, TBC).

## 3. Operating modes

```mermaid
stateDiagram-v2
    [*] --> Sunny
    Sunny: Sunny day<br/>PV → loads → battery<br/>surplus offsets the whole house<br/>export = 0
    Night: Night<br/>battery covers the house<br/>down to the reserve SOC, then grid
    Rainy: Rainy day<br/>grid charges the battery<br/>up to the reserve SOC (~1–1.5 kW)
    Outage: Grid outage<br/>inverter islands in ~10–20 ms<br/>battery + PV run TĐ-DP<br/>PV keeps charging the battery
    Bypass: Inverter fault<br/>bypass switch to II<br/>TĐ-DP runs straight from the grid

    Sunny --> Night: sunset
    Night --> Sunny: sunrise
    Night --> Rainy: little PV
    Rainy --> Sunny: sun returns
    Sunny --> Outage: grid lost
    Night --> Outage: grid lost
    Rainy --> Outage: grid lost
    Outage --> Sunny: grid back
    Sunny --> Bypass: inverter fault
    Bypass --> Sunny: repaired
```

### Charging from the grid (rainy days)

A hybrid inverter does this without solar. Suggested settings, to be checked against the chosen inverter's manual:

| Setting | Value |
| --- | --- |
| Grid charge | ON |
| Grid charge current | 20–30 A at 48 V (~1–1.5 kW), so it doesn't add to the house's peak load |
| Reserve SOC, rainy and typhoon season (Sep–Dec) | 80–100% |
| Reserve SOC, dry season | 30–40%, so solar does the daily cycling |
| Before a forecast typhoon | Force charge to 100% |
| Export limit | 0 W (zero export) |

Residential EVN power is billed in tiers, not by time of use, so grid charging saves no money and loses about 10–15% in the round trip. Its only job is keeping the battery ready for an outage. Battery discharge above the reserve should come from solar.

### Rough backup time

With about 300–500 W of essential load on average, a 10 kWh battery lasts roughly **18–30 hours** without sun. This is an estimate, not a load calculation; on a sunny day during an outage, PV extends it.

## 4. Stages

```mermaid
flowchart LR
    A["Stage 1<br/>inverter + battery<br/>meter on TĐ-T1 incomer<br/>bypass switch + TĐ-DP<br/>TĐ-T3, office, roof pumps on backup"] --> B["Stage 2<br/>essential riser down<br/>essential sections in TĐ-T1 / TĐ-T2<br/>lights, fridge, router on backup"]
    B --> C["Later, optional<br/>generator on the inverter GEN port<br/>(replaces the ATS placeholder)"]
```

## 5. Fit with the 3D model

The battery room already holds the LFP cabinet, a space for a second cabinet, the hybrid inverter, an AC board, the DC isolator, the SPD and a "future ATS" placeholder. To match this plan:

- The ATS placeholder becomes the **bypass switch**, and the AC board becomes **TĐ-DP**.
- A cable route needs adding from the stair core (TĐ-T3) to the battery room.
- The PV array (8 × 410 Wp in one string, about 300–330 V open-circuit) is within the input range of a typical 5 kW single-phase low-voltage hybrid inverter. Check this against the actual module and inverter datasheets.

None of this is in `build_scene.py` yet.

## 6. Open items for the electrician

- Sheets 5–25 of the set, especially the single-line diagram: phase count, the EVN contracted capacity and main breaker, the TĐ-T3 feeder size, and which board feeds the roof pumps.
- Earthing: in island mode the inverter must bond neutral to earth (N-PE) so the RCDs still work. Bond the PV frame and the inverter to the front-yard earth rods. The new roof is close to the building's highest point, so check lightning protection.
- SPDs on both the DC and AC sides, the DC isolator at the roof penetration, and all cable and breaker sizes (TBC; nothing has been sized here).
- Separate neutral bars and RCDs for every essential section, so grid-only and backup circuits never share a neutral.
- Notify **PC Đà Nẵng** under Decree 135/2024/ND-CP, and check the current rules. Zero export is the simplest route.
- Choose the inverter and battery models. Clearances, ventilation and grid-charge settings depend on them (see `design-notes.md` section 9, question 5).
