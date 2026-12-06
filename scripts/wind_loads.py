"""Loads and load combinations for the screening check of the rooftop steel frame.

Plain Python, no FreeCAD. Basis: TCVN 2737:2023 (loads and actions) and
QCVN 02:2022/BXD (wind zone). Every value below is a screening input marked
ASSUMED: the structural engineer must confirm or replace it. Pressures in kPa (kN/m2).
"""
import math

ASSUMED = "ASSUMED - engineer to confirm"

WIND = {
    "W0_kPa": dict(value=1.25, source="QCVN 02:2022/BXD Table 5.1: Da Nang city districts (excl. parts of Hoa Vang) in wind zone III; TCVN 2737:2023 Table 7: zone III W0 = 125 daN/m2", status=ASSUMED),
    "gamma_T": dict(value=0.852, source="TCVN 2737:2023 cl. 10.2.2: 20-year to 10-year conversion, W3s,10 = 0.852 W0", status=ASSUMED),
    "terrain": dict(value="B", source="TCVN 2737:2023 Table 8. B (relatively open) chosen as conservative for a dense townhouse street; C may apply if obstacles >= 10 m hold for 30h around the site", status=ASSUMED),
    "Gf": dict(value=0.85, source="TCVN 2737:2023 cl. 10.2.7.2: rigid structure (T1 <= 1 s)", status=ASSUMED),
    "gamma_f": dict(value=2.1, source="TCVN 2737:2023 cl. 10.1.6: reliability factor for main wind load", status=ASSUMED),
    "gamma_n": dict(value=1.0, source="TCVN 2737:2023 Annex H, Table H.1: consequence class C2 (ordinary); ULS only", status=ASSUMED),
    "ci": dict(value=0.2, source="TCVN 2737:2023 F.12.2: opening ratio <= 5 %, ci = +/-0.2, sign taken as the worse case", status=ASSUMED),
    "c_under_open": dict(value=0.8, source="Open strips under the roof (rear drainage strip, front access strip) facing the wind: underside pressure taken as the windward-wall value +0.8 (TCVN 2737:2023 Table F.4 zone D; EN 1991-1-4 7.2.1 overhang rule). Conservative simplification", status=ASSUMED),
    "wall_D": dict(value=0.8, source="TCVN 2737:2023 Table F.4, zone D (windward wall), h/d ~ 1", status=ASSUMED),
    "wall_E": dict(value=-0.5, source="TCVN 2737:2023 Table F.4, zone E (leeward wall), h/d ~ 1", status=ASSUMED),
}

# TCVN 2737:2023 Table F.3a / F.3b, mono-pitch roof, at 5 and 15 degrees (interpolated to the pitch).
CE_TABLE = {
    "th0_neg": {5: dict(F=-1.7, G=-1.2, H=-0.6), 15: dict(F=-0.9, G=-0.8, H=-0.3)},
    "th0_pos": {5: dict(F=0.0, G=0.0, H=0.0), 15: dict(F=0.2, G=0.2, H=0.2)},
    "th180":   {5: dict(F=-2.3, G=-1.3, H=-0.8), 15: dict(F=-2.5, G=-1.3, H=-0.9)},
    "th90":    {5: dict(Fup=-2.1, Flow=-2.1, G=-1.8, H=-0.6, I=-0.5), 15: dict(Fup=-2.4, Flow=-1.6, G=-1.9, H=-0.8, I=-0.7)},
}

GRAVITY = {
    "panel": dict(value=0.18, source="80 mm insulated metal panel, mineral-wool core (~18 kg/m2)", status=ASSUMED),
    "services": dict(value=0.05, source="lights, cable trays, fixings hung from the roof", status=ASSUMED),
    "pv": dict(value=0.15, source="410 Wp modules ~21.5 kg / 1.95 m2 + rails and hooks, over the array footprint", status=ASSUMED),
    "live": dict(value=0.30, source="TCVN 2737:2023 Table 4, zone H: roof not in use, maintenance access only", status=ASSUMED),
}

# Load factors (gamma_f) for permanent and imposed loads.
FACTORS = {
    "steel": dict(max=1.05, min=0.9, source="TCVN 2737:2023 Table 1 (metal) and cl. 7.3 (0.9 where less weight is worse)"),
    "panel": dict(max=1.2, min=0.9, source="TCVN 2737:2023 Table 1, item 1c factory-made layers; cl. 7.3"),
    "services": dict(max=1.3, min=0.0, source="TCVN 2737:2023 Table 1, item 1c site-made (ASSUMED); ignored when it helps"),
    "pv": dict(max=1.1, min=0.9, source="ASSUMED equipment factor; cl. 7.3 for the minimum"),
    "live": dict(max=1.3, source="TCVN 2737:2023 cl. 8.3.5a"),
    "psi_2": dict(value=0.9, source="TCVN 2737:2023 cl. 6.4: second short-term load"),
}

WIND_CASES = {
    "th0": "wind from the rear (low edge, over the light well) blowing toward the front",
    "th180": "wind from the front (high edge, stair hall) blowing toward the rear",
    "th90": "wind from side A blowing toward side B",
    "th270": "wind from side B blowing toward side A",
}


def v(d, k):
    return d[k]["value"]


def k_ze(z_m, terrain):
    """TCVN 2737:2023 cl. 10.2.5, formula (12) with Table 8 parameters and the k caps."""
    zg, zmin, alpha, cap = {"A": (213.36, 2.13, 11.5, 1.99), "B": (274.32, 4.57, 9.5, 1.97), "C": (365.76, 9.14, 7.0, 1.98)}[terrain]
    return min(cap, 2.01 * (max(z_m, zmin) / zg) ** (2 / alpha))


def _interp(tab, pitch):
    a, b = tab[5], tab[15]
    f = (pitch - 5) / 10
    return {k: a[k] + (b[k] - a[k]) * f for k in a}


class RoofWind:
    """External/internal pressure coefficients on the mono-pitch roof (plan coordinates, mm)."""

    def __init__(self, geo):
        self.g = geo
        self.pitch = geo["pitch_deg"]
        self.x0, self.x1 = geo["roof_rear_x"] - geo["panel_overhang_u"], geo["roof_front_x"]
        self.y0, self.y1 = geo["roof_y"]
        self.h_m = (geo["terrace_level_mm"] + geo["roof_top_max"]) / 1000
        self.k = k_ze(self.h_m, v(WIND, "terrain"))
        self.q = v(WIND, "W0_kPa") * v(WIND, "gamma_T") * self.k * v(WIND, "Gf")   # characteristic, per unit c
        self.ce = {k: _interp(t, self.pitch) for k, t in CE_TABLE.items()}
        self.ex, self.ey = self.x1 - self.x0, self.y1 - self.y0

    def ce_top(self, x, y, case, downward):
        """External coefficient on the top surface (+ = toward the surface)."""
        if case in ("th0", "th180"):
            b, d_edge = self.ey, (x - self.x0) if case == "th0" else (self.x1 - x)
            e = min(b, 2 * self.h_m * 1000)
            tab = self.ce["th0_pos" if downward else "th0_neg"] if case == "th0" else self.ce["th180"]
            if downward and case == "th180":
                return 0.0
            if d_edge < e / 10:
                return tab["F"] if (y - self.y0 < e / 4 or self.y1 - y < e / 4) else tab["G"]
            return tab["H"]
        b = self.ex
        e = min(b, 2 * self.h_m * 1000)
        d_edge = (y - self.y0) if case == "th90" else (self.y1 - y)
        if downward:
            return 0.0
        t = self.ce["th90"]
        if d_edge < e / 10:
            if self.x1 - x < e / 4:
                return t["Fup"]
            if x - self.x0 < e / 4:
                return t["Flow"]
            return t["G"]
        return t["H"] if d_edge < e / 2 else t["I"]

    def c_under(self, x, case, downward):
        """Pressure under the roof (+ = pushing the roof up)."""
        ex0, ex1 = self.g["enclosed_x"]
        if ex0 <= x <= ex1:
            return -v(WIND, "ci") if downward else v(WIND, "ci")
        if downward:
            return 0.0
        rear = x < ex0
        open_to = {"th0": rear, "th180": False, "th90": True, "th270": True}[case]
        return v(WIND, "c_under_open") if open_to else 0.0

    def p_down(self, x, y, case, downward):
        """Characteristic net pressure, kPa, + = pushing the roof down (normal to the slope)."""
        return self.q * (self.ce_top(x, y, case, downward) - self.c_under(x, case, downward))

    def wall_forces(self, case):
        """Horizontal wall wind delivered to roof level (top half of each wall), kN, characteristic.
        Returns [(wall, direction vector, total force)]."""
        w = self.g["walls"]
        cnet = v(WIND, "wall_D") - v(WIND, "wall_E")
        if case in ("th0", "th180"):
            hw = (w["underside_rear"] + w["underside_front"]) / 2 - w["floor_z"]
            F = self.q * cnet * (self.ey / 1000) * (hw / 2000)
            return [("rear+front walls", (1 if case == "th0" else -1, 0, 0), F)]
        ex0, ex1 = self.g["enclosed_x"]
        hw = (w["underside_rear"] + w["underside_front"]) / 2 - w["parapet_top"]
        F = self.q * cnet * ((ex1 - ex0) / 1000) * (hw / 2000)
        return [("side walls A+B", (0, 1 if case == "th90" else -1, 0), F)]


def combinations():
    """ULS and SLS combinations (TCVN 2737:2023 cl. 6). Each: name, kind, factors, wind (case, factor, downward)."""
    F, gw, gn = FACTORS, v(WIND, "gamma_f"), v(WIND, "gamma_n")
    gmax = {k: F[k]["max"] for k in ("steel", "panel", "services", "pv")}
    gmin = {k: F[k]["min"] for k in ("steel", "panel", "services", "pv")}
    out = [dict(name="ULS_gravity", kind="ULS", desc="max dead + roof live",
                f={**{k: x * gn for k, x in gmax.items()}, "live": F["live"]["max"] * gn}, wind=None)]
    for c in WIND_CASES:
        out.append(dict(name=f"ULS_uplift_{c}", kind="ULS", desc=f"min dead + wind uplift, {WIND_CASES[c]}",
                        f={**{k: x * gn for k, x in gmin.items()}, "live": 0.0}, wind=(c, gw * gn, False)))
    for c in WIND_CASES:
        out.append(dict(name=f"ULS_down_{c}", kind="ULS", desc=f"max dead + wind (pressure / internal suction) + 0.9 live, {WIND_CASES[c]}",
                        f={**{k: x * gn for k, x in gmax.items()}, "live": F["live"]["max"] * F["psi_2"]["value"] * gn}, wind=(c, gw * gn, True)))
    out.append(dict(name="SLS_gravity", kind="SLS", desc="dead + roof live (characteristic)",
                    f={"steel": 1, "panel": 1, "services": 1, "pv": 1, "live": 1}, wind=None))
    for c in WIND_CASES:
        out.append(dict(name=f"SLS_uplift_{c}", kind="SLS", desc=f"dead + characteristic wind uplift, {WIND_CASES[c]}",
                        f={"steel": 1, "panel": 1, "services": 0, "pv": 1, "live": 0}, wind=(c, 1.0, False)))
    return out


if __name__ == "__main__":
    import json, os, sys
    geo = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "frame_geometry.json")))
    rw = RoofWind(geo)
    print(f"h = {rw.h_m:.2f} m, k(ze) = {rw.k:.3f}, q(char, per unit c) = {rw.q:.3f} kPa, design x{v(WIND, 'gamma_f')} = {rw.q * v(WIND, 'gamma_f'):.3f} kPa")
    for c in WIND_CASES:
        ps = [rw.p_down(x, y, c, False) for x in range(int(rw.x0), int(rw.x1), 50) for y in range(0, 5001, 50)]
        print(c, f"net char. min {min(ps):.2f} max {max(ps):.2f} kPa")
    print(len(combinations()), "combinations")
