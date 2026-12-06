"""Steel section catalogue and properties for the screening check.

Plain Python (no Blender/FreeCAD imports), shared by build_scene.py and
frame_analysis.py. Properties are computed from nominal dimensions with square
corners (slightly overstates real cold-formed boxes: TYPICAL, not a mill table).
Units: mm, mm^2, mm^4, mm^3.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES_FILE = os.path.join(HERE, "steel_sizes.json")

# Member groups and the kind of section each uses.
GROUPS = {
    "column":       "box",   # rear + front columns
    "grid4_column": "box",   # two columns on the Grid 4 beam
    "main_beam":    "box",   # rear eave beam, front header, Grid 4 beam (span along Y)
    "rafter":       "box",   # three rafters along the slope
    "purlin":       "box",   # galvanised box purlins across the rafters
    "roof_brace":   "rod",   # X-bracing in the roof plane (tension only)
    "wall_brace":   "rod",   # X-bracing between the rear columns (tension only)
    "side_brace":   "rod",   # X-bracing on sides A and B, front column to Grid 4 column (rear-to-front stability)
}

# Common black / galvanised hollow sections in Vietnam (h x b x t), TYPICAL availability.
_BOX_SIZES = [
    (50, 50, (1.8, 2.0, 2.5, 3.0)), (60, 60, (2.0, 2.5, 3.0)), (75, 75, (2.5, 3.0, 4.0)),
    (90, 90, (3.0, 4.0, 5.0)), (100, 100, (3.0, 4.0, 5.0, 6.0)), (120, 120, (3.0, 4.0, 5.0, 6.0)),
    (150, 150, (4.0, 5.0, 6.0, 8.0)), (175, 175, (5.0, 6.0, 8.0)), (200, 200, (5.0, 6.0, 8.0)),
    (100, 50, (1.8, 2.0, 2.5, 3.0)), (120, 60, (2.0, 2.5, 3.0, 4.0)), (150, 75, (3.0, 4.0, 5.0)),
    (150, 100, (3.0, 4.0, 5.0, 6.0)), (160, 80, (3.0, 4.0, 5.0)), (200, 100, (4.0, 5.0, 6.0)),
    (200, 150, (5.0, 6.0, 8.0)), (250, 150, (5.0, 6.0, 8.0)), (300, 200, (6.0, 8.0)),
]
_ROD_DIAMETERS = (10, 12, 16, 20, 24, 27, 30)


def box_props(h, b, t):
    """Rectangular hollow section, h = depth (local strong-axis bending), b = width."""
    A = h * b - (h - 2 * t) * (b - 2 * t)
    Iy = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12      # bending about the horizontal axis (load along h)
    Iz = (h * b ** 3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12
    Am = (h - t) * (b - t); pm = 2 * ((h - t) + (b - t))
    J = 4 * Am ** 2 * t / pm
    return dict(kind="box", name=f"{'SHS' if h == b else 'RHS'} {h:g}x{b:g}x{t:g}", h=h, b=b, t=t,
                A=A, Iy=Iy, Iz=Iz, J=J, Wy=Iy / (h / 2), Wz=Iz / (b / 2),
                iy=math.sqrt(Iy / A), iz=math.sqrt(Iz / A),
                Avy=2 * h * t, Avz=2 * b * t,            # shear areas for load along h / along b
                ct_h=(h - 3 * t) / t, ct_b=(b - 3 * t) / t,
                kg_m=A * 7.85e-3)


def rod_props(d):
    A = math.pi * d ** 2 / 4
    return dict(kind="rod", name=f"Rod M{d:g}", d=d, A=A, A_net=0.78 * A, kg_m=A * 7.85e-3)


def catalogue(kind):
    if kind == "rod":
        return [rod_props(d) for d in _ROD_DIAMETERS]
    out = []
    for h, b, ts in _BOX_SIZES:
        for t in ts:
            out.append(box_props(h, b, t))
    return sorted(out, key=lambda s: s["kg_m"])


def props_from_entry(e):
    if e["kind"] == "rod":
        return rod_props(e["d"])
    return box_props(e["h"], e["b"], e["t"])


def load_sizes(path=SIZES_FILE):
    """Chosen section per group, with full properties, from steel_sizes.json."""
    with open(path) as f:
        data = json.load(f)
    return {g: {**props_from_entry(e), "status": e.get("status", "")} for g, e in data["groups"].items()}


def save_sizes(sizes, note, path=SIZES_FILE):
    keep = ("kind", "h", "b", "t", "d")
    groups = {}
    for g in GROUPS:
        s = sizes[g]
        groups[g] = {"section": s["name"], **{k: s[k] for k in keep if k in s},
                     "kg_m": round(s["kg_m"], 2), "status": s.get("status", "TRIAL - screening only, TBC by structural engineer")}
    with open(path, "w") as f:
        json.dump({"note": note, "groups": groups}, f, indent=1)
        f.write("\n")
