"""Screening check of the rooftop steel frame for gravity and typhoon wind.

Run with FreeCAD's command-line interpreter (it supplies numpy and FreeCAD, and
ships the CalculiX solver):
    ROOFTOP_ROOT=<project> [FRAME_RESIZE=1] freecadcmd scripts/frame_analysis.py

Inputs: scripts/frame_geometry.json (written by build_scene.py),
scripts/steel_sizes.json, scripts/wind_loads.py.
Outputs: analysis/frame_report.md, analysis/frame_results.json,
analysis/rooftop-frame.FCStd, analysis/ccx/*.inp.

This is a SCREENING CHECK for discussion, not a structural design or a
verification. The CalculiX deck is written directly (B32R box beams, T3D2
tension-only rods) because FreeCAD's FEM input writer gave a wrong cantilever
deflection in a spike on FreeCAD 26.3; FreeCAD is used for the handover model.
"""
import concurrent.futures as cf
import datetime, json, math, os, shutil, subprocess, sys

import numpy as np

ROOT = os.environ.get("ROOFTOP_ROOT") or os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import steel_sections as SS
import wind_loads as WL

OUT = os.path.join(ROOT, "analysis")
CCX_DIR = os.path.join(OUT, "ccx")
RESIZE = os.environ.get("FRAME_RESIZE") == "1"
E, NU = 210000.0, 0.3
FY = 235.0
GAMMA_M = 1.05
F_D = FY / GAMMA_M
STEEL_GAMMA = 78.5e-6            # N/mm3
CONNECTION_ALLOWANCE = 1.10      # plates, bolts, cleats on top of member self-weight (ASSUMED)
ALPHA_BUCKLING = 0.49            # buckling curve c, cold-formed hollow sections (ASSUMED)
K_COLUMN = 2.0                   # sway columns with pinned bases (ASSUMED, conservative)
BASE = os.environ.get("FRAME_BASE", "pinned")   # pinned | fixed
DEFL_GRAVITY, DEFL_WIND, DRIFT = 200, 150, 300   # L/200, L/150, hs/300 (see report)
MAX_DEPTH = {"column": 200, "grid4_column": 200, "main_beam": 250, "rafter": 250, "purlin": 150}
UTIL_TARGET = 0.95
MIN_T = {"column": 3.0, "grid4_column": 3.0, "main_beam": 3.0, "rafter": 3.0, "purlin": 1.8}   # coastal durability, ASSUMED
MIN_ROD = 12                                                                                  # smallest rod with a practical turnbuckle, ASSUMED
SUPPORTED_BY = {"rafter": ("main_beam",), "purlin": ("rafter",), "main_beam": ("column", "grid4_column")}
STUB_SIZE = {"rafter": 40, "purlin": 30}   # solid square bearing stubs (bolted cleat stand-in), mm, ASSUMED
BUILD_ORDER = ("column", "grid4_column", "main_beam", "rafter", "purlin", "roof_brace", "wall_brace", "side_brace")


def ccx_binary():
    for c in (os.environ.get("CCX"), os.path.join(os.path.dirname(sys.executable), "ccx"),
              "/Applications/FreeCAD.app/Contents/Resources/bin/ccx", shutil.which("ccx")):
        if c and os.path.isfile(c):
            return c
    raise SystemExit("CalculiX (ccx) not found: set CCX")


CCX = ccx_binary()


# ---------------------------------------------------------------------------
# model
# ---------------------------------------------------------------------------
class Model:
    """Wireline frame at the real member levels: rafters on the reference line from build_scene.py,
    main beams (and the column tops / brace tops under them) below it, purlins above it. Each bearing
    (rafter on main beam, purlin on rafter) is a short slender stub: nearly pinned in bending, stiff axially."""

    def __init__(self, geo, sizes):
        self.geo, self.sizes = geo, sizes
        self.xyz = []
        self.node_groups = {}
        self.elems = []      # dict(id, member, group, kind, nodes, L)
        self.members = []    # dict(name, group, kind, segs=[[node ids along the segment]], n1, pts)
        self.stubs = []      # dict(kind, nodes, L)
        self.bearing = {"rafter": set(), "purlin": set()}
        p = math.radians(geo["pitch_deg"])
        self.n_up = np.array([-math.sin(p), 0.0, math.cos(p)])
        h = lambda g: sizes[g]["h"] if g in sizes else 0.0
        self.d_mb = (h("main_beam") + h("rafter")) / 2
        self.d_pu = (h("rafter") + h("purlin")) / 2
        for m in sorted(geo["members"], key=lambda m: BUILD_ORDER.index(m["group"])):
            self.add_member(m)
        self.add_stubs()
        self.supports = []
        for s in geo["supports"]:
            self.supports.append(dict(name=s["name"], on=s["on"], node=self.node(s["at"])))
        self.xyz = np.array(self.xyz)

    def find(self, p):
        for i, q in enumerate(self.xyz):
            if abs(q[0] - p[0]) < 2 and abs(q[1] - p[1]) < 2 and abs(q[2] - p[2]) < 2:
                return i + 1
        return None

    def node(self, p, group=None, new=False):
        p = np.asarray(p, float)
        n = None if new else self.find(p)
        if n is None:
            self.xyz.append(p)
            n = len(self.xyz)
        if group:
            self.node_groups.setdefault(n, set()).add(group)
        return n

    def place(self, g, q):
        q = np.array(q, float)
        if g == "main_beam" or (g in ("column", "grid4_column", "wall_brace", "side_brace") and q[2] > 1):
            return q - np.array([0.0, 0.0, self.d_mb])
        if g == "purlin":
            return q + self.n_up * self.d_pu
        return q

    def add_member(self, m):
        g = m["group"]; kind = SS.GROUPS[g]
        pts = [self.place(g, q) for q in m["pts"]]
        if g in ("rafter", "purlin", "roof_brace"):
            n1 = self.n_up
        elif g == "main_beam":
            n1 = np.array([0.0, 0.0, 1.0])
        else:
            n1 = np.array([1.0, 0.0, 0.0])
        mem = dict(name=m["name"], group=g, kind=kind, segs=[], n1=n1.tolist(), pts=[q.tolist() for q in pts], ref_pts=m["pts"])
        for a, b in zip(pts[:-1], pts[1:]):
            L = float(np.linalg.norm(b - a))
            if kind == "rod":
                na, nb = self.node(a, g), self.node(b, g)
                self.elems.append(dict(id=len(self.elems) + 1, member=m["name"], group=g, kind="rod", nodes=[na, nb], L=L))
                mem["segs"].append([na, nb]); continue
            ne = max(4, math.ceil(L / 150))
            ids = [self.node(a + (b - a) * k / (2 * ne), g) for k in range(2 * ne + 1)]
            for k in range(ne):
                self.elems.append(dict(id=len(self.elems) + 1, member=m["name"], group=g, kind="beam",
                                       nodes=ids[2 * k: 2 * k + 3], L=L / ne))
            mem["segs"].append(ids)
        self.members.append(mem)

    def add_stubs(self):
        for m in self.members:
            if m["group"] not in self.bearing:
                continue
            below, under = ((np.array([0.0, 0.0, -self.d_mb]), "main_beam") if m["group"] == "rafter"
                            else (-self.n_up * self.d_pu, "rafter"))
            for q in m["pts"]:
                top = self.find(np.array(q))
                bot = self.find(np.array(q) + below)
                if top is None or bot is None or under not in self.node_groups.get(bot, ()):
                    continue
                mid = self.node((self.xyz[top - 1] + self.xyz[bot - 1]) / 2, new=True)
                self.stubs.append(dict(kind=m["group"], nodes=[top, mid, bot], L=float(np.linalg.norm(below))))
                self.bearing[m["group"]].add(top)

    # ---- loads ---------------------------------------------------------------
    def self_weight(self, sizes):
        F = np.zeros((len(self.xyz), 3))
        for e in self.elems:
            w = sizes[e["group"]]["A"] * STEEL_GAMMA * CONNECTION_ALLOWANCE * e["L"]
            if e["kind"] == "rod":
                for n in e["nodes"]: F[n - 1, 2] -= w / 2
            else:
                for n, f in zip(e["nodes"], (1 / 6, 2 / 3, 1 / 6)): F[n - 1, 2] -= w * f
        return F

    def roof_patches(self):
        """Purlin elements with their tributary roof rectangles in (u, y)."""
        if hasattr(self, "_patches"):
            return self._patches
        g = self.geo; us = g["purlin_u"]
        bounds = [-g["panel_overhang_u"]] + [(a + b) / 2 for a, b in zip(us[:-1], us[1:])] + [g["Lr"]]
        purlins = [m for m in self.members if m["group"] == "purlin"]
        purlins.sort(key=lambda m: m["pts"][0][0])
        out = []
        p = math.radians(g["pitch_deg"])
        for i, m in enumerate(purlins):
            for seg in m["segs"]:
                for k in range(0, len(seg) - 1, 2):
                    a, mid, b = seg[k], seg[k + 1], seg[k + 2]
                    y0, y1 = sorted((self.xyz[a - 1][1], self.xyz[b - 1][1]))
                    out.append(dict(nodes=(a, mid, b), u=(bounds[i], bounds[i + 1]), y=(y0, y1)))
        self._patches = (out, p)
        return self._patches

    def area_load(self, fn, normal=False):
        """Integrate a surface load fn(x, y) [kPa] over the roof and lump it on purlin nodes.
        normal=False: vertical load (fn > 0 = down). normal=True: fn > 0 pushes the roof down along -n_up."""
        patches, p = self.roof_patches()
        R = self.geo["roof_rear_x"]
        F = np.zeros((len(self.xyz), 3))
        for pa in patches:
            (u0, u1), (y0, y1) = pa["u"], pa["y"]
            nu, ny = 8, max(2, int((y1 - y0) / 150))
            du, dy = (u1 - u0) / nu, (y1 - y0) / ny
            tot = 0.0
            for iu in range(nu):
                x = R + (u0 + (iu + 0.5) * du) * math.cos(p)
                for iy in range(ny):
                    tot += fn(x, y0 + (iy + 0.5) * dy) * du * dy * 1e-3     # kPa * mm2 -> N
            vec = -tot * self.n_up if normal else np.array([0.0, 0.0, -tot])
            for n, f in zip(pa["nodes"], (1 / 6, 2 / 3, 1 / 6)):
                F[n - 1] += vec * f
        return F

    def wall_load(self, rw, case):
        F = np.zeros((len(self.xyz), 3))
        rafters = {m["name"]: m for m in self.members if m["group"] == "rafter"}
        D, Ew = WL.v(WL.WIND, "wall_D"), -WL.v(WL.WIND, "wall_E")
        for _, d, tot in rw.wall_forces(case):
            d = np.array(d, float); tot *= 1000.0     # kN -> N
            if case in ("th0", "th180"):
                xw = self.geo["walls"]["rear_x"] if case == "th0" else self.geo["walls"]["front_x"]
                xl = self.geo["walls"]["front_x"] if case == "th0" else self.geo["walls"]["rear_x"]
                for x, share in ((xw, D / (D + Ew)), (xl, Ew / (D + Ew))):
                    for nm, wgt in (("Rafter_A", 0.25), ("Rafter_Mid", 0.5), ("Rafter_B", 0.25)):
                        ids = [n for s in rafters[nm]["segs"] for n in s]
                        n = min(ids, key=lambda i: abs(self.xyz[i - 1][0] - x))
                        F[n - 1] += d * tot * share * wgt
            else:
                ex0, ex1 = self.geo["enclosed_x"]
                for nm, share in (("Rafter_A" if case == "th90" else "Rafter_B", D / (D + Ew)),
                                  ("Rafter_B" if case == "th90" else "Rafter_A", Ew / (D + Ew))):
                    ids = sorted({n for s in rafters[nm]["segs"] for n in s if ex0 <= self.xyz[n - 1][0] <= ex1})
                    for n in ids:
                        F[n - 1] += d * tot * share / len(ids)
        return F


# ---------------------------------------------------------------------------
# CalculiX
# ---------------------------------------------------------------------------
def write_inp(path, model, sizes, F, off_rods=()):
    L = ["** Rooftop frame screening check - written by scripts/frame_analysis.py (units N, mm, MPa)",
         "*NODE, NSET=NALL"]
    L += [f"{i + 1}, {x:.3f}, {y:.3f}, {z:.3f}" for i, (x, y, z) in enumerate(model.xyz)]
    for mi, m in enumerate(model.members):
        es = [e for e in model.elems if e["member"] == m["name"] and e["id"] not in off_rods]
        if not es:
            continue
        typ = "T3D2" if m["kind"] == "rod" else "B32R"
        L.append(f"** {m['name']}")
        L.append(f"*ELEMENT, TYPE={typ}, ELSET=M{mi + 1}")
        L += [f"{e['id']}, " + ", ".join(map(str, e["nodes"])) for e in es]
    for si, s in enumerate(model.supports):
        L += [f"** support {s['name']}", f"*NSET, NSET=S{si + 1}", str(s["node"])]
    L += ["*MATERIAL, NAME=STEEL", "*ELASTIC", f"{E}, {NU}"]
    for mi, m in enumerate(model.members):
        s = sizes[m["group"]]
        if not any(e["member"] == m["name"] and e["id"] not in off_rods for e in model.elems):
            continue
        if m["kind"] == "rod":
            L += [f"*SOLID SECTION, ELSET=M{mi + 1}, MATERIAL=STEEL", f"{s['A']:.3f}"]
        else:
            t = s["t"]
            L += [f"*BEAM SECTION, ELSET=M{mi + 1}, MATERIAL=STEEL, SECTION=BOX",
                  f"{s['h']}, {s['b']}, {t}, {t}, {t}, {t}", "{:.6f}, {:.6f}, {:.6f}".format(*m["n1"])]
    if model.stubs:
        nid = len(model.elems)
        for kind in STUB_SIZE:
            st = [x for x in model.stubs if x["kind"] == kind]
            if not st:
                continue
            L.append(f"*ELEMENT, TYPE=B32R, ELSET=STUB_{kind.upper()}")
            for x in st:
                nid += 1
                L.append(f"{nid}, " + ", ".join(map(str, x["nodes"])))
            L += [f"*BEAM SECTION, ELSET=STUB_{kind.upper()}, MATERIAL=STEEL, SECTION=RECT",
                  f"{STUB_SIZE[kind]}, {STUB_SIZE[kind]}", "0.000000, 1.000000, 0.000000"]
    L += ["*STEP", "*STATIC", "*BOUNDARY"]
    for si, s in enumerate(model.supports):
        L.append(f"S{si + 1}, 1, {3 if BASE == 'pinned' else 6}")
    L.append("*CLOAD")
    for i, f in enumerate(F):
        for d in range(3):
            if abs(f[d]) > 1e-9:
                L.append(f"{i + 1}, {d + 1}, {f[d]:.6f}")
    L += ["*NODE PRINT, NSET=NALL", "U"]
    for si, s in enumerate(model.supports):
        L += [f"*NODE PRINT, NSET=S{si + 1}", "RF"]
    L += ["*EL FILE, SECTION FORCES, OUTPUT=2D", "S", "*NODE FILE, OUTPUT=2D", "U", "*END STEP"]
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")


def run_ccx(path):
    wd, base = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0]
    r = subprocess.run([CCX, base], cwd=wd, capture_output=True, text=True,
                       env={**os.environ, "OMP_NUM_THREADS": "1"})
    if "ERROR" in r.stdout or r.returncode != 0 or not os.path.exists(os.path.join(wd, base + ".frd")):
        msg = "\n".join(l for l in r.stdout.splitlines() if "ERROR" in l or "error" in l)[:2000]
        raise RuntimeError(f"CalculiX failed on {path}:\n{msg}")
    return read_dat(os.path.join(wd, base + ".dat")), read_frd_sf(os.path.join(wd, base + ".frd"))


def read_dat(path):
    U, RF, cur, kind = {}, {}, None, None
    for line in open(path):
        s = line.strip()
        if s.startswith("displacements"):
            kind, cur = "U", None
        elif s.startswith("forces"):
            kind, cur = "RF", s.split("for set ")[1].split()[0]
        elif s and kind and s[0].isdigit() or (s[:1] == "-" and kind):
            parts = s.split()
            try:
                vals = [float(v) for v in parts]
            except ValueError:
                continue
            if kind == "U" and len(vals) == 4:
                U[int(vals[0])] = vals[1:]
            elif kind == "RF" and len(vals) == 4:
                RF[cur] = vals[1:]
    return dict(U=U, RF=RF)


def read_frd_sf(path):
    SF, on = {}, False
    for line in open(path):
        if line.startswith(" -4"):
            on = line.split()[1] == "STRESS"
            continue
        if on and line.startswith(" -3"):
            on = False
        if on and line.startswith(" -1"):
            n = int(line[3:13])
            SF[n] = [float(line[13 + 12 * i: 25 + 12 * i]) for i in range(6)]
    return SF


def solve(model, sizes, F, tag):
    """Linear solve with tension-only rods: drop rods in compression and re-solve."""
    off = set()
    rods = [e for e in model.elems if e["kind"] == "rod"]
    F_sup = {}
    F = F.copy()
    for s in model.supports:
        F_sup[s["name"]] = F[s["node"] - 1].copy()
        F[s["node"] - 1] = 0.0   # CalculiX leaves loads on restrained DOFs out of RF; carried straight to the base below
    for it in range(8):
        os.makedirs(os.path.join(CCX_DIR, tag), exist_ok=True)
        path = os.path.join(CCX_DIR, tag, f"{tag}.inp")
        write_inp(path, model, sizes, F, off)
        dat, sf = run_ccx(path)
        U = np.array([dat["U"].get(i + 1, [0, 0, 0]) for i in range(len(model.xyz))])
        comp = {}
        for e in rods:
            if e["id"] in off:
                continue
            a, b = e["nodes"]
            ax = model.xyz[b - 1] - model.xyz[a - 1]; Lr = np.linalg.norm(ax)
            N = E * sizes[e["group"]]["A"] / Lr * np.dot(ax / Lr, U[b - 1] - U[a - 1])
            if N < -1.0:
                comp[e["id"]] = N
        # at most one diagonal of each X pair goes slack: when both are compressed (column shortening
        # under gravity) the less compressed one stays in, standing in for brace pretension
        newly = set()
        for pair in {e["member"].rsplit("_", 1)[0] for e in rods}:
            ids = [e["id"] for e in rods if e["member"].rsplit("_", 1)[0] == pair]
            if any(i in off for i in ids):
                continue
            cs = [i for i in ids if i in comp]
            if cs:
                newly.add(min(cs, key=lambda i: comp[i]))
        if not newly:
            break
        off |= newly
    rodN = {}
    for e in rods:
        a, b = e["nodes"]
        ax = model.xyz[b - 1] - model.xyz[a - 1]; Lr = np.linalg.norm(ax)
        rodN[e["id"]] = 0.0 if e["id"] in off else float(E * sizes[e["group"]]["A"] / Lr * np.dot(ax / Lr, U[b - 1] - U[a - 1]))
    RF = {s["name"]: np.array(dat["RF"][f"S{si + 1}"]) - F_sup[s["name"]] for si, s in enumerate(model.supports)}
    applied = F.sum(axis=0) + sum(F_sup.values()); react = sum(RF.values())
    scale = max(np.abs(applied).max(), 1.0)
    err = float(np.abs(applied + react).max() / scale)
    if err > 0.01:
        raise RuntimeError(f"{tag}: equilibrium check failed (applied {applied}, reactions {react}, error {err:.2%}). "
                           "The frame is probably unstable (a mechanism): check its bracing and supports.")
    return dict(U=U, SF=sf, RF=RF, rodN=rodN, off=sorted(off), eq_err=err, applied=applied)


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------
def chi(lam_bar):
    phi = 0.5 * (1 + ALPHA_BUCKLING * (lam_bar - 0.2) + lam_bar ** 2)
    return min(1.0, 1 / (phi + math.sqrt(max(phi ** 2 - lam_bar ** 2, 0.0))))


def member_support_spans(model):
    """Buckling / deflection span of each beam member: distance between the points where it is supported."""
    nodes_of = {}
    for m in model.members:
        nodes_of.setdefault(m["group"], set()).update(n for s in m["segs"] for n in s)
    spans = {}
    for m in model.members:
        if m["kind"] == "rod":
            continue
        ids = [n for s in m["segs"] for n in s]
        ids = list(dict.fromkeys(ids))
        if m["group"] in ("column", "grid4_column"):
            spans[m["name"]] = dict(kL=K_COLUMN * np.linalg.norm(model.xyz[ids[-1] - 1] - model.xyz[ids[0] - 1]), sup=[ids[0], ids[-1]], ids=ids)
            continue
        sup_groups = SUPPORTED_BY[m["group"]]
        if m["group"] in model.bearing:
            sup = [n for n in ids if n in model.bearing[m["group"]]]
        else:
            sup = [n for n in ids if any(n in nodes_of.get(g, ()) for g in sup_groups)]
        pos = lambda n: float(np.dot(model.xyz[n - 1] - model.xyz[ids[0] - 1], model.xyz[ids[-1] - 1] - model.xyz[ids[0] - 1]) / np.linalg.norm(model.xyz[ids[-1] - 1] - model.xyz[ids[0] - 1]))
        sp = [pos(n) for n in sup]
        gaps = [b - a for a, b in zip(sp[:-1], sp[1:])]
        spans[m["name"]] = dict(kL=max(gaps) if gaps else pos(ids[-1]), sup=sup, ids=ids, pos={n: pos(n) for n in ids})
    return spans


def section_forces(model, m, res):
    """Section forces at the nodes of a beam member: (N, M_strong, M_weak, V_strong, V_weak).
    CalculiX averages nodal section forces over every element at a node, so values at joints
    (shared with other members) and at the midside nodes next to them are polluted. Only the
    clean interior nodes of each segment are read; joint values are extrapolated from them."""
    out = {}
    for seg in m["segs"]:
        clean = list(range(2, len(seg) - 2))
        pts = [model.xyz[n - 1] for n in seg]
        s_of = lambda k: float(np.linalg.norm(pts[k] - pts[0]))
        val = lambda k: np.array([res["SF"][seg[k]][i] for i in (2, 5, 4, 0, 1)])
        for k in clean:
            out[seg[k]] = val(k)
        for end_k, near in ((0, clean[:2]), (len(seg) - 1, clean[-2:][::-1])):
            if len(near) == 2:
                a, b = near
                f = (s_of(end_k) - s_of(a)) / (s_of(b) - s_of(a))
                v = val(a) + (val(b) - val(a)) * f
            else:
                v = val(near[0])
            n = seg[end_k]
            if n not in out or abs(v[1]) + abs(v[2]) > abs(out[n][1]) + abs(out[n][2]):
                out[n] = v
    return {n: (float(v[0]), float(v[1]), float(v[2]), float(abs(v[3])), float(abs(v[4]))) for n, v in out.items()}


def util_beam(s, kL, N, Ms, Mw, Vs, Vw):
    lam = kL / min(s["iy"], s["iz"]) / (math.pi * math.sqrt(E / FY))
    c = chi(lam) if N < 0 else 1.0
    u_nm = abs(N) / (c * s["A"] * F_D) + abs(Ms) / (s["Wy"] * F_D) + abs(Mw) / (s["Wz"] * F_D)
    tau = F_D / math.sqrt(3)
    u_v = max(Vs / (s["Avy"] * tau), Vw / (s["Avz"] * tau))
    return max(u_nm, u_v), ("N+M" if u_nm >= u_v else "V")


def local_class_ok(group, s):
    if s["kind"] != "box":
        return True
    if group in ("column", "grid4_column"):
        return max(s["ct_h"], s["ct_b"]) <= 42
    return s["ct_b"] <= 42 and s["ct_h"] <= 124


def check_all(model, sizes, results, spans, combos):
    """Per-member worst utilisation and per-span deflections over all combinations."""
    mem_res = {}
    defl = []
    for m in model.members:
        g, s = m["group"], sizes[m["group"]]
        worst = dict(util=0.0, combo=None, mode=None, forces=None)
        for c in combos:
            res = results[c["name"]]
            if c["kind"] != "ULS":
                continue
            if m["kind"] == "rod":
                for e in model.elems:
                    if e["member"] == m["name"]:
                        N = res["rodN"][e["id"]]
                        u = max(N, 0) / (s["A_net"] * F_D)
                        if u > worst["util"]:
                            worst = dict(util=u, combo=c["name"], mode="tension", forces=dict(N=N))
                continue
            sf = section_forces(model, m, res)
            kL = spans[m["name"]]["kL"]
            for n, (N, Ms, Mw, Vs, Vw) in sf.items():
                u, mode = util_beam(s, kL, N, Ms, Mw, Vs, Vw)
                if u > worst["util"]:
                    worst = dict(util=u, combo=c["name"], mode=mode, forces=dict(N=N, Ms=Ms, Mw=Mw, Vs=Vs, Vw=Vw, kL=kL))
        mem_res[m["name"]] = dict(group=g, **worst)
    for m in model.members:
        if m["kind"] == "rod":
            continue
        sp = spans[m["name"]]
        for c in combos:
            if c["kind"] != "SLS":
                continue
            U = results[c["name"]]["U"]
            lim = DEFL_GRAVITY if c["wind"] is None else DEFL_WIND
            if m["group"] in ("column", "grid4_column"):
                a, b = sp["sup"]
                hs = model.xyz[b - 1][2] - model.xyz[a - 1][2]
                dv = (U[b - 1] - U[a - 1])[:2]
                d = float(np.linalg.norm(dv)); lim_d = hs / DRIFT
                defl.append(dict(member=m["name"], group=m["group"], combo=c["name"], kind="drift", d=d, L=hs, limit=lim_d, ratio=d / lim_d,
                                 rx=abs(float(dv[0])) / lim_d, ry=abs(float(dv[1])) / lim_d, x=float(model.xyz[a - 1][0])))
                continue
            pos, sup, ids = sp["pos"], sp["sup"], sp["ids"]
            sup_pos = sorted((pos[n], n) for n in sup)
            for n in ids:
                p = pos[n]
                if sup_pos and (p < sup_pos[0][0] - 1 or p > sup_pos[-1][0] + 1):
                    s0, s1 = (sup_pos[0], sup_pos[1] if len(sup_pos) > 1 else None) if p < sup_pos[0][0] else (sup_pos[-1], sup_pos[-2] if len(sup_pos) > 1 else None)
                    ref = U[s0[1] - 1]
                    if s1 is not None:   # extend the adjacent span's chord so rigid-body rotation is not counted
                        ref = ref + (U[s0[1] - 1] - U[s1[1] - 1]) * (p - s0[0]) / (s0[0] - s1[0])
                    end = min(pos.values()) if p < sup_pos[0][0] else max(pos.values())
                    L = abs(end - s0[0]) * 2; d = np.linalg.norm(U[n - 1] - ref); kind = "cantilever"
                else:
                    lo = max((q for q in sup_pos if q[0] <= p + 1e-6), default=None)
                    hi = min((q for q in sup_pos if q[0] >= p - 1e-6), default=None)
                    if lo is None or hi is None or hi[0] - lo[0] < 1:
                        continue
                    f = (p - lo[0]) / (hi[0] - lo[0])
                    chord = U[lo[1] - 1] * (1 - f) + U[hi[1] - 1] * f
                    d = np.linalg.norm(U[n - 1] - chord); L = hi[0] - lo[0]; kind = "span"
                if L < 50:
                    continue
                defl.append(dict(member=m["name"], group=m["group"], combo=c["name"], kind=kind, d=float(d), L=float(L), limit=L / lim, ratio=float(d / (L / lim))))
    model.last_defl = defl
    worst_defl = {}
    for d in defl:
        k = d["member"]
        if k not in worst_defl or d["ratio"] > worst_defl[k]["ratio"]:
            worst_defl[k] = d
    return mem_res, worst_defl


# ---------------------------------------------------------------------------
# analysis driver
# ---------------------------------------------------------------------------
def build_loads(model, sizes, combos, rw):
    g = model.geo
    pv_u, pv_y = g["pv"]["u"], g["pv"]["y"]
    R, p = g["roof_rear_x"], math.radians(g["pitch_deg"])
    in_pv = lambda x, y: pv_u[0] <= (x - R) / math.cos(p) <= pv_u[1] and pv_y[0] <= y <= pv_y[1]
    base = {
        "steel": model.self_weight(sizes),
        "panel": model.area_load(lambda x, y: WL.v(WL.GRAVITY, "panel")),
        "services": model.area_load(lambda x, y: WL.v(WL.GRAVITY, "services")),
        "pv": model.area_load(lambda x, y: WL.v(WL.GRAVITY, "pv") if in_pv(x, y) else 0.0),
        "live": model.area_load(lambda x, y: WL.v(WL.GRAVITY, "live")),
    }
    wind = {}
    for case in WL.WIND_CASES:
        for down in (False, True):
            wind[(case, down)] = model.area_load(lambda x, y, c=case, d=down: rw.p_down(x, y, c, d), normal=True) + model.wall_load(rw, case)
    out = {}
    for c in combos:
        F = sum(base[k] * c["f"].get(k, 0.0) for k in base)
        if c["wind"]:
            case, fac, down = c["wind"]
            F = F + wind[(case, down)] * fac
        out[c["name"]] = F
    return out


def analyse(model, sizes, combos, rw, label):
    loads = build_loads(model, sizes, combos, rw)
    with cf.ThreadPoolExecutor(max_workers=min(6, os.cpu_count() or 2)) as ex:
        futs = {c["name"]: ex.submit(solve, model, sizes, loads[c["name"]], f"{label}_{c['name']}") for c in combos}
        results = {k: f.result() for k, f in futs.items()}
    spans = member_support_spans(model)
    mem_res, defl = check_all(model, sizes, results, spans, combos)
    return results, mem_res, defl, spans


def group_summary(model, sizes, mem_res, defl):
    out = {}
    for g in SS.GROUPS:
        ms = [n for n, r in mem_res.items() if r["group"] == g]
        if not ms:
            continue
        w = max(ms, key=lambda n: mem_res[n]["util"])
        dms = [d for d in defl.values() if d["group"] == g]
        wd = max(dms, key=lambda d: d["ratio"]) if dms else None
        out[g] = dict(section=sizes[g]["name"], kg_m=sizes[g]["kg_m"], util=mem_res[w]["util"], member=w, combo=mem_res[w]["combo"],
                      mode=mem_res[w]["mode"], defl=wd, local_ok=local_class_ok(g, sizes[g]),
                      ok=mem_res[w]["util"] <= 1.0 and (wd is None or wd["ratio"] <= 1.0) and local_class_ok(g, sizes[g]))
    return out


def resize_step(model, sizes, mem_res, defl, spans, results, combos, grow_only=False):
    """Fully-stressed redesign: lightest catalogue section per group that passes with the current forces."""
    new = dict(sizes)
    all_drift = model.last_defl
    for g, kind in SS.GROUPS.items():
        cands = SS.catalogue(kind)
        if kind == "box":
            cands = [c for c in cands if c["h"] <= MAX_DEPTH[g] and local_class_ok(g, c) and c["t"] >= MIN_T[g]
                     and (c["h"] == c["b"] if g in ("column", "grid4_column") else c["h"] >= c["b"])]
        else:
            cands = [c for c in cands if c["d"] >= MIN_ROD]
        if grow_only:
            cands = [c for c in cands if c["kg_m"] >= sizes[g]["kg_m"] - 1e-9]
        members = [m for m in model.members if m["group"] == g]
        cur = sizes[g]
        forces = []
        for m in members:
            for c in combos:
                if c["kind"] != "ULS":
                    continue
                res = results[c["name"]]
                if kind == "rod":
                    forces += [(None, max(res["rodN"][e["id"]], 0.0)) for e in model.elems if e["member"] == m["name"]]
                else:
                    kL = spans[m["name"]]["kL"]
                    forces += [(kL, f) for f in section_forces(model, m, res).values()]
        drifts = [d for d in all_drift if d["kind"] == "drift"]
        if g == "side_brace":
            dratio = max([d["rx"] for d in drifts] or [0.0])
        elif g == "wall_brace":
            dratio = max([d["ry"] for d in drifts if d["x"] < 300] or [0.0])
        elif g in ("column", "grid4_column"):
            dratio = max([d["ry"] for d in drifts if d["group"] == g and d["x"] > 300] or [0.0])
        elif kind == "box":
            dratio = max([d["ratio"] for d in defl.values() if d["group"] == g and d["kind"] != "drift"] or [0.0])
        else:
            dratio = 0.0
        drift = g in ("column", "grid4_column")
        pick = None
        for c in cands:
            if kind == "rod":
                ok = all(N / (c["A_net"] * F_D) <= UTIL_TARGET for _, N in forces) and dratio * cur["A"] / c["A"] <= UTIL_TARGET
            else:
                ok = all(util_beam(c, kL, *f)[0] <= UTIL_TARGET for kL, f in forces)
                Iref = min(cur["Iy"], cur["Iz"]) if drift else cur["Iy"]
                Ic = min(c["Iy"], c["Iz"]) if drift else c["Iy"]
                ok = ok and dratio * Iref / Ic <= UTIL_TARGET
            if ok:
                pick = c; break
        if pick is None:
            pick = max(cands, key=lambda c: c["kg_m"])
            pick = {**pick, "status": "FAILS screening even at the heaviest catalogue size - engineer must redesign"}
        new[g] = {**pick, "status": pick.get("status", "TRIAL - sized by screening check, TBC by structural engineer")}
    return new


def self_test():
    """Simply supported RHS under UDL through the same writer + solver: compare with 5qL^4/384EI."""
    L, q = 4000.0, 2.0
    s = SS.box_props(200, 100, 5)
    geo = dict(pitch_deg=0.0, members=[dict(name="T", group="rafter", pts=[[0, 0, 0], [L, 0, 0]])],
               supports=[dict(name="A", at=[0, 0, 0], on=""), dict(name="B", at=[L, 0, 0], on="")])
    m = Model(geo, {"rafter": s})
    F = np.zeros((len(m.xyz), 3))
    for e in m.elems:
        for n, f in zip(e["nodes"], (1 / 6, 2 / 3, 1 / 6)):
            F[n - 1, 2] -= q * e["L"] * f
    global BASE
    keep, BASE = BASE, "pinned"
    path = os.path.join(CCX_DIR, "selftest.inp")
    write_inp(path, m, {"rafter": s}, F)
    with open(path) as f:
        txt = f.read()
    assert "*BOUNDARY\nS1, 1, 3\nS2, 1, 3" in txt
    txt = txt.replace("*BOUNDARY\nS1, 1, 3\nS2, 1, 3", "*BOUNDARY\nS1, 1, 4\nS2, 2, 3")
    with open(path, "w") as f:
        f.write(txt)
    BASE = keep
    dat, sf = run_ccx(path)
    mid = int(np.argmin([abs(x - L / 2) + abs(y) + abs(z) for x, y, z in m.xyz])) + 1
    fem = -dat["U"][mid][2]
    hand = 5 * q * L ** 4 / (384 * E * s["Iy"])
    Mfem = abs(sf[mid][5]); Mhand = q * L ** 2 / 8
    return dict(defl_fem=fem, defl_hand=hand, defl_err=fem / hand - 1, M_fem=Mfem, M_hand=Mhand, M_err=Mfem / Mhand - 1)


# ---------------------------------------------------------------------------
# outputs
# ---------------------------------------------------------------------------
def save_fcstd(model, sizes, path):
    try:
        import FreeCAD as App
        import Part
        import ObjectsFem
    except ImportError:
        return "FreeCAD not available: .FCStd not written"
    doc = App.newDocument("RooftopFrame")
    readme = doc.addObject("App::TextDocument", "README")
    readme.Text = ("Rooftop steel frame - SCREENING MODEL ONLY, not a design or verification.\n"
                   "Wireline in the drawing frame (mm): X Grid 5 -> Grid 1, Y Grid A -> Grid B, Z = top of terrace slab.\n"
                   "Members lie on the rafter centre line (concentric idealisation). Column bases pinned.\n"
                   "The solved CalculiX decks are in analysis/ccx/ (written directly, not by FreeCAD's FEM writer).\n"
                   "Loads, combinations and results: analysis/frame_report.md.\n")
    groups = {}
    for g in SS.GROUPS:
        grp = doc.addObject("App::DocumentObjectGroup", g)
        groups[g] = grp
    analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
    mat = ObjectsFem.makeMaterialSolid(doc, "Steel")
    md = mat.Material; md["Name"] = "Steel fy235 (ASSUMED)"; md["YoungsModulus"] = f"{E} MPa"; md["PoissonRatio"] = str(NU); md["Density"] = "7850 kg/m^3"
    mat.Material = md; analysis.addObject(mat)
    objs_by_group = {g: [] for g in SS.GROUPS}
    for m in model.members:
        pts = [App.Vector(*p) for p in m["pts"]]
        edges = [Part.LineSegment(a, b).toShape() for a, b in zip(pts[:-1], pts[1:])]
        o = doc.addObject("Part::Feature", m["name"])
        o.Shape = Part.Wire(edges) if len(edges) > 1 else edges[0]
        o.addProperty("App::PropertyString", "Section", "Screening").Section = sizes[m["group"]]["name"]
        o.addProperty("App::PropertyString", "Status", "Screening").Status = sizes[m["group"]].get("status", "")
        groups[m["group"]].addObject(o)
        objs_by_group[m["group"]].append(o)
    for g, s in sizes.items():
        if g not in SS.GROUPS or not objs_by_group[g]:
            continue
        if s["kind"] == "box":
            bs = ObjectsFem.makeElementGeometry1D(doc, sectiontype="Box", name=f"Section_{g}")
            bs.BoxWidth, bs.BoxHeight = s["b"], s["h"]
            bs.BoxT1 = bs.BoxT2 = bs.BoxT3 = bs.BoxT4 = s["t"]
        else:
            bs = ObjectsFem.makeElementGeometry1D(doc, sectiontype="Circular", name=f"Section_{g}")
            bs.CircDiameter = s["d"]
        bs.References = [(o, tuple(f"Edge{i + 1}" for i in range(len(o.Shape.Edges)))) for o in objs_by_group[g]]
        analysis.addObject(bs)
    fix = ObjectsFem.makeConstraintDisplacement(doc, "PinnedBases")
    fix.References = [(doc.getObject(s["name"]), "Vertex1") for s in model.supports]
    for k in ("xFree", "yFree", "zFree"):
        if hasattr(fix, k):
            setattr(fix, k, False)
    analysis.addObject(fix)
    doc.recompute()
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    return None


def fmt(x, n=2):
    return f"{x:.{n}f}"


def write_report(model, sizes, rw, combos, results, mem_res, defl, summary, st, history, fc_note):
    g = model.geo
    today = datetime.date.today().isoformat()
    L = []
    A = L.append
    A("# Rooftop steel frame: typhoon screening check\n")
    A(f"Generated {today} by `scripts/frame_analysis.py` (FreeCAD {freecad_version()}, CalculiX). Do not edit by hand; re-run `scripts/build.sh analysis`.\n")
    A("> **Screening check, not a structural design.** It checks whether the *trial* member sizes are in a reasonable range for "
      "Da Nang typhoon wind and gravity, under the assumptions listed below. It does **not** verify the structure. Connections, "
      "base plates, anchors, the existing slab, beams and parapet, roof-sheet fixings and PV clamps are **not** checked. Every "
      "load value is ASSUMED until a licensed structural engineer confirms it. Nothing here may be used for construction.\n")
    ok_all = all(s["ok"] for s in summary.values())
    A(f"**Result: {'all member groups pass' if ok_all else 'SOME MEMBER GROUPS FAIL'} the screening criteria with the sizes below.**\n")
    A("## 1. Trial steel sizes\n")
    A("| Group | Section | kg/m | Max utilisation (ULS) | Governing | Worst deflection / limit | Local slenderness | Status |")
    A("|---|---|---|---|---|---|---|---|")
    mass = 0.0
    for e in model.elems:
        mass += sizes[e["group"]]["kg_m"] * e["L"] / 1000
    for grp, s in summary.items():
        d = s["defl"]
        dtxt = f"{fmt(d['ratio'])} ({d['kind']}, {d['member']}, {d['combo']}: {fmt(d['d'], 1)} mm vs {fmt(d['limit'], 1)} mm)" if d else "-"
        A(f"| {grp} | {s['section']} | {fmt(s['kg_m'], 1)} | {fmt(s['util'])} | {s['member']}, {s['combo']} ({s['mode']}) | {dtxt} | "
          f"{'ok' if s['local_ok'] else 'TOO SLENDER'} | {'pass' if s['ok'] else '**FAIL**'} |")
    A(f"\nSteel mass of the modelled members: about **{mass:.0f} kg**, plus {int((CONNECTION_ALLOWANCE - 1) * 100)} % for connections in the load (not in this figure).\n")
    if history:
        A("Resize history (fully-stressed iteration, target utilisation " + fmt(UTIL_TARGET) + "):\n")
        for i, h in enumerate(history):
            A(f"- pass {i + 1}: " + ", ".join(f"{k} {v}" for k, v in h.items()))
        A("")
    A("## 2. Column-base reactions (input for the anchor and existing-RC checks)\n")
    A("Forces at the top of each base plate, kN. Uplift = upward pull on the anchors. Factored values are the worst over all ULS combinations; "
      "characteristic values are the worst SLS wind uplift.\n")
    A("| Base | Stands on | Max uplift, ULS | Max compression, ULS | Max shear, ULS | Max uplift, characteristic |")
    A("|---|---|---|---|---|---|")
    reac = {}
    for s in model.supports:
        up = comp = sh = upk = (0.0, "-")
        for c in combos:
            R = results[c["name"]]["RF"][s["name"]] / 1000.0
            fz, fh = R[2], float(math.hypot(R[0], R[1]))   # RF_z > 0: the base pushes up (compression); < 0: the anchors hold the frame down
            if c["kind"] == "ULS":
                if -fz > up[0]: up = (-fz, c["name"])
                if fz > comp[0]: comp = (fz, c["name"])
                if fh > sh[0]: sh = (fh, c["name"])
            elif c["wind"] and -fz > upk[0]:
                upk = (-fz, c["name"])
        reac[s["name"]] = dict(on=s["on"], uplift_uls=up, compression_uls=comp, shear_uls=sh, uplift_char=upk)
        A(f"| {s['name']} | {s['on']} | {fmt(up[0], 1)} ({up[1]}) | {fmt(comp[0], 1)} ({comp[1]}) | {fmt(sh[0], 1)} ({sh[1]}) | {fmt(upk[0], 1)} ({upk[1]}) |")
    A("\nFirst-order results for pinned bases (no base moment). The front and Grid 4 columns carry the side-brace forces, so their uplift and compression "
      "are much larger than at the rear. Check the anchors' pull-out and the existing beams (Grid 4 beam especially) for these values.\n")
    A("## 3. Wind basis (TCVN 2737:2023)\n")
    A("| Item | Value | Source | Status |")
    A("|---|---|---|---|")
    for k, d in WL.WIND.items():
        A(f"| {k} | {d['value']} | {d['source']} | {d['status']} |")
    A(f"\nRoof height above ground h = {fmt(rw.h_m)} m (terrace +{g['terrace_level_mm'] / 1000:.3f} plus roof top), so k(ze) = {fmt(rw.k, 3)} "
      f"(formula 12, terrain {WL.v(WL.WIND, 'terrain')}). Characteristic pressure per unit coefficient: "
      f"W3s,10 x k x Gf = {fmt(rw.q, 3)} kPa; design (x gamma_f {WL.v(WL.WIND, 'gamma_f')}, x gamma_n {WL.v(WL.WIND, 'gamma_n')}) = "
      f"{fmt(rw.q * WL.v(WL.WIND, 'gamma_f') * WL.v(WL.WIND, 'gamma_n'), 3)} kPa.\n")
    A(f"External coefficients: Table F.3a/F.3b (mono-pitch), interpolated to {g['pitch_deg']} degrees:\n")
    for k, t in rw.ce.items():
        A(f"- {k}: " + ", ".join(f"{z} {fmt(c)}" for z, c in t.items()))
    A("\nPeak characteristic net pressures on the roof (negative = uplift), kPa:\n")
    for c, desc in WL.WIND_CASES.items():
        ps = [rw.p_down(x, y, c, False) for x in np.linspace(rw.x0, rw.x1, 80) for y in np.linspace(0, 5000, 80)]
        A(f"- {c} ({desc}): {fmt(min(ps))} to {fmt(max(ps))}")
    A("\nCoefficients are for the overall roof (TCVN gives a single set). Small areas such as sheet fixings and PV clamps see higher local peaks; size them to the manufacturers' wind tables.\n")
    A("## 4. Gravity loads and factors\n")
    A("| Load | kPa | Source | Status |")
    A("|---|---|---|---|")
    for k, d in WL.GRAVITY.items():
        A(f"| {k} | {d['value']} | {d['source']} | {d['status']} |")
    A(f"| steel self-weight | from sections x {CONNECTION_ALLOWANCE} | 78.5 kN/m3 (TCVN 2737:2023 Table A.1), +{int((CONNECTION_ALLOWANCE - 1) * 100)} % connections | ASSUMED |\n")
    A("| Factor | Value | Source |")
    A("|---|---|---|")
    for k, d in WL.FACTORS.items():
        val = d.get("value", f"max {d.get('max')} / min {d.get('min', '-')}")
        A(f"| {k} | {val} | {d['source']} |")
    A("\n## 5. Load combinations\n")
    for c in combos:
        w = f"; wind {c['wind'][0]} x {fmt(c['wind'][1])}{' (pressure / internal suction variant)' if c['wind'][2] else ''}" if c["wind"] else ""
        A(f"- **{c['name']}** ({c['kind']}): {c['desc']}. Factors: " + ", ".join(f"{k} {fmt(v)}" for k, v in c["f"].items()) + w)
    slack = sorted({e["member"] for c in combos for e in model.elems if e["id"] in results[c["name"]]["off"]})
    A(f"\nTension-only rods that went slack in at least one combination (removed and re-solved): {', '.join(slack) if slack else 'none'}.\n")
    A("## 6. Checks and criteria\n")
    A(f"- Steel: fy = {FY:.0f} MPa, gamma_M = {GAMMA_M}, f = {F_D:.0f} MPa (ASSUMED; confirm grade and code, e.g. TCVN 5575).")
    A(f"- Members: |N|/(chi A f) + |M_strong|/(W_strong f) + |M_weak|/(W_weak f) <= 1 (linear interaction, conservative), and shear V/(A_v f/sqrt3) <= 1. "
      f"Flexural buckling curve c (alpha {ALPHA_BUCKLING}); columns K = {K_COLUMN} (sway, pinned base); other members buckling length = largest span between their supports.")
    A("- Rods: tension only, net area 0.78 A (threaded), N/(A_net f) <= 1. A rod in compression is removed and the case re-solved, but never both "
      "diagonals of one X: when both are compressed (column shortening under gravity) the less compressed one stays in, standing in for brace pretension.")
    A(f"- Local slenderness of box walls: columns (b-3t)/t <= 42; beams flange <= 42 and web <= 124 (EN 1993-1-1 Table 5.2 class 3 limits used as a reference).")
    A(f"- Deflection (SLS): roof members L/{DEFL_GRAVITY} under gravity and L/{DEFL_WIND} under wind, measured from the chord between the member's supports; "
      "cantilevers with L = 2 x outreach, measured from the extended chord of the adjacent span "
      "(TCVN 2737:2023 Table G.1 gives L/120 to L/150 for visible roofs of 1-3 m span: the limits used here are stricter, ASSUMED). "
      f"Column drift hs/{DRIFT} (Table G.5, item 3, single-storey building with flexible wall connections).")
    if RESIZE or history:
        A(f"- Resize rules (ASSUMED practical limits): lightest catalogue section that keeps every check under {UTIL_TARGET}; columns square; beams no wider than deep; "
          "maximum depth " + ", ".join(f"{g} {d} mm" for g, d in MAX_DEPTH.items()) + "; minimum wall " + ", ".join(f"{g} {t} mm" for g, t in MIN_T.items()) +
          f" (coastal durability); rods at least M{MIN_ROD}. Sizes only grow after the third pass, so the iteration settles.")
    A("\n## 7. Model and idealisations\n")
    A(f"- Wireline built from `scripts/frame_geometry.json`, which `build_scene.py` writes from the same variables that place the Blender members "
      f"({len(model.members)} members, {len(model.xyz)} nodes, {len(model.elems)} member elements, {len(model.stubs)} bearing stubs).")
    A("- Members sit at their real levels: main beams under the rafters, purlins on top of the rafters (offsets from the member depths). "
      f"Each bearing is a short solid stub ({STUB_SIZE['rafter']} mm square under rafters, {STUB_SIZE['purlin']} mm under purlins, ASSUMED): stiff axially, "
      "nearly pinned in bending, like a bolted cleat. Column heads are rigid to the main beams.")
    A("- **Stability system (owner decision):** column bases pinned. Rear-to-front: X-rod bracing on sides A and B between the front columns and the Grid 4 columns, "
      "fed by the rafters and the roof-plane X-bracing (rear beam to front header). Side-to-side: X-rods between the rear columns, plus the front and Grid 4 "
      "column-to-beam frames. The roof bracing stays off the cantilevers.")
    A("- Beams: CalculiX B32R with box sections. Rods: T3D2. Linear elastic, first-order (no P-delta).")
    A("- Roof pressure is integrated over each purlin's tributary area and applied to the purlin nodes. Wall wind: the top half of each wall's load reaches roof level "
      "and is applied at the rafters near the walls.")
    A("- The roof does not bear on the stair-hall parapet (flashing only), and the walls do not brace the frame.")
    A("\n## 8. Not checked (engineer to do)\n")
    for t in ("Connections: column heads (moment connections to the main beams assumed), rafter and purlin bearings, brace end plates, gussets and turnbuckles.",
              "The steep side-brace bays (775 mm wide): the brace pull reaches the Grid 4 and front columns as large uplift and compression (section 2). The engineer may prefer another bracing layout.",
              "Base plates and anchors into the existing RC, including pull-out under the uplifts in section 2 and edge distance on the Grid 5, A/B and Grid 4 beams.",
              "The existing slab, beams, columns and parapet under the new point loads.",
              "Lateral-torsional and local buckling beyond the slenderness screen, web crippling at supports, and second-order effects.",
              "Roof-sheet fixings, PV rails, clamps and hooks, flashings and gutters under local peak pressures.",
              "Fatigue and loosening of fixings under repeated typhoon gusts, corrosion allowance in the coastal climate, fire.",
              "Construction-stage stability and erection."):
        A(f"- {t}")
    A("\n## 9. Solver checks\n")
    A(f"- Self-test (simply supported RHS 200x100x5, 4 m, 2 N/mm through the same writer and solver): deflection {fmt(st['defl_fem'])} mm vs "
      f"5qL^4/384EI = {fmt(st['defl_hand'])} mm ({st['defl_err']:+.1%}); midspan moment {st['M_fem'] / 1e6:.2f} vs {st['M_hand'] / 1e6:.2f} kNm ({st['M_err']:+.1%}).")
    A(f"- Equilibrium: applied loads equal the base reactions in every combination (worst error {max(r['eq_err'] for r in results.values()):.2e}).")
    A(f"- {fc_note or 'FreeCAD handover model: analysis/rooftop-frame.FCStd (members, sections, pinned bases). Solver decks: analysis/ccx/.'}")
    with open(os.path.join(OUT, "frame_report.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    return reac, mass


def freecad_version():
    try:
        import FreeCAD
        return ".".join(FreeCAD.Version()[:3])
    except Exception:
        return "?"


def main():
    shutil.rmtree(CCX_DIR, ignore_errors=True)
    os.makedirs(CCX_DIR)
    geo = json.load(open(os.path.join(ROOT, "scripts", "frame_geometry.json")))
    sizes = SS.load_sizes()
    combos = WL.combinations()
    st = self_test()
    if abs(st["defl_err"]) > 0.02 or abs(st["M_err"]) > 0.02:
        raise SystemExit(f"FRAME ANALYSIS FAILED: solver self-test out of tolerance {st}")
    rw = WL.RoofWind(geo)
    history = []
    if RESIZE:
        for it in range(8):
            model = Model(geo, sizes)
            results, mem_res, defl, spans = analyse(model, sizes, combos, rw, f"r{it}")
            new = resize_step(model, sizes, mem_res, defl, spans, results, combos, grow_only=it >= 3)
            history.append({g: new[g]["name"] for g in SS.GROUPS})
            changed = any(new[g]["name"] != sizes[g]["name"] for g in SS.GROUPS)
            sizes = new
            if not changed:
                break
        SS.save_sizes(sizes, f"Trial sizes from the screening check ({datetime.date.today().isoformat()}, scripts/frame_analysis.py --resize). "
                             "Not a design: TBC by structural engineer.")
        sizes = SS.load_sizes()
    model = Model(geo, sizes)
    results, mem_res, defl, spans = analyse(model, sizes, combos, rw, "final")
    for d in os.listdir(CCX_DIR):
        full = os.path.join(CCX_DIR, d)
        if os.path.isdir(full):
            if d.startswith("final_"):
                shutil.copy(os.path.join(full, d + ".inp"), CCX_DIR)
            shutil.rmtree(full)
        elif not d.startswith("final_"):
            os.remove(full)
    summary = group_summary(model, sizes, mem_res, defl)
    try:
        fc_note = save_fcstd(model, sizes, os.path.join(OUT, "rooftop-frame.FCStd"))
    except Exception as ex:
        fc_note = f"FreeCAD handover model NOT written: {ex!r}"
        print("WARNING", fc_note)
    reac, mass = write_report(model, sizes, rw, combos, results, mem_res, defl, summary, st, history, fc_note)
    out = dict(note="Screening check only - not a structural design. See analysis/frame_report.md.",
               date=datetime.date.today().isoformat(), resized=RESIZE, steel_mass_kg=round(mass),
               groups={g: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k != "defl"} | {"defl_ratio": round(s["defl"]["ratio"], 3) if s["defl"] else None}
                       for g, s in summary.items()},
               reactions_kN={n: {k: (round(v[0], 2), v[1]) if isinstance(v, tuple) else v for k, v in r.items()} for n, r in reac.items()},
               wind=dict(h_m=round(rw.h_m, 2), k_ze=round(rw.k, 3), q_char_kPa=round(rw.q, 3)),
               self_test={k: round(v, 4) for k, v in st.items()})
    with open(os.path.join(OUT, "frame_results.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    for g, s in summary.items():
        print(f"GROUP {g:13s} {s['section']:16s} util {s['util']:.2f} defl {s['defl']['ratio'] if s['defl'] else 0:.2f} {'ok' if s['ok'] else 'FAIL'}")
    print("ANALYSED OK" + (" (resized)" if RESIZE else ""))


try:
    main()
except SystemExit:
    raise
except Exception:
    import traceback
    traceback.print_exc()
    print("FRAME ANALYSIS FAILED")
    sys.exit(1)
