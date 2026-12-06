"""Builds blend/rooftop-office.blend from parameters.

Run:  Blender -b --factory-startup -P scripts/build_scene.py -- <project_dir>

All geometry is authored in millimetres in the drawing frame
(X: Grid 5 -> Grid 1, Y: Grid A -> Grid B, Z up, origin = Grid 5 / Grid A,
Z=0 = top of existing terrace slab) and parented to SITE_Root, which rotates
the drawing frame so that world +Y is true North.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler

PROJ = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.getcwd()
MM = 0.001

# --------------------------------------------------------------------------
# PARAMETERS (edit here and re-run)
# --------------------------------------------------------------------------
P = dict(
    building_axis_bearing=15.0,     # rear->front axis (drawing +X), deg clockwise from true N
    lat=16.0544, lon=108.2022, tz=7.0,
    sun_datetime=(2026, 3, 20, 15, 30),
    ref_px_per_mm=0.09092, ref_px_grid5=286.0, ref_py_gridA=764.5,

    # detailed scheme = Option B
    wall_t=150, partition_t=150,
    roof_pitch=10.0,                # mono-pitch, falls toward the rear (Grid 5)
    floor_lift=230,                 # raised floor: deck top +250 above terrace, open void below for rainwater
    eave_top=round(2950 + 230 - 600 * math.tan(math.radians(10.0))),    # top of rafters at the rear eave (x=-600); heights over the building unchanged
    rafter_d=None, purlin_d=None, roof_panel_t=80,   # rafter/purlin depths come from scripts/steel_sizes.json
    roof_rear_x=-600, roof_front_overhang=75,    # short overhang over the 1150 light well: less typhoon uplift, still fits 4 PV rows
    roof_front_x=4700,              # roof runs on to the stair-hall parapet (None = building face + overhang)

    pv_long=1722, pv_short=1134, pv_t=35, pv_wp=410,
    pv_orientation="landscape", pv_cols=2, pv_rows=4, pv_gap=20,
    pv_edge_clear=300, pv_aisle=600,
    pv_array_azimuth=195.0,          # mono-pitch: follows roof (rear faces 195 deg)
    flat_pv_azimuth=180.0, flat_pv_tilt=10.0, flat_pv_count=4,
    flat_deck_top=3700 + 230,
)

sys.path.insert(0, os.path.join(PROJ, "scripts"))
import steel_sections
STEEL = steel_sections.load_sizes()   # TRIAL sizes from the screening check (scripts/steel_sizes.json)
P["rafter_d"] = STEEL["rafter"]["h"]; P["purlin_d"] = STEEL["purlin"]["h"]

# Layout options (outer faces of the building, mm). Battery room box = partition
# centre lines (bx0, by0) to the front/B exterior walls.
OPTIONS = {
    "A": dict(title="Option A - Office-first", X1=4250, Y1=3900, bx0=2750, by0=2400,
              office_door=(850, 1750), batt_door=(2750, 3550),
              win_rear=[(500, 1900)], win_A=[(700, 1400)],
              desk_x=2200, shelf=("Bwall", 400, 1600), armchair=(1700, 2600, 2800, 3400),
              cabinet_rear=(2050, 2850),
              gen=None,
              condenser=("strip", 1200, 2000)),
    "B": dict(title="Option B - Balanced", X1=3550, Y1=4975, bx0=1550, by0=2850,
              office_door=(1650, 2550), batt_door=(3500, 4300),
              win_rear=[(600, 2100)], win_A=[(600, 1300)],
              desk_x=1750, shelf=("partition_x", 3100, 4300), armchair=(300, 1000, 3400, 4100),
              cabinet_rear=(2250, 2700),
              gen=dict(pad=(3650, 150, 4200, 1150), unit=(3675, 200, 4175, 1100), h=650),
              condenser=("front_high", 1700, 2500)),
    "C": dict(title="Option C - Technical-first (rev. keeps rear drains clear)", X0=650, X1=3550, Y0=0, Y1=5000, bx0=725, by0=3250,
              batt_full_length=True, eq_layout="linear",
              office_door=(1800, 2700), batt_door=(3575, 4575),
              win_rear=[(600, 1800)], win_A=[(1000, 1700)],
              desk_x=1800, shelf=("rear", 2000, 3000), armchair=None,
              cabinet_rear=(700, 1500),
              gen=dict(pad=(3650, 150, 4200, 1150), unit=(3675, 200, 4175, 1100), h=650),
              condenser=("rear", 2090, 2890)),
}
DETAIL_OPTION = "C"
INCLUDE_GENERATOR = False   # generator provision removed for now; set True to restore pads/enclosures
X0 = Y0 = 25   # exterior wall outer faces sit over the perimeter beams

# Existing door + drainage read from mat-bang-tang-tum-kien-truc.png / mat-bang-thoat-nuoc-san-thuong.png (approx +/-50 mm)
EX_DOOR = dict(y0=630, y1=1430, h=2200)              # door in Grid 4' wall, hinge at A end, opens onto terrace
EX_WALL_OPENING = (3010, 3850)
# stair hall (tum) from the long section: terrace +7.480, tum roof slab top +11.100, parapet top +12.200 (heights above terrace)
TUM = dict(slab_top=3620, slab_t=100, beam_d=300, slab_edge_x=4750, parapet_t=100, parapet_top=4720)                       # opening shown in Kho wall facing terrace (type TBC)
FLOOR_DRAINS = [("FloorDrain_5B_TNM_D60", 300, 4680, "TNM D60"), ("FloorDrain_5A_TNM_D90", 300, 330, "TNM D90 + TH D42 x2")]
OVERFLOWS = [("Overflow_D27_B", 4520), ("Overflow_D27_A", 570)]
STACK_4pA = [("Stack_4pA_TNM_D90", 4970, 240, 90), ("Stack_4pA_TH_D42_1", 5060, 330, 42), ("Stack_4pA_TH_D42_2", 5060, 150, 42)]
PIPE_RUNS = [("PipeRun_TNM_D60_2pct", 655, 60), ("PipeRun_TH_D42", 370, 42)]   # along Grid A from x~300 to ~4970, in floor 2 (well below this slab)
VENTS_5A = [("Vent_5A_TH_D42_1", 440, 55), ("Vent_5A_TH_D42_2", 560, 55)]         # inside the Grid A parapet, terminals +500 (confirmed)
VENT_H = 500
PARAPET = dict(t=110, h=900)   # brick parapet with RC edges: height confirmed, thickness ASSUMED

GRID_X = {"5": 0, "4": 4250, "4'": 5150, "3": 6650, "2": 9200, "1'": 12300, "1": 14350}
EDGE_X = 15750
GRID_Y = {"A": 0, "B": 5000}

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Rooftop_Main"
us = scene.unit_settings
us.system = 'METRIC'; us.scale_length = 1.0; us.length_unit = 'MILLIMETERS'

COLS = {}
def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent.children if parent else scene.collection.children).link(c)
    COLS[name] = c
    return c

MATS = {}
def mat(name, col, rough=0.5, metal=0.0, alpha=1.0, emit=0.0, transm=0.0, vp=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if transm:
        for k in ("Transmission Weight", "Transmission"):
            if k in b.inputs: b.inputs[k].default_value = transm
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try: setattr(m, attr, val)
            except Exception: pass
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in b.inputs: b.inputs[k].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = emit
    v = vp if vp else col
    m.diffuse_color = (*v, alpha if alpha < 1 else 1)
    m.roughness = rough; m.metallic = metal
    MATS[name] = m
    return m

def link(obj, c, parent="SITE", m=None, props=None):
    c.objects.link(obj)
    if parent == "SITE": obj.parent = SITE
    elif parent is not None: obj.parent = parent
    if m is not None:
        if obj.data is not None and hasattr(obj.data, "materials"):
            obj.data.materials.append(m)
    for k, v in (props or {}).items(): obj[k] = v
    return obj

HEX_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

def hexa_mesh(name, hexas):
    """hexas: list of 8-vertex lists (mm), bottom ccw then top ccw."""
    verts, faces = [], []
    for h in hexas:
        o = len(verts)
        verts += [Vector(v) * MM for v in h]
        faces += [tuple(o + i for i in f) for f in HEX_F]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    return me

def bx(x0, y0, z0, x1, y1, z1):
    return [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]

def box(name, c, x0, y0, z0, x1, y1, z1, m=None, parent="SITE", props=None):
    return link(bpy.data.objects.new(name, hexa_mesh(name, [bx(x0, y0, z0, x1, y1, z1)])), c, parent, m, props)

def multibox(name, c, boxes, m=None, parent="SITE", props=None):
    return link(bpy.data.objects.new(name, hexa_mesh(name, [bx(*b) for b in boxes])), c, parent, m, props)

def rod(name, c, p, q, w, h=None, m=None, parent="SITE", props=None):
    p, q = Vector(p), Vector(q); h = h or w
    L = (q - p).length
    me = hexa_mesh(name, [bx(-w / 2, -h / 2, 0, w / 2, h / 2, L)])
    o = link(bpy.data.objects.new(name, me), c, parent, m, props)
    o.location = p * MM
    o.rotation_euler = (q - p).to_track_quat('Z', 'Y').to_euler()
    return o

def polyline(name, c, pts, radius, m, props=None, parent="SITE"):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0] * MM, p[1] * MM, p[2] * MM, 1)
    cu.bevel_depth = radius * MM; cu.bevel_resolution = 2
    return link(bpy.data.objects.new(name, cu), c, parent, m, props)

def text(name, c, s, x, y, z, size=170, m=None, rot=0.0, parent="SITE", align="CENTER"):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s
    cu.size = size * MM; cu.align_x = align; cu.align_y = 'CENTER'
    o = link(bpy.data.objects.new(name, cu), c, parent, m or MATS["Label_Black"])
    o.location = (x * MM, y * MM, z * MM); o.rotation_euler = (0, 0, math.radians(rot))
    return o

def strip_arc(name, c, cx, cy, r, a0, a1, z, w=15, m=None, n=16, parent="SITE"):
    hexas = []
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n); t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        pts = []
        for t in (t0, t1):
            pts.append(((r - w / 2) * math.cos(t) + cx, (r - w / 2) * math.sin(t) + cy))
            pts.append(((r + w / 2) * math.cos(t) + cx, (r + w / 2) * math.sin(t) + cy))
        (i0, o0, i1, o1) = pts
        b = [(*i0, z), (*o0, z), (*o1, z), (*i1, z)]
        hexas.append(b + [(v[0], v[1], z + 4) for v in b])
    return link(bpy.data.objects.new(name, hexa_mesh(name, hexas)), c, parent, m or MATS["Label_Black"])

def arrow(name, c, x0, y0, x1, y1, z, w=60, m=None, parent="SITE"):
    d = Vector((x1 - x0, y1 - y0)); L = d.length; d.normalize(); n = Vector((-d.y, d.x))
    hl = min(250, L * 0.4)
    a = Vector((x0, y0)); b = Vector((x1, y1)) - d * hl
    q = [a + n * w / 2, b + n * w / 2, b - n * w / 2, a - n * w / 2]
    shaft = [(v.x, v.y, z) for v in (q[3], q[2], q[1], q[0])]
    tip = Vector((x1, y1)); h1 = b + n * w * 2; h2 = b - n * w * 2
    head = [(h2.x, h2.y, z), (tip.x, tip.y, z), (tip.x, tip.y, z), (h1.x, h1.y, z)]
    hexas = [shaft + [(v[0], v[1], z + 5) for v in shaft], head + [(v[0], v[1], z + 5) for v in head]]
    return link(bpy.data.objects.new(name, hexa_mesh(name, hexas)), c, parent, m or MATS["Label_Black"])

def dim(name, c, a, b, fixed, z, axis="x", txt=None, size=120, m=None, tick=50):
    """Dimension line between a and b along axis at coordinate `fixed`."""
    m = m or MATS["Dim_Line"]
    if axis == "x":
        boxes = [(a, fixed - 6, z, b, fixed + 6, z + 3), (a - 6, fixed - tick, z, a + 6, fixed + tick, z + 3),
                 (b - 6, fixed - tick, z, b + 6, fixed + tick, z + 3)]
        tx, ty, rot = (a + b) / 2, fixed + size * 0.9, 0
    else:
        boxes = [(fixed - 6, a, z, fixed + 6, b, z + 3), (fixed - tick, a - 6, z, fixed + tick, a + 6, z + 3),
                 (fixed - tick, b - 6, z, fixed + tick, b + 6, z + 3)]
        tx, ty, rot = fixed - size * 0.9, (a + b) / 2, 90
    multibox(name, c, boxes, m)
    text(name + "_txt", c, txt or f"{abs(b - a):.0f}", tx, ty, z, size, m, rot)

# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
mat("Existing_Concrete_Slab", (0.62, 0.62, 0.60), 0.85, vp=(0.72, 0.72, 0.70))
mat("Existing_Concrete_Beam", (0.55, 0.53, 0.50), 0.85, vp=(0.50, 0.48, 0.46))
mat("Existing_Concrete_Column", (0.42, 0.41, 0.40), 0.85, vp=(0.30, 0.30, 0.32))
mat("Existing_Grid_Line", (0.75, 0.10, 0.10), 0.6)
mat("Existing_Marker", (0.85, 0.25, 0.10), 0.6)
mat("Terrace_Highlight", (1.0, 0.80, 0.25), 0.6)
mat("Steel_Charcoal_Coated", (0.035, 0.038, 0.042), 0.35, 0.6, vp=(0.12, 0.12, 0.13))
mat("Cement_Board_Light", (0.80, 0.77, 0.71), 0.75, vp=(0.22, 0.22, 0.24))
mat("Battery_FireWall_Concept_TBC", (0.62, 0.48, 0.44), 0.8, vp=(0.55, 0.18, 0.14))
mat("Battery_FireDoor_Concept_TBC", (0.36, 0.14, 0.12), 0.45, 0.2, vp=(0.55, 0.15, 0.12))
mat("Insulated_Metal_Roof", (0.70, 0.72, 0.73), 0.35, 0.6)
mat("Aluminium", (0.80, 0.81, 0.83), 0.3, 1.0)
mat("Aluminium_Dark_Frame", (0.08, 0.085, 0.09), 0.35, 0.8)
mat("Glass_Tempered", (0.80, 0.88, 0.90), 0.02, 0.0, alpha=0.25, transm=1.0, vp=(0.55, 0.75, 0.85))
mat("Wood_Oak", (0.55, 0.38, 0.22), 0.55, vp=(0.72, 0.56, 0.38))
mat("Floor_Office_Vinyl_Oak", (0.62, 0.48, 0.34), 0.55, vp=(0.93, 0.88, 0.80))
mat("Floor_Battery_Epoxy", (0.46, 0.48, 0.50), 0.4, vp=(0.82, 0.82, 0.84))
mat("Furniture_White", (0.86, 0.86, 0.84), 0.5, vp=(0.80, 0.78, 0.74))
mat("Fabric_Charcoal", (0.06, 0.06, 0.07), 0.9, vp=(0.25, 0.25, 0.28))
mat("Screen_Black", (0.01, 0.01, 0.012), 0.15, vp=(0.1, 0.1, 0.1))
mat("Equip_Battery_Cabinet", (0.82, 0.83, 0.84), 0.4, vp=(0.20, 0.55, 0.30))
mat("Equip_Inverter", (0.88, 0.88, 0.86), 0.4, vp=(0.25, 0.45, 0.75))
mat("Equip_Panel_Grey", (0.55, 0.57, 0.60), 0.5, vp=(0.45, 0.47, 0.55))
mat("Equip_Accent_Dark", (0.05, 0.05, 0.06), 0.4)
mat("Equip_LED_Green", (0.1, 0.9, 0.3), 0.3, emit=3.0)
mat("Generator_Enclosure", (0.22, 0.30, 0.24), 0.5, 0.3, vp=(0.25, 0.42, 0.28))
mat("Concrete_Pad", (0.70, 0.69, 0.66), 0.9, vp=(0.65, 0.64, 0.60))
mat("PV_Cell", (0.015, 0.02, 0.045), 0.12, 0.2, vp=(0.08, 0.10, 0.25))
mat("Cable_DC_Orange", (0.9, 0.35, 0.05), 0.5, emit=0.3)
mat("Cable_AC_Grey", (0.35, 0.35, 0.38), 0.5)
mat("Cable_Earth_GreenYellow", (0.4, 0.75, 0.1), 0.5)
mat("Cable_Data_Blue", (0.1, 0.35, 0.9), 0.5, emit=0.3)
mat("Label_Black", (0.02, 0.02, 0.02), 0.8)
mat("Label_Red", (0.75, 0.05, 0.05), 0.8)
mat("Dim_Line", (0.05, 0.05, 0.05), 0.8)
mat("Zone_Circulation", (0.55, 0.85, 0.60), 0.9, vp=(0.72, 0.92, 0.74))
mat("Zone_Maintenance", (1.0, 0.70, 0.40), 0.9, vp=(1.0, 0.82, 0.58))
mat("Zone_Conflict", (1.0, 0.35, 0.35), 0.9, vp=(1.0, 0.55, 0.55))
mat("Zone_PV_Access", (0.55, 0.75, 1.0), 0.9, vp=(0.65, 0.82, 1.0))
mat("Luminaire", (0.95, 0.95, 0.92), 0.3, emit=4.0)
mat("Compass", (0.10, 0.10, 0.12), 0.6)
mat("Compass_North", (0.80, 0.05, 0.05), 0.6)
mat("Reference_Image", (1, 1, 1), 1.0)
mat("Existing_Wall", (0.70, 0.69, 0.67), 0.85, vp=(0.45, 0.45, 0.47))
mat("Existing_Drain", (0.08, 0.08, 0.09), 0.5, 0.5, vp=(0.15, 0.15, 0.18))
mat("Existing_Pipe", (0.85, 0.85, 0.80), 0.5, vp=(0.20, 0.50, 0.90))

# PV cell texture: thin grid lines over dark blue cells
def pv_material():
    m = MATS["PV_Cell"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); bt = nt.nodes.new("ShaderNodeTexBrick")
    bt.inputs["Scale"].default_value = 10.0; bt.inputs["Mortar Size"].default_value = 0.01
    bt.inputs["Color1"].default_value = (0.015, 0.025, 0.06, 1); bt.inputs["Color2"].default_value = (0.02, 0.03, 0.07, 1)
    bt.inputs["Mortar"].default_value = (0.45, 0.47, 0.5, 1); bt.offset = 0.0; bt.squash = 1.0
    nt.links.new(tc.outputs["Object"], bt.inputs["Vector"]); nt.links.new(bt.outputs["Color"], b.inputs["Base Color"])
pv_material()

# --------------------------------------------------------------------------
# collections
# --------------------------------------------------------------------------
for n in ["Existing_Reference", "Existing_Grid", "Existing_Slab", "Existing_Beams", "Existing_Columns", "Existing_Walls", "Existing_Drainage",
          "New_Steel_Frame", "New_Walls", "Office", "Battery_Room", "Solar_PV", "Roof", "Generator_Area",
          "Electrical", "Furniture", "Lighting", "Cameras", "Dimensions_Labels", "Layout_Options"]:
    coll(n)
coll("Steel_Roof_Members", COLS["New_Steel_Frame"])
coll("Roof_MonoPitch", COLS["Roof"]); coll("Roof_Flat_Alt", COLS["Roof"])
coll("PV_MonoPitch", COLS["Solar_PV"]); coll("PV_FlatRoof_South_Alt", COLS["Solar_PV"])
coll("Zones_Detail", COLS["Dimensions_Labels"]); coll("Compass_Overlay", COLS["Dimensions_Labels"])
coll("Existing_Labels", COLS["Dimensions_Labels"])
for k in OPTIONS:
    c = coll(f"Option_{k}", COLS["Layout_Options"]); coll(f"Option_{k}_Labels", c)

# --------------------------------------------------------------------------
# geographic orientation
# --------------------------------------------------------------------------
SITE = bpy.data.objects.new("SITE_Root", None)
scene.collection.objects.link(SITE)
SITE.empty_display_size = 2.0
local_rot = 90.0 - P["building_axis_bearing"]          # drawing +X -> bearing 15 deg
SITE.rotation_euler = (0, 0, math.radians(local_rot))
SITE["building_axis_bearing_deg"] = P["building_axis_bearing"]
SITE["note"] = "Drawing +X (rear->front, Grid 5->1) = bearing 015. World +Y = true North. Edit rotation via building_axis_bearing in build_scene.py"
scene["latitude"] = P["lat"]; scene["longitude"] = P["lon"]; scene["utc_offset"] = P["tz"]

def bearing_of_local(angle_deg):
    """Local math angle (deg, CCW from drawing +X) -> compass bearing."""
    return (P["building_axis_bearing"] - angle_deg) % 360

def local_angle_of_bearing(b):
    return P["building_axis_bearing"] - b

# --------------------------------------------------------------------------
# STAGE 1 - existing structure
# --------------------------------------------------------------------------
s = P["ref_px_per_mm"]
ref_path = os.path.join(PROJ, "references", "mat-bang-dam-tang-3.png")
img = bpy.data.images.load(ref_path); img.name = "REF_mat-bang-dam-tang-3"
W, H = img.size
cx = (W / 2 - P["ref_px_grid5"]) / s; cy = (P["ref_py_gridA"] - H / 2) / s
ref_empty = bpy.data.objects.new("REF_Drawing_Empty", None)
ref_empty.empty_display_type = 'IMAGE'; ref_empty.data = img
ref_empty.empty_display_size = W / s * MM
ref_empty.location = (cx * MM, cy * MM, -0.6)
link(ref_empty, COLS["Existing_Reference"])
rm = MATS["Reference_Image"]; nt = rm.node_tree
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(ti.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
pme = bpy.data.meshes.new("REF_Drawing_Plane")
hw, hh = W / s / 2 * MM, H / s / 2 * MM
pme.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)])
pme.uv_layers.new(); uv = pme.uv_layers[0].data
for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv[i].uv = c
ref_plane = link(bpy.data.objects.new("REF_Drawing_Plane", pme), COLS["Existing_Reference"], "SITE", rm,
                 {"px_per_mm": s, "note": "Scaled so grid lines coincide with the reconstructed grid"})
ref_plane.location = (cx * MM, cy * MM, -0.6)
ref_plane.hide_render = True

# grid
gc = COLS["Existing_Grid"]; gm = MATS["Existing_Grid_Line"]
def bubble(name, x, y, label):
    strip_arc(name + "_ring", gc, x, y, 300, 0, 360, 8, 25, gm, 32)
    text(name + "_txt", gc, label, x, y, 12, 300, gm)
for g, x in list(GRID_X.items()) + [("edge", EDGE_X)]:
    nm = "Grid_" + g.replace("'", "p")
    box(nm, gc, x - 8, -1500, 4, x + 8, 6500, 8, gm, props={"grid_x_mm": x})
    if g != "edge":
        bubble(nm + "_bubble_A", x, -1800, g); bubble(nm + "_bubble_B", x, 6800, g)
for g, y in GRID_Y.items():
    box("Grid_" + g, gc, -1500, y - 8, 4, EDGE_X + 1500, y + 8, 8, gm, props={"grid_y_mm": y})
    bubble("Grid_" + g + "_bubble_L", -1800, y, g); bubble("Grid_" + g + "_bubble_R", EDGE_X + 1800, y, g)
# grid dimension strings
xs = sorted(list(GRID_X.values()) + [EDGE_X])
for a, b in zip(xs, xs[1:]):
    dim(f"Dim_Grid_{a}_{b}", gc, a, b, -900, 10, "x", size=200)
dim("Dim_Grid_Overall", gc, 0, EDGE_X, -1200 - 300, 10, "x", f"15750 overall", 200)
dim("Dim_Grid_A_B", gc, 0, 5000, -900, 10, "y", size=200)
dim("Dim_Grid_1700", gc, 0, 1700, EDGE_X + 900, 10, "y", "1700 (approx)", 180)
dim("Dim_Grid_3300", gc, 1700, 5000, EDGE_X + 900, 10, "y", "3300 (approx)", 180)

# columns (sizes scaled from drawing symbols: APPROXIMATE)
cc = COLS["Existing_Columns"]; cm = MATS["Existing_Concrete_Column"]
COLUMNS = [
    ("Col_5A", 0, 290, 0, 200, "crossed box"), ("Col_5B", 0, 290, 4800, 5000, "crossed box"),
    ("Col_4A", 4150, 4450, 0, 200, "crossed box"), ("Col_4B", 4150, 4450, 4800, 5000, "crossed box"),
    ("Col_3A", 6350, 6650, 0, 200, "solid"), ("Col_3B", 6350, 6650, 4800, 5000, "solid"),
    ("Col_2A", 9200, 9600, 0, 200, "solid"), ("Col_2B", 9200, 9600, 4800, 5000, "solid"),
    ("Col_1A", 13950, 14350, 0, 200, "solid"), ("Col_1B", 13950, 14350, 4800, 5000, "solid"),
    ("Col_EdgeB", 15550, 15750, 4800, 5000, "crossed box"), ("Col_Edge_y1700", 15550, 15750, 1700, 1900, "crossed box"),
]
for n, x0_, x1_, y0_, y1_, sym in COLUMNS:
    box(n, cc, x0_, y0_, -1500, x1_, y1_, 0, cm, props={
        "size_mm": f"{x1_ - x0_}x{y1_ - y0_}", "APPROXIMATE": "size/position scaled from drawing symbol; not dimensioned",
        "drawing_symbol": sym, "height_note": "stub only - storey height unknown"})

# beams: name, label, b, h, x0, x1, y0, y1, note
bc = COLS["Existing_Beams"]; bm = MATS["Existing_Concrete_Beam"]
BEAMS = [
    ("Beam_B_5-4", "-", 200, 350, 0, 4250, 4800, 5000, "label 200X350"),
    ("Beam_B_4-4p", "-", 200, 350, 4250, 5150, 4800, 5000, "APPROX: section not labelled, assumed as adjacent"),
    ("Beam_B_4p-3", "-", 200, 400, 5150, 6650, 4800, 5000, "label 200X400"),
    ("Beam_B_3-2_D6T3", "D6T3", 200, 400, 6650, 9200, 4800, 5000, "label 200X350~400 (variable); modelled at 400"),
    ("Beam_B_2-1p", "-", 200, 400, 9200, 12300, 4800, 5000, "label 200X400"),
    ("Beam_B_1p-1", "-", 200, 400, 12300, 14350, 4800, 5000, "label 200X400"),
    ("Beam_B_1-edge", "-", 200, 400, 14350, 15750, 4800, 5000, "label 200X400"),
    ("Beam_A_5-4", "-", 200, 350, 0, 4250, 0, 200, "label 200X350"),
    ("Beam_A_4-4p", "-", 200, 350, 4250, 5150, 0, 200, "APPROX: section not labelled, assumed as adjacent"),
    ("Beam_A_4p-3", "-", 200, 400, 5150, 6650, 0, 200, "label 200X400"),
    ("Beam_A_3-2", "-", 200, 400, 6650, 9200, 0, 200, "label 200X400"),
    ("Beam_A_2-1p_D9T3", "D9T3", 200, 400, 9200, 12300, 0, 200,
     "AMBIGUOUS: D9T3 tag says 200X350~400, dimension below says 200X400; modelled at 400"),
    ("Beam_A_1p-1", "-", 200, 400, 12300, 14350, 0, 200, "label 200X400"),
    ("Beam_A_1-edge", "-", 200, 400, 14350, 15750, 0, 200, "label 200X400"),
    ("Beam_G5_D1T3", "D1T3", 200, 350, 0, 200, 0, 5000, "label 200X350"),
    ("Beam_G4_D1T3", "D1T3", 200, 350, 4150, 4350, 0, 5000, "label 200X350"),
    ("Beam_G4p_D2T3", "D2T3", 200, 400, 5150, 5350, 0, 5000, "label 200X400"),
    ("Beam_G3_D3T3", "D3T3", 200, 400, 6450, 6650, 0, 5000, "label 200X400"),
    ("Beam_G2_D3T3", "D3T3", 200, 400, 9200, 9400, 0, 5000, "label 200X400"),
    ("Beam_G1p_D2T3", "D2T3", 200, 400, 12100, 12300, 0, 5000, "label 200X400"),
    ("Beam_G1_D1AT3", "D1AT3", 200, 350, 14150, 14350, 0, 5000, "label 200X350"),
    ("Beam_Edge_D4T3", "D4T3", 200, 350, 15550, 15750, 1700, 5000, "label 200X350"),
    ("Beam_D5T3", "D5T3", 200, 350, 15060, 15260, 0, 1700, "APPROX position scaled from drawing"),
    ("Beam_D10T3", "D10T3", 200, 350, 14350, 15750, 1700, 1900, "APPROX position scaled from drawing"),
    ("Beam_D7T3", "D7T3", 200, 400, 6650, 9200, 1958, 2158, "APPROX y scaled from drawing (~1960-2160)"),
    ("Beam_D8T3", "D8T3", 100, 400, 6650, 9200, 700, 800, "APPROX y scaled from drawing (~700-810)"),
]
for n, lab, b, h, x0_, x1_, y0_, y1_, note in BEAMS:
    box(n, bc, x0_, y0_, -h, x1_, y1_, 0, bm, props={
        "beam_tag": lab, "section_bxh_mm": f"{b}x{h}", "source_note": note,
        "note": "Beam tag is an identification label only - no reinforcement/strength implied"})

# slabs (hatched regions). Thickness is a VISUAL PLACEHOLDER (not given).
sc = COLS["Existing_Slab"]; sm = MATS["Existing_Concrete_Slab"]
slab_props = {"thickness_mm": "100 PLACEHOLDER - not on drawing", "capacity": "UNKNOWN - requires structural verification"}
box("Existing_Slab_Terrace_Bay_5-4", sc, 0, 0, -100, 4250, 5000, 0, sm,
    props={**slab_props, "area_m2": 21.25, "note": "Design bay 4250 x 5000"})
box("Existing_Slab_Strip_4-4p", sc, 4250, 0, -100, 5150, 5000, 0, sm,
    props={**slab_props, "note": "Hatched strip between Grid 4 and 4' - existing access/maintenance zone"})
multibox("Existing_Slab_Front_1p-edge", sc, [(12300, 1700, -100, 15750, 5000, 0), (12300, 0, -100, 15260, 1700, 0)], sm,
         props={**slab_props, "APPROXIMATE": "lower-right outline scaled from drawing"})
# markers for crossed-box symbols / openings
ml = COLS["Existing_Labels"]; mk = MATS["Existing_Marker"]
for n, x0_, y0_, x1_, y1_ in [("Marker_Penetration_4p_A", 4800, 220, 5060, 420), ("Marker_Penetration_1p_A", 12320, 220, 12580, 420)]:
    multibox(n, ml, [(x0_, y0_, 2, x1_, y0_ + 20, 22), (x0_, y1_ - 20, 2, x1_, y1_, 22), (x0_, y0_, 2, x0_ + 20, y1_, 22), (x1_ - 20, y0_, 2, x1_, y1_, 22)], mk,
             props={"note": "Small crossed square on drawing - probable floor drain / pipe penetration (TO VERIFY)"})
multibox("Marker_Opening_3-2", ml, [(6650, 200, -2, 9200, 220, 1), (6650, 680, -2, 9200, 700, 1), (6650, 200, -2, 6670, 700, 1), (9180, 200, -2, 9200, 700, 1)], mk,
         props={"note": "Crossed rectangle on drawing - floor opening (TO VERIFY)"})
text("Lbl_Opening_3-2", ml, "opening (X) TBC", 7925, 450, 30, 160, MATS["Label_Red"])
text("Lbl_Pen_4p", ml, "drain? TBC", 4930, 620, 30, 120, MATS["Label_Red"])
for n, x0_, x1_ in [("Void_4p-2", 5350, 9200), ("Void_2-1p", 9400, 12100)]:
    text("Lbl_" + n, ml, "no slab hatch on drawing\n(stair / void / other level - TBC)", (x0_ + x1_) / 2, 3500 if n == "Void_4p-2" else 2500, 30, 170, MATS["Label_Red"])
text("Lbl_Terrace", ml, "TERRACE BAY  4250 x 5000 = 21.25 m2", 2125, 2500, 40, 220)
text("Lbl_Strip", ml, "existing strip 900 (4-4')", 4700, 2500, 40, 150, rot=90)
for n, lab, b, h, x0_, x1_, y0_, y1_, note in BEAMS:
    vertical = (y1_ - y0_) > (x1_ - x0_)
    if vertical:
        text("Tag_" + n, ml, f"{lab} {b}x{h}" if lab != "-" else f"{b}x{h}", x0_ - 140 if x0_ > 100 else x1_ + 140, (y0_ + y1_) / 2 + (600 if lab in ("D3T3",) and x0_ > 9000 else 0), 30, 120, MATS["Label_Red"], 90)
    elif y0_ >= 4800 or y1_ <= 200:
        text("Tag_" + n, ml, (f"{lab} " if lab != "-" else "") + f"{b}x{h}", (x0_ + x1_) / 2, y0_ - 160 if y0_ >= 4800 else y1_ + 160, 30, 120, MATS["Label_Red"])
    else:
        text("Tag_" + n, ml, f"{lab} {b}x{h}", (x0_ + x1_) / 2, y1_ + 150, 30, 120, MATS["Label_Red"])

def existing_terrace_context(cw, cd, cl, parent, pre=""):
    """Existing Grid 4' wall with the terrace door, plus drains / overflows / stacks / pipe runs."""
    H = TUM["slab_top"] - TUM["slab_t"]
    d0, d1, dh = EX_DOOR["y0"], EX_DOOR["y1"], EX_DOOR["h"]; w0, w1 = EX_WALL_OPENING
    multibox(pre + "Existing_Wall_Grid4p_Level7500", cw, [(5150, 0, 0, 5350, d0, H), (5150, d1, 0, 5350, w0, H), (5150, w1, 0, 5350, 5000, H),
                                                         (5150, d0, dh, 5350, d1, H), (5150, w0, 0, 5350, w1, 900), (5150, w0, 2100, 5350, w1, H)],
             MATS["Existing_Wall"], parent, {"source": "arch. plan +7.500 + long section", "height_mm": H, "note": "stair hall / Kho beyond"})
    st, sz = TUM["slab_edge_x"], TUM["slab_top"]
    if not pre:   # stair-hall roof only in the main scene (it would cover the comparison plans)
      box(pre + "Existing_StairHall_Roof_Slab", cw, st, 0, sz - TUM["slab_t"], 5350, 5000, sz, MATS["Existing_Concrete_Slab"], parent,
        {"source": "long section: RC roof +11.100", "note": "edge position scaled from section (+/-50 mm)"})
      box(pre + "Existing_StairHall_Roof_Beam", cw, 5150, 0, sz - TUM["slab_t"] - TUM["beam_d"], 5350, 5000, sz - TUM["slab_t"], MATS["Existing_Concrete_Slab"], parent,
        {"note": "beam depth scaled from section - TBC"})
      box(pre + "Existing_StairHall_Roof_Parapet", cw, st, 0, sz, st + TUM["parapet_t"], 5000, TUM["parapet_top"], MATS["Existing_Wall"], parent,
        {"source": "long section: parapet 1100 above +11.100 (top +12.200)"})
    box(pre + "Existing_Terrace_Door_Leaf", cw, 5235, d0, 0, 5265, d1, dh - 20, MATS["Aluminium_Dark_Frame"], parent,
        {"note": "existing door ~800 wide, hinge at Grid A end, opens outward onto terrace (approx +/-50 mm)"})
    box(pre + "Existing_Opening_KhoWall", cw, 5240, w0, 900, 5260, w1, 2100, MATS["Glass_Tempered"], parent, {"note": "opening in Kho wall - type/sill TBC"})
    strip_arc(pre + "Existing_Terrace_Door_Swing", cl, 5150, d0, d1 - d0, 90, 180, 30, 14, MATS["Label_Black"], parent=parent)
    box(pre + "Existing_Terrace_Door_OpenLeaf", cl, 5150 - (d1 - d0), d0 - 10, 30, 5150, d0 + 10, 36, MATS["Label_Black"], parent)
    text(pre + "Lbl_Existing_Door", cl, "EXISTING DOOR\n(from stair hall)", 4700, d1 + 420, 2900, 95, MATS["Label_Red"], parent=parent)
    for n, x, y, lab in FLOOR_DRAINS:
        box(pre + n, cd, x - 100, y - 100, 0, x + 100, y + 100, 12, MATS["Existing_Drain"], parent, {"type": "existing floor drain " + lab})
        strip_arc(pre + n + "_Mark", cd, x, y, 150, 0, 360, 14, 20, MATS["Label_Red"], 24, parent=parent)
        text(pre + "Lbl_" + n, cl, lab, x + 120, y + (230 if y > 2500 else -230), 2900, 90, MATS["Label_Red"], parent=parent, align="LEFT")
    pt, ph = PARAPET["t"], PARAPET["h"]
    multibox(pre + "Existing_Parapet_Brick_900", cw, [(0, 0, 0, pt, 5000, ph), (pt, 0, 0, 5150, pt, ph), (pt, 5000 - pt, 0, 5150, 5000, ph)],
             MATS["Existing_Wall"], parent, {"height_mm": ph, "thickness_mm": f"{pt} ASSUMED", "note": "existing brick parapet with RC edge members (owner) - carries the new side walls"})
    for n, y in OVERFLOWS:
        box(pre + n, cd, -150, y - 15, 40, pt + 30, y + 15, 70, MATS["Existing_Pipe"], parent, {"type": "existing D27 overflow through rear parapet (backup if drains overload)"})
    for n, x, y, dmm in STACK_4pA:
        box(pre + n, cd, x - dmm / 2, y - dmm / 2, -900, x + dmm / 2, y + dmm / 2, -150, MATS["Existing_Pipe"], parent,
            {"note": "stack transfer at Grid 4'/A ('chuyen truc') - ASSUMED below slab, no terminal here"})
    for n, x, y in VENTS_5A:
        box(pre + n, cd, x - 21, y - 21, -250, x + 21, y + 21, VENT_H, MATS["Existing_Pipe"], parent,
            {"type": "existing TH D42 vent, built into the Grid A parapet", "height_mm": f"+{VENT_H} above terrace (confirmed)"})
        strip_arc(pre + n + "_Mark", cd, x, y, 45, 0, 360, 14, 14, MATS["Label_Red"], 16, parent=parent)
    for n, y, dmm in PIPE_RUNS:
        box(pre + n, cd, 300, y - dmm / 2, -1500 - dmm / 2, 4970, y + dmm / 2, -1500 + dmm / 2, MATS["Existing_Pipe"], parent,
            {"note": "transfer run along Grid A at 2% - in floor 2, well below this slab (owner); drilling this slab is OK. Level shown is nominal"})
    text(pre + "Lbl_Vents_5A", cl, "TH D42 vents in parapet +500", 650, -170, 2900, 80, MATS["Label_Red"], parent=parent, align="LEFT")
    text(pre + "Lbl_Parapet", cl, f"existing brick parapet h{ph} all round", 2600, 5170, 2900, 85, MATS["Label_Black"], parent=parent)
    for i, (yy, ty) in enumerate(((2500, 4680), (2500, 330))):
        arrow(pre + f"PlanMark_Fall_{i + 1}", cl, 4600, yy + (600 if i == 0 else -600), 450, ty + (-250 if i == 0 else 250), 2890, 30, MATS["Label_Red"], parent=parent)
    text(pre + "Lbl_Fall", cl, "terrace falls to 2 drains\n(water passes under new floor)", 2300, 2500, 2900, 80, MATS["Label_Red"], parent=parent)

existing_terrace_context(COLS["Existing_Walls"], COLS["Existing_Drainage"], COLS["Existing_Labels"], "SITE")

# terrace highlight (shown only in the terrace view)
box("Terrace_Bay_Highlight", ml, 0, 0, 1, 4250, 5000, 3, MATS["Terrace_Highlight"], props={"area_m2": 21.25})

# --------------------------------------------------------------------------
# compass / north (world aligned, not parented)
# --------------------------------------------------------------------------
def compass(prefix, local_xy, r=900, z=60):
    c = COLS["Compass_Overlay"]
    wp = Matrix.Rotation(math.radians(local_rot), 4, 'Z') @ Vector((local_xy[0] * MM, local_xy[1] * MM, z * MM))
    root = bpy.data.objects.new(prefix + "_Root", None); c.objects.link(root); root.location = wp
    def L(o): o.parent = root; return o
    ring = strip_arc(prefix + "_Ring", c, 0, 0, r, 0, 360, 0, 30, MATS["Compass"], 48); ring.parent = root
    for i, (lab, ang) in enumerate([("N", 90), ("E", 0), ("S", -90), ("W", 180)]):
        t = math.radians(ang)
        o = text(f"{prefix}_{lab}", c, lab, (r + 260) * math.cos(t), (r + 260) * math.sin(t), 0, 260,
                 MATS["Compass_North"] if lab == "N" else MATS["Compass"], parent=root)
    nme = hexa_mesh(prefix + "_NorthArrow", [[(-120, 0, 0), (120, 0, 0), (0, r * 0.95, 0), (0, r * 0.95, 0),
                                              (-120, 0, 8), (120, 0, 8), (0, r * 0.95, 8), (0, r * 0.95, 8)]])
    rod(prefix + "_SouthTail", c, (0, 0, 3), (0, -r * 0.8, 3), 30, 6, MATS["Compass"], root)
    na = link(bpy.data.objects.new(prefix + "_NorthArrow", nme), c, root, MATS["Compass_North"])
    # building axis indicator (local +X)
    ax = Vector((math.cos(math.radians(local_rot)), math.sin(math.radians(local_rot))))
    rod(prefix + "_AxisLine", c, (-ax.x * r * 0.9, -ax.y * r * 0.9, 4), (ax.x * r * 0.9, ax.y * r * 0.9, 4), 20, 6, MATS["Label_Red"], root)
    t = text(prefix + "_AxisTxt", c, "bldg axis 015", ax.x * (r + 150) + 150, ax.y * (r + 150), 0, 120, MATS["Label_Red"], math.degrees(math.atan2(ax.y, ax.x)), parent=root)
    root["note"] = "World-aligned: N = true North. Red line = building rear->front axis (bearing 015)."
    return root
compass("Compass_Plan", (-2600, 3300), 800)
compass("Compass_Roof", (-2350, 5250), 550)

# --------------------------------------------------------------------------
# layout builder (blockout options + detailed scheme)
# --------------------------------------------------------------------------
def roof_underside(x):
    return P["eave_top"] - P["rafter_d"] + (x - P["roof_rear_x"]) * math.tan(math.radians(P["roof_pitch"]))

def wall(name, c, axis, f0, f1, s0, s1, openings, top_fn, m, props=None, base=0):
    """Wall along `axis` between fixed coords f0..f1, from s0 to s1; openings (a,b,sill,head)."""
    ops = sorted(openings)
    pieces, cur = [], s0
    for a, b, sill, head in ops:
        if a > cur: pieces.append((cur, a, base, None))
        if sill > base: pieces.append((a, b, base, sill))
        pieces.append((a, b, head, None))
        cur = b
    if cur < s1: pieces.append((cur, s1, base, None))
    hexas = []
    for a, b, zb, zt in pieces:
        if axis == "x":
            ta, tb = (zt, zt) if zt else (top_fn(a), top_fn(b))
            hexas.append([(a, f0, zb), (b, f0, zb), (b, f1, zb), (a, f1, zb), (a, f0, ta), (b, f0, tb), (b, f1, tb), (a, f1, ta)])
        else:
            t = zt if zt else top_fn((f0 + f1) / 2)
            hexas.append(bx(f0, a, zb, f1, b, t))
    pr = {"thickness_mm": abs(f1 - f0), "length_mm": s1 - s0}; pr.update(props or {})
    return link(bpy.data.objects.new(name, hexa_mesh(name, hexas)), c, "SITE", m, pr)

def window(name, c, axis, f0, f1, a, b, sill, head, shade=False):
    fw, fm = 50, MATS["Aluminium_Dark_Frame"]
    mid = (f0 + f1) / 2
    if axis == "x":
        boxes = [(a, mid - 35, sill, b, mid + 35, sill + fw), (a, mid - 35, head - fw, b, mid + 35, head),
                 (a, mid - 35, sill, a + fw, mid + 35, head), (b - fw, mid - 35, sill, b, mid + 35, head),
                 ((a + b) / 2 - 20, mid - 30, sill, (a + b) / 2 + 20, mid + 30, head)]
        g = (a + fw, mid - 5, sill + fw, b - fw, mid + 5, head - fw)
    else:
        boxes = [(mid - 35, a, sill, mid + 35, b, sill + fw), (mid - 35, a, head - fw, mid + 35, b, head),
                 (mid - 35, a, sill, mid + 35, a + fw, head), (mid - 35, b - fw, sill, mid + 35, b, head),
                 (mid - 30, (a + b) / 2 - 20, sill, mid + 30, (a + b) / 2 + 20, head)]
        g = (mid - 5, a + fw, sill + fw, mid + 5, b - fw, head - fw)
    multibox(name + "_Frame", c, boxes, fm, props={"type": "aluminium window frame", "size_mm": f"{b - a}x{head - sill}"})
    box(name + "_Glass", c, *g, MATS["Glass_Tempered"], props={"glazing": "tempered (conceptual)"})
    if shade:  # external horizontal sun-shade (aluminium), outside face
        if axis == "x":
            out = f0 if f0 < 1000 else f1; sgn = -1 if f0 < 1000 else 1
            box(name + "_Shade", c, a - 100, min(out, out + sgn * 400), head + 50, b + 100, max(out, out + sgn * 400), head + 110, MATS["Aluminium"])
        else:
            box(name + "_Shade", c, f0 - 400, a - 100, head + 50, f0, b + 100, head + 110, MATS["Aluminium"])

def door(name, c, lab_c, xc, a, b, swing, hinge_low=True, leaf_m=None, open_deg=90, w=45, h=2050):
    """Door in a wall along Y at wall centre x=xc. swing=+1 opens toward +X, -1 toward -X."""
    leaf_m = leaf_m or MATS["Aluminium_Dark_Frame"]
    width = b - a
    hy = a if hinge_low else b
    face = xc + swing * 75
    sgn_s = 1 if hinge_low else -1
    multibox(name + "_Frame", c, [(xc - 75, a - 40, 0, xc + 75, a, h + 40), (xc - 75, b, 0, xc + 75, b + 40, h + 40),
                                  (xc - 75, a - 40, h, xc + 75, b + 40, h + 40)], MATS["Aluminium_Dark_Frame"])
    me = hexa_mesh(name + "_Leaf", [bx(0, -w / 2, 0, width - 10, w / 2, h - 10)])
    leaf = link(bpy.data.objects.new(name + "_Leaf", me), c, "SITE", leaf_m,
                {"swing": "outward (+X)" if swing > 0 else "inward (-X)", "width_mm": width})
    ang0 = 90 if hinge_low else -90            # closed leaf direction along +Y / -Y
    ang_open = 0 if swing > 0 else 180
    t = math.radians(ang0 + (ang_open - ang0) * open_deg / 90.0)
    leaf.location = (face * MM, hy * MM, 5 * MM); leaf.rotation_euler = (0, 0, t)
    # plan swing: arc + open-leaf line
    a0, a1 = sorted([ang0, ang_open]) if abs(ang0 - ang_open) <= 180 else (ang_open, ang0)
    if not hinge_low and swing < 0: a0, a1 = 180, 270
    if hinge_low and swing < 0: a0, a1 = 90, 180
    if hinge_low and swing > 0: a0, a1 = 0, 90
    if not hinge_low and swing > 0: a0, a1 = -90, 0
    strip_arc(name + "_SwingArc", lab_c, face, hy, width, a0, a1, 30, 12, MATS["Label_Black"])
    tx = face + swing * width
    rod(name + "_SwingLeafLine", lab_c, (face, hy, 34), (tx, hy, 34), 20, 6, MATS["Label_Black"])
    return leaf

def furniture_office(c, o, interior_zero, top_fn):
    """Office furniture for option dict o (coords mm)."""
    fx = o["desk_x"]; m_w = MATS["Wood_Oak"]
    multibox("Desk_1500", c, [(fx, 175, 720, fx + 1500, 875, 750), (fx, 200, 0, fx + 40, 850, 720), (fx + 1460, 200, 0, fx + 1500, 850, 720),
                              (fx + 40, 230, 300, fx + 1460, 250, 700)], m_w, props={"size_mm": "1500x700x750", "type": "desk (editable)"})
    multibox("Desk_Pedestal", c, [(fx + 1000, 300, 0, fx + 1420, 850, 600)], MATS["Furniture_White"])
    for i, dxm in enumerate((380, 1000)):
        multibox(f"Monitor_{i + 1}", c, [(fx + dxm - 270, 300, 900, fx + dxm + 270, 330, 1230), (fx + dxm - 20, 330, 750, fx + dxm + 20, 360, 900),
                                         (fx + dxm - 120, 280, 750, fx + dxm + 120, 420, 760)], MATS["Screen_Black"], props={"type": "27in monitor"})
    box("PC_Tower", c, fx + 120, 250, 0, fx + 320, 700, 450, MATS["Screen_Black"])
    box("Keyboard", c, fx + 520, 520, 750, fx + 960, 660, 770, MATS["Screen_Black"])
    ch = fx + 690
    multibox("Chair_Ergonomic", c, [(ch - 250, 1000, 440, ch + 250, 1480, 520), (ch - 230, 1420, 520, ch + 230, 1480, 1150),
                                    (ch - 30, 1210, 80, ch + 30, 1270, 440), (ch - 300, 1210, 40, ch + 300, 1270, 80),
                                    (ch - 30, 940, 40, ch + 30, 1540, 80), (ch - 250, 1100, 620, ch - 220, 1380, 660), (ch + 220, 1100, 620, ch + 250, 1380, 660)],
             MATS["Fabric_Charcoal"], props={"type": "ergonomic office chair"})
    sh = o["shelf"]
    if sh[0] == "Bwall":
        sy1 = o["Y1"] - 150; boxes = [(sh[1], sy1 - 350, 0, sh[2], sy1, 30)]
        boxes += [(sh[1], sy1 - 350, z, sh[2], sy1, z + 25) for z in (400, 800, 1200, 1600, 1975)]
        boxes += [(sh[1], sy1 - 350, 0, sh[1] + 25, sy1, 2000), (sh[2] - 25, sy1 - 350, 0, sh[2], sy1, 2000)]
    elif sh[0] == "partition_x":
        sx1 = o["bx0"] - 75; boxes = [(sx1 - 350, sh[1], z, sx1, sh[2], z + 25) for z in (0, 400, 800, 1200, 1600, 1975)]
        boxes += [(sx1 - 350, sh[1], 0, sx1, sh[1] + 25, 2000), (sx1 - 350, sh[2] - 25, 0, sx1, sh[2], 2000)]
    else:
        rx = o.get("X0", 25) + 150
        boxes = [(rx, sh[1], z, rx + 350, sh[2], z + 25) for z in (0, 400, 800, 1200, 1600, 1975)]
        boxes += [(rx, sh[1], 0, rx + 350, sh[1] + 25, 2000), (rx, sh[2] - 25, 0, rx + 350, sh[2], 2000)]
    multibox("Shelving_Tall", c, boxes, m_w, props={"type": "open shelving 350 deep"})
    cy0, cy1 = o["cabinet_rear"]
    rx = o.get("X0", 25) + 150
    box("Storage_Cabinet_Low", c, rx, cy0, 0, rx + 400, cy1, 750, MATS["Furniture_White"], props={"type": "lockable storage 400 deep"})
    if o["armchair"]:
        ax0, ax1, ay0, ay1 = o["armchair"]
        multibox("Lounge_Chair", c, [(ax0, ay0, 0, ax1, ay1, 420), (ax0, ay0, 420, ax0 + 150, ay1, 800), (ax0, ay0, 420, ax1, ay0 + 120, 620), (ax0, ay1 - 120, 420, ax1, ay1, 620)],
                 MATS["Fabric_Charcoal"])
    # AC indoor unit on rear wall (high)
    box("AC_Indoor_Unit", c, rx, 900, 2250, rx + 200, 1700, 2530, MATS["Furniture_White"], props={"type": "split AC indoor unit (provision)"})

def battery_room_equipment(c, celec, o, zone_c, tag):
    ix0, ix1, iy0, iy1 = o.get("ix0", o["bx0"] + 75), o["X1"] - 150, o["by0"] + 75, o["Y1"] - 150
    res = {}
    if o.get("eq_layout") == "linear":
        return battery_linear(c, celec, zone_c, tag, ix0, ix1, iy0, iy1)
    bx0_ = ix0 + 100
    box("Battery_Cabinet_LFP_10-14kWh", c, bx0_, iy1 - 500, 0, bx0_ + 650, iy1, 1100, MATS["Equip_Battery_Cabinet"],
        props={"type": "LFP battery cabinet 10-14 kWh (GENERIC PLACEHOLDER 650x500x1100)", "note": "dimensions per selected manufacturer"})
    multibox("Battery_Cabinet_Trim", c, [(bx0_ + 40, iy1 - 505, 820, bx0_ + 610, iy1 - 500, 1060), (bx0_ + 300, iy1 - 507, 700, bx0_ + 350, iy1 - 503, 720)], MATS["Equip_Accent_Dark"])
    inv_x0 = bx0_ + 650 + 150
    if inv_x0 + 500 <= ix1 - 50:
        box("Hybrid_Inverter", c, inv_x0, iy1 - 200, 1000, inv_x0 + 500, iy1, 1700, MATS["Equip_Inverter"],
            props={"type": "hybrid inverter (GENERIC 500x200x700)", "mount": "wall"})
        box("Hybrid_Inverter_Display", c, inv_x0 + 150, iy1 - 205, 1450, inv_x0 + 350, iy1 - 200, 1560, MATS["Equip_Accent_Dark"])
        res["inv"] = (inv_x0 + 250, iy1 - 100)
    else:
        box("Hybrid_Inverter", c, ix0, iy1 - 950, 1000, ix0 + 200, iy1 - 450, 1700, MATS["Equip_Inverter"],
            props={"type": "hybrid inverter (GENERIC 500x200x700)", "mount": "side wall - room too short for in-line"})
        res["inv"] = (ix0 + 100, iy1 - 700)
    yy = iy0 + 150
    for n, w_, d_, z0_, z1_, mm_, typ in [("AC_Distribution_Panel", 400, 120, 1300, 1800, "Equip_Panel_Grey", "AC distribution board"),
                                          ("DC_Isolator", 200, 100, 1300, 1550, "Equip_Panel_Grey", "DC isolator"),
                                          ("SPD_Box", 300, 120, 1300, 1650, "Equip_Panel_Grey", "surge protection devices (AC+DC)"),
                                          ("Future_ATS", 400, 150, 1300, 1800, "Equip_Panel_Grey", "future ATS (generator changeover)")]:
        if yy + w_ > iy1 - 520 and n == "Future_ATS":
            box(n, celec, ix1 - 150, iy0 + 20, z0_, ix1, iy0 + 20 + w_, z1_, MATS[mm_], props={"type": typ}); res["ats"] = (ix1 - 75, iy0 + 20 + w_ / 2); continue
        box(n, celec, ix0, yy, z0_, ix0 + d_, yy + w_, z1_, MATS[mm_], props={"type": typ})
        if n == "AC_Distribution_Panel": res["acp"] = (ix0 + d_, yy + w_ / 2)
        if n == "Future_ATS": res["ats"] = (ix0 + d_, yy + w_ / 2)
        yy += w_ + 80
    box("Earth_Bar", celec, ix0, iy0 + 150, 300, ix0 + 50, iy0 + 450, 380, MATS["Aluminium"], props={"type": "main earthing / bonding bar (conceptual)"})
    box("Exhaust_Fan_Grille", c, ix1, iy1 - 450, 2150, ix1 + 160, iy1 - 150, 2450, MATS["Aluminium"],
        props={"type": "mechanical exhaust (conceptual)", "note": "VENTILATION RATE/LOCATION MANUFACTURER-DEPENDENT"})
    box("Smoke_Detector", c, (ix0 + ix1) / 2 - 60, (iy0 + iy1) / 2 - 60, 2550, (ix0 + ix1) / 2 + 60, (iy0 + iy1) / 2 + 60, 2600, MATS["Furniture_White"], props={"type": "smoke detector"})
    box("Temperature_Sensor", c, ix0, iy1 - 700, 1900, ix0 + 30, iy1 - 620, 2000, MATS["Furniture_White"], props={"type": "temperature sensor"})
    # maintenance clearance in front of battery + inverter
    need = 900
    avail = (iy1 - 500) - iy0
    zy0 = max(iy0, iy1 - 500 - need)
    zm = MATS["Zone_Maintenance"] if avail >= need else MATS["Zone_Conflict"]
    box(f"{tag}Zone_Battery_Clearance", zone_c, ix0 + 20, zy0, 3, ix1 - 20, iy1 - 500, 8, zm,
        props={"clear_depth_mm": avail, "target_mm": f"{need} (indicative - manufacturer-dependent)", "conflict": avail < need})
    res["clear_avail"] = avail
    res["inner"] = (ix0, ix1, iy0, iy1)
    return res

def battery_linear(c, celec, zone_c, tag, ix0, ix1, iy0, iy1):
    """Long, shallow battery room: battery, inverter and boards in one run along the B wall."""
    res = {"inner": (ix0, ix1, iy0, iy1), "linear": True}
    bx_ = ix0 + 100
    box("Battery_Cabinet_LFP_10-14kWh", c, bx_, iy1 - 500, 0, bx_ + 650, iy1, 1100, MATS["Equip_Battery_Cabinet"],
        props={"type": "LFP battery cabinet 10-14 kWh (GENERIC PLACEHOLDER 650x500x1100)", "note": "dimensions per selected manufacturer"})
    multibox("Battery_Cabinet_Trim", c, [(bx_ + 40, iy1 - 505, 820, bx_ + 610, iy1 - 500, 1060), (bx_ + 300, iy1 - 507, 700, bx_ + 350, iy1 - 503, 720)], MATS["Equip_Accent_Dark"])
    box("Battery_Future_2nd_Cabinet_Space", zone_c, bx_ + 650 + 50, iy1 - 500, 3, bx_ + 1350, iy1, 10, MATS["Zone_Maintenance"], props={"note": "space reserved for a 2nd cabinet (TBC)"})
    iv = ix0 + 1600
    box("Hybrid_Inverter", c, iv, iy1 - 200, 1000, iv + 500, iy1, 1700, MATS["Equip_Inverter"], props={"type": "hybrid inverter (GENERIC 500x200x700)", "mount": "wall"})
    box("Hybrid_Inverter_Display", c, iv + 150, iy1 - 205, 1450, iv + 350, iy1 - 200, 1560, MATS["Equip_Accent_Dark"])
    res["inv"] = (iv + 250, iy1 - 100)
    x = iv + 600
    for n, w_, d_, z0_, z1_, typ in [("AC_Distribution_Panel", 400, 120, 1300, 1800, "AC distribution board"), ("DC_Isolator", 200, 100, 1300, 1550, "DC isolator")]:
        box(n, celec, x, iy1 - d_, z0_, x + w_, iy1, z1_, MATS["Equip_Panel_Grey"], props={"type": typ})
        if n == "AC_Distribution_Panel": res["acp"] = (x + w_ / 2, iy1 - d_)
        x += w_ + 80
    y = iy0 + 200
    for n, w_, d_, z0_, z1_, typ in [("SPD_Box", 300, 120, 1300, 1650, "surge protection devices (AC+DC)"), ("Future_ATS", 400, 150, 1300, 1800, "future ATS (generator changeover) - provision only")]:
        box(n, celec, ix0, y, z0_, ix0 + d_, y + w_, z1_, MATS["Equip_Panel_Grey"], props={"type": typ})
        if n == "Future_ATS": res["ats"] = (ix0 + d_, y + w_ / 2)
        y += w_ + 100
    box("Earth_Bar", celec, ix0, iy0 + 100, 300, ix0 + 50, iy0 + 400, 380, MATS["Aluminium"], props={"type": "main earthing / bonding bar (conceptual)"})
    box("Exhaust_Fan_Grille", c, ix1, iy1 - 400, 2150, ix1 + 160, iy1 - 100, 2450, MATS["Aluminium"],
        props={"type": "mechanical exhaust (conceptual)", "note": "VENTILATION RATE/LOCATION MANUFACTURER-DEPENDENT"})
    box("Smoke_Detector", c, (ix0 + ix1) / 2 - 60, (iy0 + iy1) / 2 - 60, 2550, (ix0 + ix1) / 2 + 60, (iy0 + iy1) / 2 + 60, 2600, MATS["Furniture_White"], props={"type": "smoke detector"})
    box("Temperature_Sensor", c, ix0, iy1 - 700, 1900, ix0 + 30, iy1 - 620, 2000, MATS["Furniture_White"], props={"type": "temperature sensor"})
    need = 900; avail = (iy1 - 500) - iy0
    box(f"{tag}Zone_Battery_Clearance", zone_c, ix0 + 20, max(iy0, iy1 - 500 - need), 3, ix1 - 20, iy1 - 500, 8,
        MATS["Zone_Maintenance"] if avail >= need else MATS["Zone_Conflict"],
        props={"clear_depth_mm": avail, "target_mm": f"{need} (indicative - manufacturer-dependent)", "conflict": avail < need})
    res["clear_avail"] = avail
    return res

def build_layout(key, detail):
    o = dict(OPTIONS[key]); X1, Y1, bx0_, by0_ = o["X1"], o["Y1"], o["bx0"], o["by0"]
    if not INCLUDE_GENERATOR: o["gen"] = None
    if detail:
        C = dict(walls=COLS["New_Walls"], batt=COLS["Battery_Room"], off=COLS["Office"], furn=COLS["Furniture"],
                 elec=COLS["Electrical"], gen=COLS["Generator_Area"], lab=COLS["Dimensions_Labels"], zone=COLS["Zones_Detail"])
        FL = P["floor_lift"]; top_fn = lambda x: roof_underside(x) - FL; lz = 4000; tag = ""
    else:
        oc = COLS[f"Option_{key}"]; lc = COLS[f"Option_{key}_Labels"]
        C = dict(walls=oc, batt=oc, off=oc, furn=oc, elec=oc, gen=oc, lab=lc, zone=lc)
        FL = 0; top_fn = lambda x: 2700; lz = 3000; tag = f"Opt{key}_"
    T = P["wall_t"]
    X0 = o.get("X0", 25); Y0 = o.get("Y0", 25)
    pt, ph = PARAPET["t"], PARAPET["h"]
    open_base = 80 - FL if detail else 0      # cross walls stop above the terrace so rainwater passes underneath
    on_parapet = ph - FL                       # walls over the existing parapet start on its top
    b_rear = on_parapet if X0 < pt else open_base
    b_A = on_parapet if Y0 < pt else open_base
    b_B = on_parapet if Y1 > 5000 - pt else open_base
    full = o.get("batt_full_length", False)
    o["ix0"] = X0 + T if full else bx0_ + 75
    before = set(bpy.data.objects)
    cm, fm = MATS["Cement_Board_Light"], MATS["Battery_FireWall_Concept_TBC"]
    wprops = {"build_up": "cement board / steel stud + mineral wool / cement board (conceptual, acoustic)"}
    fprops = {"build_up": "FIRE-RESISTANT SYSTEM TO BE SELECTED - rating only per tested system", "fire_rating": "NOT CLAIMED"}
    win_rear = [(a, b, 900, 2100) for a, b in o["win_rear"]]
    win_A = [(a, b, 900, 2100) for a, b in o["win_A"]]
    if full:
        wall("Wall_Ext_Rear_Office", C["walls"], "y", X0, X0 + T, Y0, by0_ - 75, win_rear, top_fn, cm, wprops, open_base)
        wall("Wall_Ext_Rear_Battery", C["batt"], "y", X0, X0 + T, by0_ - 75, Y1, [], top_fn, fm, fprops, open_base)
    else:
        wall("Wall_Ext_Rear_Grid5", C["walls"], "y", X0, X0 + T, Y0, Y1, win_rear, top_fn, cm, wprops, b_rear)
    wall("Wall_Ext_SideA", C["walls"], "x", Y0, Y0 + T, X0 + T, X1, win_A, top_fn, cm, wprops, b_A)
    if not full:
        wall("Wall_Ext_SideB_Office", C["walls"], "x", Y1 - T, Y1, X0 + T, bx0_ - 75, [], top_fn, cm, wprops, b_B)
    wall("Wall_Ext_SideB_Battery", C["batt"], "x", Y1 - T, Y1, max(bx0_ - 75, X0 + T), X1, [], top_fn, fm, fprops, b_B)
    od, bd = o["office_door"], o["batt_door"]
    wall("Wall_Ext_Front_Office", C["walls"], "y", X1 - T, X1, Y0 + T, by0_ - 75, [(od[0], od[1], 0, 2100)], top_fn, cm, wprops, open_base)
    wall("Wall_Ext_Front_Battery", C["batt"], "y", X1 - T, X1, by0_ - 75, Y1 - T, [(bd[0], bd[1], 0, 2100)], top_fn, fm, fprops, open_base)
    wall("Wall_FirePartition_X", C["batt"], "x", by0_ - 75, by0_ + 75, max(bx0_ - 75, X0 + T), X1 - T, [], top_fn, fm, fprops)
    if not full:
        wall("Wall_FirePartition_Y", C["batt"], "y", bx0_ - 75, bx0_ + 75, by0_ + 75, Y1 - T, [], top_fn, fm, fprops)
    for i, (a, b, s_, h_) in enumerate(win_rear):
        window(f"Window_Rear_{i + 1}", C["walls"], "y", X0, X0 + T, a, b, s_, h_, shade=detail)
    for i, (a, b, s_, h_) in enumerate(win_A):
        window(f"Window_SideA_{i + 1}", C["walls"], "x", Y0, Y0 + T, a, b, s_, h_, shade=detail)
    door("Door_Office_Entrance", C["walls"], C["lab"], X1 - T / 2, od[0], od[1], -1, hinge_low=True, open_deg=0 if detail else 90)
    door("Door_Battery_Room", C["batt"], C["lab"], X1 - T / 2, bd[0], bd[1], +1, hinge_low=False,
         leaf_m=MATS["Battery_FireDoor_Concept_TBC"], open_deg=0 if detail else 90)
    box("Door_Battery_Room_Louvre", C["batt"], X1 + 10, bd[0] + 150, 150, X1 + 25, bd[1] - 150, 450, MATS["Aluminium"],
        props={"note": "low-level intake louvre - VENTILATION MANUFACTURER-DEPENDENT"})
    # floors
    ofl_boxes = [(X0 + T, Y0 + T, 0, X1 - T, by0_ - 75, 20)]
    if not full: ofl_boxes.append((X0 + T, by0_ - 75, 0, bx0_ - 75, Y1 - T, 20))
    ofl = multibox("Floor_Office", C["off"], ofl_boxes, MATS["Floor_Office_Vinyl_Oak"])
    ix0, ix1, iy0, iy1 = o["ix0"], X1 - T, by0_ + 75, Y1 - T
    box("Floor_Battery_Room", C["batt"], ix0, iy0, 0, ix1, iy1, 20, MATS["Floor_Battery_Epoxy"])
    office_a = sum((b[3] - b[0]) * (b[4] - b[1]) for b in ofl_boxes) / 1e6
    batt_a = (ix1 - ix0) * (iy1 - iy0) / 1e6
    gross = (X1 - X0) * (Y1 - Y0) / 1e6
    ofl["area_m2"] = round(office_a, 2)
    furniture_office(C["furn"], o, 0, top_fn)
    eq = battery_room_equipment(C["batt"], C["elec"], o, C["zone"], tag)
    # outdoor / circulation zones
    zc = C["zone"]
    box(f"{tag}Zone_Access_Strip", zc, 4250, 0, 3, 5150, 5000, 8, MATS["Zone_Circulation"], props={"note": "existing 900 strip - keep clear"})
    if X1 < 4250:
        gy1 = o["gen"]["pad"][3] + 50 if o["gen"] else 0
        box(f"{tag}Zone_Forecourt", zc, X1, gy1, 3, 4250, 5000, 8, MATS["Zone_Circulation"])
    if X0 > 300:
        box(f"{tag}Zone_Rear_Drainage_Strip", zc, 0, 0, 3, X0, 5000, 8, MATS["Zone_PV_Access"], props={"note": "kept clear: existing floor drains + D27 overflows"})
        text(f"{tag}Lbl_RearStrip", C["lab"], f"REAR DRAINAGE STRIP {X0} (drains kept clear)", X0 / 2, 2500, lz, 110, MATS["Label_Black"], rot=90)
    if Y1 < 5000:
        box(f"{tag}Zone_Outdoor_Strip_B", zc, X0, Y1, 3, 4250, 5000, 8, MATS["Zone_Circulation"])
    for n, d in (("Office", od), ("Battery", bd)):
        arrow(f"{tag}Arrow_To_{n}", zc, 4950, (EX_DOOR["y0"] + EX_DOOR["y1"]) / 2 + 150, X1 + 120, (d[0] + d[1]) / 2, 40, 50, MATS["Label_Black"])
    # generator
    gnote = ""
    if o["gen"]:
        g = o["gen"]; px0, py0, px1, py1 = g["pad"]; ux0, uy0, ux1, uy1 = g["unit"]
        box("Generator_Pad_Concrete", C["gen"], px0, py0, 0, px1, py1, 100, MATS["Concrete_Pad"], props={"note": "visual concept; slab load TBC"})
        box("Generator_Enclosure", C["gen"], ux0, uy0, 100, ux1, uy1, 100 + g["h"], MATS["Generator_Enclosure"],
            props={"type": "future standby generator, GENERIC enclosure", "fuel": "NO fuel storage in battery room"})
        multibox("Generator_Enclosure_Vents", C["gen"], [(ux1, uy0 + 100 + i * 120, 300, ux1 + 10, uy0 + 160 + i * 120, 100 + g["h"] - 100) for i in range(int((uy1 - uy0 - 200) / 120))], MATS["Equip_Accent_Dark"])
        stack_x, stack_y = (ux0 + ux1) / 2 + 100, uy0 + 120
        stack_top = (roof_underside(X1) + 900) if detail else 3200
        box("Generator_Exhaust_Stack", C["gen"], stack_x - 40, stack_y - 40, 100 + g["h"], stack_x + 40, stack_y + 40, stack_top, MATS["Steel_Charcoal_Coated"],
            props={"note": "CONCEPT: vertical discharge above roof edge; final route per manufacturer/regulations; check neighbours' openings"})
        rod(f"{tag}Arrow_Exhaust_Up", zc, (stack_x, stack_y, stack_top + 50), (stack_x, stack_y, stack_top + 700), 50, 50, MATS["Label_Red"])
        strip_arc(f"{tag}Exhaust_Plan_Symbol", zc, stack_x, stack_y, 110, 0, 360, lz - 100, 25, MATS["Label_Red"], 24)
        box(f"{tag}Zone_Generator_Maintenance", zc, 4250, py0, 9, 5150, py1, 12, MATS["Zone_Maintenance"],
            props={"note": "service side - shared with existing access strip (conflict to manage)"})
        gnote = f"GEN pad {px1 - px0}x{py1 - py0}"
        if detail and "ats" in eq:
            ax_, ay_ = eq["ats"]
            polyline("Conduit_Generator_to_ATS", COLS["Electrical"], [(ux0, (uy0 + uy1) / 2, 250), (X1 + 50, (uy0 + uy1) / 2, 250), (X1 + 50, ay_, 250),
                                                                    (ax_, ay_, 250), (ax_, ay_, 1300)], 18, MATS["Cable_AC_Grey"], props={"type": "conduit to future ATS (concept)"})
        elif not detail:
            ax_, ay_ = eq["ats"]
            for i, ((x0_, y0_), (x1_, y1_)) in enumerate(zip([(ux0, (uy0 + uy1) / 2), (X1 + 60, (uy0 + uy1) / 2), (X1 + 60, ay_)],
                                                            [(X1 + 60, (uy0 + uy1) / 2), (X1 + 60, ay_), (ax_, ay_)])):
                rod(f"{tag}Conduit_Gen_ATS_{i}", zc, (x0_, y0_, lz - 150), (x1_, y1_, lz - 150), 25, 6, MATS["Label_Red"])
    elif INCLUDE_GENERATOR:
        gx0, gy0 = 12700, 3500
        ft_c = COLS.get("Option_A_FrontTerrace") or coll("Option_A_FrontTerrace", COLS["Layout_Options"])
        box(f"{tag}Generator_Candidate_FrontTerrace", ft_c, gx0, gy0, 0, gx0 + 950, gy0 + 650, 700, MATS["Generator_Enclosure"],
            props={"note": "Option A: NO compliant outdoor space in terrace bay. Candidate on front terrace (1'-edge) - TO VERIFY"})
        box(f"{tag}Zone_Gen_NotFeasible", zc, X0, Y1 + 50, 9, 2400, 5000 - 20, 12, MATS["Zone_Conflict"], props={"note": "1100 strip too narrow for genset + service + access"})
        text(f"{tag}Lbl_GenConflict", C["lab"], "GENERATOR: no compliant\nspace in bay - see front\nterrace candidate (TBC)", 1250, 4450, lz, 115, MATS["Label_Red"])
        text(f"{tag}Lbl_GenCandidate", ft_c, "Opt A generator\ncandidate (TBC)", gx0 + 475, gy0 + 325, lz, 150, MATS["Label_Red"])
    # condenser
    cd = o["condenser"]
    if cd[0] == "strip":
        box("AC_Condenser", C["off"], cd[1], Y1 + 20, 150, cd[2], Y1 + 320, 700, MATS["Furniture_White"], props={"type": "AC outdoor unit (provision)"})
    elif cd[0] == "rear":
        X0_ = o.get("X0", X0)
        box("AC_Condenser", C["off"], X0_ - 300, cd[1], 1200, X0_, cd[2], 1750, MATS["Furniture_White"],
            props={"type": "AC outdoor unit on rear-wall brackets (provision)", "note": "discharges toward the light well; floor of the drainage strip kept clear; bracket/fixing TBC"})
    else:
        box("AC_Condenser", C["off"], X1, cd[1], 2250, X1 + 300, cd[2], 2800, MATS["Furniture_White"], props={"type": "AC outdoor unit on wall brackets (provision) - keep clear of battery-room intake"})
    # labels & dims
    L = C["lab"]
    mzx = (X0 + T + X1 - T) / 2
    text(f"{tag}Lbl_Office", L, f"OFFICE\n{office_a:.1f} m2", (X0 + T + X1 - T) / 2 - 300, (Y0 + T + by0_ - 75) / 2 + 450, lz, 190)
    text(f"{tag}Lbl_Battery", L, f"BATTERY /\nELECTRICAL\n{batt_a:.2f} m2\n{ix1 - ix0:.0f} x {iy1 - iy0:.0f}", (ix0 + ix1) / 2, (iy0 + iy1) / 2 - 80, lz, 140, MATS["Label_Red"])
    clear_txt = f"clear {eq['clear_avail']:.0f} < 900 !" if eq["clear_avail"] < 900 else f"service clear {eq['clear_avail']:.0f}"
    text(f"{tag}Lbl_Clearance", L, clear_txt, (ix0 + ix1) / 2, iy0 + 120, lz, 100, MATS["Label_Red"] if eq["clear_avail"] < 900 else MATS["Label_Black"])
    text(f"{tag}Lbl_Entrance", L, "ENTRY", X1 + 350, (od[0] + od[1]) / 2 + 220, lz, 120)
    text(f"{tag}Lbl_BattDoor", L, "BATT\nDOOR", X1 + 350, (bd[0] + bd[1]) / 2 + 260, lz, 110, MATS["Label_Red"])
    text(f"{tag}Lbl_Strip", L, "EXISTING ACCESS STRIP 900", 4700, 2500, lz, 130, rot=90)
    if o["gen"]:
        g = o["gen"]["pad"]
        text(f"{tag}Lbl_Gen", L, "GEN (future)\nexhaust: vertical\nstack (o)", (g[0] + g[2]) / 2, (g[1] + g[3]) / 2, lz, 110, MATS["Label_Red"])
    dim(f"{tag}Dim_Bldg_X", L, X0, X1, -450, lz, "x")
    if X0 > 300: dim(f"{tag}Dim_RearStrip", L, 0, X0, 5350, lz, "x", size=100)
    dim(f"{tag}Dim_Bldg_Y", L, Y0, Y1, -450, lz, "y")
    dim(f"{tag}Dim_Bay_X", L, 0, 4250, -900, lz, "x", "bay 4250")
    dim(f"{tag}Dim_Bay_Y", L, 0, 5000, -950, lz, "y", "bay 5000")
    dim(f"{tag}Dim_Office_In_X", L, X0 + T, X1 - T, by0_ - 330, lz, "x", size=110)
    dim(f"{tag}Dim_Batt_In_Y", L, iy0, iy1, ix1 - 250, lz, "y", size=100)
    if X1 < 4250: dim(f"{tag}Dim_Forecourt", L, X1, 4250, 5350, lz, "x", size=110)
    if Y1 < 4900: dim(f"{tag}Dim_StripB", L, Y1, 5000, 4500, lz, "y", size=100)
    info = dict(key=key, title=o["title"], gross=gross, office=office_a, batt=batt_a, batt_inner=(ix1 - ix0, iy1 - iy0),
                clear=eq["clear_avail"], gen=bool(o["gen"]), X1=X1, Y1=Y1, eq=eq)
    if not detail:
        text(f"{tag}Lbl_Title", L, f"{o['title']}\nbldg {gross:.2f} m2 gross | office {office_a:.1f} m2 | battery {batt_a:.2f} m2", 2100, 6050, lz, 170)
    new_objs = [ob for ob in bpy.data.objects if ob not in before]
    outside = ("Zone_Access_Strip", "Zone_Forecourt", "Zone_Rear_Drainage_Strip", "Zone_Outdoor_Strip_B", "Arrow_To_", "Lbl_RearStrip", "Dim_")
    if FL:
        for ob in new_objs:
            if ob.parent and ob.parent.name == "SITE_Root" and not any(k in ob.name for k in outside):
                ob.location.z += FL * MM
    for ob in new_objs:
        if not detail and not ob.name.startswith(tag):
            ob.name = tag + ob.name
        ob["layout_option"] = key
    return info

INFOS = {}
for k in OPTIONS:
    INFOS[k] = build_layout(k, detail=False)
DETAIL = build_layout(DETAIL_OPTION, detail=True)

# --------------------------------------------------------------------------
# detailed scheme: steel frame, roof, gutters, PV, cables, lights
# --------------------------------------------------------------------------
o = OPTIONS[DETAIL_OPTION]; X1, Y1 = o["X1"], o["Y1"]
pitch = math.radians(P["roof_pitch"])
roof_front = P["roof_front_x"] or X1 + P["roof_front_overhang"]
roof_to_tum = roof_front > X1 + 700
Lr = (roof_front - P["roof_rear_x"]) / math.cos(pitch)
sf = COLS["New_Steel_Frame"]; sr = COLS["Steel_Roof_Members"]; stm = MATS["Steel_Charcoal_Coated"]
steel_props = {"size": "INDICATIVE ONLY - member sizes by structural engineer", "coating": "corrosion-protective system (coastal)"}
def sprops(g):
    s = STEEL[g]
    return {**steel_props, "size": f"{s['name']} - {s['status']}"}
CS, G4S, MBS, RFS, PUS = STEEL["column"], STEEL["grid4_column"], STEEL["main_beam"], STEEL["rafter"], STEEL["purlin"]

SLOPE = bpy.data.objects.new("Roof_Slope_Frame", None); COLS["Roof"].objects.link(SLOPE)
SLOPE.parent = SITE; SLOPE.location = (P["roof_rear_x"] * MM, 0, P["eave_top"] * MM); SLOPE.rotation_euler = (0, -pitch, 0)
SLOPE["roof_pitch_deg"] = P["roof_pitch"]
SLOPE["downslope_bearing_deg"] = bearing_of_local(180)
SLOPE["note"] = "Mono-pitch falls toward Grid 5 (rear). Roof parts are children of this frame (u along slope, w normal)."

def zr(x):  # top of rafters at plan x
    return P["eave_top"] + (x - P["roof_rear_x"]) * math.tan(pitch)
def u_of_x(x): return (x - P["roof_rear_x"]) / math.cos(pitch)

FL = P["floor_lift"]; X0d = o.get("X0", 25); pt = PARAPET["t"]
col_pts = [(175, 700), (175, 2500), (175, 4300), (X1 - 75, 175), (X1 - 75, 4825)]   # rear columns kept off the 5A/5B drains and vents
if roof_to_tum: col_pts += [(4250, 175), (4250, 4825)]   # over the Grid 4 beam, edge of the access strip
for i, (x, y) in enumerate(col_pts):
    g = "grid4_column" if i >= 5 else "column"; hc = STEEL[g]["h"] / 2; bp = hc + 30
    box(f"Steel_Column_{i + 1}", sf, x - hc, y - hc, 0, x + hc, y + hc, zr(x) - P["rafter_d"] - MBS["h"], stm,
        props={**sprops(g), "base": "base plate / anchorage to existing RC - DESIGN BY ENGINEER", "over_existing": "perimeter beam (Grid 5)" if x < 300 else ("Grid 4 beam" if i >= 5 else "slab, inside parapet line")})
    box(f"Steel_BasePlate_{i + 1}", sf, x - bp, y - bp, 0, x + bp, y + bp, 20, stm)
# raised floor: deck at +250 on joists and pedestals, open void so terrace water still reaches the rear drains
rfc = COLS["New_Steel_Frame"]; rf_y0, rf_y1 = pt + 20, 5000 - pt - 20
joist_ys = [rf_y0 + 40] + [y for y in range(600, int(rf_y1) - 200, 600)] + [rf_y1 - 40]
multibox("RaisedFloor_Joists", rfc, [(X0d, y - 30, 80, X1, y + 30, FL) for y in joist_ys], stm,
         props={"type": "raised-floor joists running with the fall (concept)", "size": "INDICATIVE ONLY", "clear_void_mm": 80})
multibox("RaisedFloor_Edge_Channels", rfc, [(X0d, rf_y0, 80, X0d + 150, rf_y1, FL), (X1 - 150, rf_y0, 80, X1, rf_y1, FL)], stm,
         props={"type": "edge channels under rear/front walls (concept)"})
peds = [(x - 40, y - 40, 0, x + 40, y + 40, 80) for x in range(X0d + 75, X1, 700) for y in joist_ys]
multibox("RaisedFloor_Pedestals", rfc, peds, MATS["Aluminium"], props={"type": "adjustable pedestals on protection pads - must not puncture waterproofing (concept)"})
for n, x in (("Rear", X0d), ("Front", X1 - 20)):
    box(f"RaisedFloor_Mesh_Skirt_{n}", rfc, x, rf_y0, 0, x + 20, rf_y1, 80, MATS["Equip_Accent_Dark"],
        props={"type": "removable stainless mesh skirt - water passes, debris and animals kept out; lift out to clean"})
for n, d in (("Office", o["office_door"]), ("Battery", o["batt_door"])):
    multibox(f"Step_Grating_{n}_Door", rfc, [(X1, d[0], 105, X1 + 320, d[1], 125), (X1 + 20, d[0] + 20, 0, X1 + 60, d[0] + 60, 105), (X1 + 20, d[1] - 60, 0, X1 + 60, d[1] - 20, 105),
                                            (X1 + 260, d[0] + 20, 0, X1 + 300, d[0] + 60, 105), (X1 + 260, d[1] - 60, 0, X1 + 300, d[1] - 20, 105)], MATS["Aluminium"],
             props={"type": "open-grating step on legs (2 x 125 risers to +250 FFL) - keeps water path open"})
# main beams (along Y, under rafters) at rear eave and front header
for n, x in [("Steel_MainBeam_Rear", 175), ("Steel_MainBeam_Front_Header", X1 - 75)] + ([("Steel_MainBeam_Grid4", 4250)] if roof_to_tum else []):
    box(n, sr, x - MBS["b"] / 2, 40, zr(x) - P["rafter_d"] - MBS["h"], x + MBS["b"] / 2, 4960, zr(x) - P["rafter_d"], stm, props=sprops("main_beam"))
# rafters (in slope frame): u along slope, y, w normal
def sbox(name, c, u0, u1, y0, y1, w0, w1, m, props=None):
    return box(name, c, u0, y0, w0, u1, y1, w1, m, parent=SLOPE, props=props)
for n, y in (("Steel_Rafter_A", 175), ("Steel_Rafter_Mid", 2500), ("Steel_Rafter_B", 4825)):
    sbox(n, sr, 0, Lr, y - RFS["b"] / 2, y + RFS["b"] / 2, -P["rafter_d"], 0, stm, sprops("rafter"))
pur_u = [80, Lr * 0.27, Lr * 0.52, Lr * 0.76, Lr - 80]
for i, u in enumerate(pur_u):
    sbox(f"Steel_Purlin_{i + 1}", sr, u - PUS["b"] / 2, u + PUS["b"] / 2, 0, 5000, 0, P["purlin_d"], stm, sprops("purlin"))
# roof-plane X-bracing between the supported lines (rear beam to front header), never on the cantilevers
roof_brace_u = (u_of_x(175), u_of_x(X1 - 75))
roof_brace_bays = ((175, 2500), (2500, 4825))
for i, (ya, yb) in enumerate(roof_brace_bays):
    ua, ub = roof_brace_u
    rod(f"Steel_RoofBrace_{i + 1}_a", sr, (ua, ya, -20), (ub, yb, -20), STEEL["roof_brace"]["d"], m=stm, parent=SLOPE, props=sprops("roof_brace"))
    rod(f"Steel_RoofBrace_{i + 1}_b", sr, (ua, yb, -20), (ub, ya, -20), STEEL["roof_brace"]["d"], m=stm, parent=SLOPE, props=sprops("roof_brace"))
for i, (ya, yb) in enumerate(((700, 2500), (2500, 4300))):
    zt = zr(175) - P["rafter_d"] - MBS["h"] - 50
    rod(f"Steel_RearBrace_{i + 1}_a", sf, (175, ya, 150), (175, yb, zt), STEEL["wall_brace"]["d"], m=stm, props=sprops("wall_brace"))
    rod(f"Steel_RearBrace_{i + 1}_b", sf, (175, ya, zt), (175, yb, 150), STEEL["wall_brace"]["d"], m=stm, props=sprops("wall_brace"))
side_bays = [((X1 - 75, y), (4250, y)) for y in (175, 4825)] if roof_to_tum else []
for i, ((xa, y), (xb, _)) in enumerate(side_bays):
    za, zb = zr(xa) - P["rafter_d"] - MBS["h"] - 50, zr(xb) - P["rafter_d"] - MBS["h"] - 50
    nb = "AB"[i]
    rod(f"Steel_SideBrace_{nb}_a", sf, (xa, y, 150), (xb, y, zb), STEEL["side_brace"]["d"], m=stm,
        props={**sprops("side_brace"), "note": "rear-to-front stability (owner decision: side X-bracing, pinned bases) - by engineer"})
    rod(f"Steel_SideBrace_{nb}_b", sf, (xb, y, 150), (xa, y, za), STEEL["side_brace"]["d"], m=stm, props=sprops("side_brace"))

# roof panels (separate strips), on purlins
rm_ = COLS["Roof_MonoPitch"]; w_rp0 = P["purlin_d"]; w_rp1 = w_rp0 + P["roof_panel_t"]
for i in range(5):
    sbox(f"Roof_Panel_{i + 1}", rm_, -60, Lr, i * 1000 + 3, (i + 1) * 1000 - 3, w_rp0, w_rp1, MATS["Insulated_Metal_Roof"],
         {"type": "insulated metal roof panel, mineral-wool core (conceptual)", "width_mm": 1000})
    for r in range(1, 4):
        sbox(f"Roof_Panel_{i + 1}_Rib_{r}", rm_, -60, Lr, i * 1000 + r * 250 - 15, i * 1000 + r * 250 + 15, w_rp1, w_rp1 + 30, MATS["Insulated_Metal_Roof"])
sbox("Roof_Fascia_Front", rm_, Lr - 10, Lr + 30, 0, 5000, -P["rafter_d"], w_rp1 + 30, MATS["Aluminium_Dark_Frame"])
sbox("Roof_Fascia_SideA", rm_, -60, Lr + 30, -30, 0, -P["rafter_d"], w_rp1 + 30, MATS["Aluminium_Dark_Frame"])
sbox("Roof_Fascia_SideB", rm_, -60, Lr + 30, 5000, 5030, -P["rafter_d"], w_rp1 + 30, MATS["Aluminium_Dark_Frame"])
# gutter at rear eave + downpipes
gz = P["eave_top"]; R = P["roof_rear_x"]
multibox("Roof_Gutter_Rear", rm_, [(R - 220, 0, gz - 80, R - 200, 5000, gz + 40), (R - 220, 0, gz - 80, R - 60, 5000, gz - 60), (R - 80, 0, gz - 80, R - 60, 5000, gz + 40)],
         MATS["Aluminium_Dark_Frame"], props={"note": "rear eave gutter over the owner's light well beyond Grid 5"})
for i, (dn, dx_, dy_, lab) in enumerate(FLOOR_DRAINS):
    polyline(f"Roof_Downpipe_{i + 1}", rm_, [(R - 140, dy_, gz - 80), (R - 140, dy_, gz - 300), (dx_ - 150, dy_, gz - 500), (dx_, dy_, gz - 520), (dx_, dy_, 60)], 40, MATS["Aluminium_Dark_Frame"],
             props={"note": f"discharges into existing floor drain {lab} at Grid 5 - connection detail and capacity TBC"})
if roof_to_tum:
    zf = zr(roof_front) + P["purlin_d"] + P["roof_panel_t"] + 30
    multibox("Roof_Abutment_Flashing", rm_, [(roof_front, 0, zf - 20, TUM["slab_edge_x"], 5000, zf), (TUM["slab_edge_x"] - 15, 0, zf - 20, TUM["slab_edge_x"], 5000, zf + 200)],
             MATS["Aluminium_Dark_Frame"], props={"note": "high edge stops 50 mm short of the stair-hall parapet; flashing chased into the parapet (detail TBC)"})
# roof controls
RC = bpy.data.objects.new("Roof_Controls", None); COLS["Roof"].objects.link(RC); RC.parent = SITE
RC.location = (2000 * MM, 2500 * MM, 4500 * MM)
for k, v in (("roof_pitch_deg", P["roof_pitch"]), ("downslope_bearing_deg", bearing_of_local(180)), ("eave_top_mm", P["eave_top"]),
             ("roof_front_x_mm", roof_front)):
    RC[k] = v

# flat roof alternative
fc = COLS["Roof_Flat_Alt"]; ft = P["flat_deck_top"]
box("FlatAlt_Roof_Deck", fc, R - 60, -30, ft - 150, roof_front + 30, 5030, ft, MATS["Insulated_Metal_Roof"],
    props={"type": "flat insulated roof (2% fall, conceptual)"})
for n, (a0, a1, b0, b1) in {"Rear": (R - 60, R, -30, 5030), "Front": (roof_front, roof_front + 30, -30, 5030)}.items():
    zb = roof_underside(a0)
    box(f"FlatAlt_Fascia_{n}", fc, a0, b0, zb, a1, b1, ft + 150, MATS["Aluminium_Dark_Frame"])
for n, (b0, b1) in {"A": (-30, 0), "B": (5000, 5030)}.items():
    hexas = [[(R - 60, b0, roof_underside(R - 60)), (roof_front + 30, b0, roof_underside(roof_front)), (roof_front + 30, b1, roof_underside(roof_front)), (R - 60, b1, roof_underside(R - 60)),
              (R - 60, b0, ft + 150), (roof_front + 30, b0, ft + 150), (roof_front + 30, b1, ft + 150), (R - 60, b1, ft + 150)]]
    link(bpy.data.objects.new(f"FlatAlt_Fascia_{n}", hexa_mesh(f"FlatAlt_Fascia_{n}", hexas)), fc, "SITE", MATS["Aluminium_Dark_Frame"])

# ---- PV on mono-pitch roof -------------------------------------------------
pc = COLS["PV_MonoPitch"]
lw, sw = (P["pv_long"], P["pv_short"]) if P["pv_orientation"] == "landscape" else (P["pv_short"], P["pv_long"])
# landscape: long side across the slope (Y), short side down the slope (u)
arr_w = P["pv_cols"] * lw + (P["pv_cols"] - 1) * P["pv_gap"]
arr_d = P["pv_rows"] * sw + (P["pv_rows"] - 1) * P["pv_gap"]
y_start = P["pv_edge_clear"]
u_c = Lr / 2; y_c = y_start + arr_w / 2
w_roof = w_rp1 + 30
PIV = bpy.data.objects.new("PV_Array_Pivot_MonoPitch", None); pc.objects.link(PIV); PIV.parent = SLOPE
PIV.location = (u_c * MM, y_c * MM, w_roof * MM)
PIV["array_azimuth_deg"] = P["pv_array_azimuth"]
PIV["in_plane_rotation_deg"] = 0.0
PIV["module_size_mm"] = f"{P['pv_long']}x{P['pv_short']}x{P['pv_t']}"
PIV["module_wp"] = P["pv_wp"]
fcv = PIV.driver_add("rotation_euler", 2); drv = fcv.driver; drv.type = 'SCRIPTED'
v = drv.variables.new(); v.name = "r"; v.targets[0].id = PIV; v.targets[0].data_path = '["in_plane_rotation_deg"]'
drv.expression = "r*0.0174533"
n_pv = 0
for r in range(P["pv_rows"]):
    for cidx in range(P["pv_cols"]):
        u0 = -arr_d / 2 + r * (sw + P["pv_gap"]); y0_ = -arr_w / 2 + cidx * (lw + P["pv_gap"])
        n_pv += 1
        pn = box(f"PV_Module_{n_pv:02d}", pc, u0, y0_, 140, u0 + sw, y0_ + lw, 140 + P["pv_t"], MATS["PV_Cell"], parent=PIV,
                 props={"wp": P["pv_wp"], "size_mm": f"{P['pv_long']}x{P['pv_short']}", "standoff_mm": "~140 ventilation gap (concept)"})
        multibox(f"PV_Module_{n_pv:02d}_Frame", pc, [(u0, y0_, 140, u0 + sw, y0_ + 25, 140 + P["pv_t"] + 2), (u0, y0_ + lw - 25, 140, u0 + sw, y0_ + lw, 140 + P["pv_t"] + 2),
                                                     (u0, y0_, 140, u0 + 25, y0_ + lw, 140 + P["pv_t"] + 2), (u0 + sw - 25, y0_, 140, u0 + sw, y0_ + lw, 140 + P["pv_t"] + 2)],
                 MATS["Aluminium"], parent=PIV)
for r in range(P["pv_rows"]):
    u0 = -arr_d / 2 + r * (sw + P["pv_gap"])
    for k, uu in enumerate((u0 + sw * 0.22, u0 + sw * 0.78)):
        box(f"PV_Rail_R{r + 1}_{k + 1}", pc, uu - 20, -arr_w / 2 - 100, 100, uu + 20, arr_w / 2 + 100, 140, MATS["Aluminium"], parent=PIV,
            props={"type": "aluminium mounting rail (concept)"})
        for j in range(5):
            yy = -arr_w / 2 + 150 + j * (arr_w - 300) / 4
            box(f"PV_Bracket_R{r + 1}_{k + 1}_{j + 1}", pc, uu - 40, yy - 30, 0, uu + 40, yy + 30, 100, MATS["Aluminium"], parent=PIV,
                props={"type": "roof hook / clamp - fix to purlin, design TBC"})
pv_kwp = n_pv * P["pv_wp"] / 1000
aisle_y0 = y_start + arr_w + 150
sbox("PV_Maintenance_Aisle", COLS["Zones_Detail"], 200, Lr - 200, aisle_y0, min(5000 - 150, aisle_y0 + P["pv_aisle"] + 200), w_roof, w_roof + 6, MATS["Zone_PV_Access"],
     {"note": "keep clear for PV/roof maintenance"})

# ---- PV on flat roof alternative, facing true South ------------------------
pf = COLS["PV_FlatRoof_South_Alt"]
FPIV = bpy.data.objects.new("PV_Array_Pivot_FlatSouth", None); pf.objects.link(FPIV); FPIV.parent = SITE
deck_cx, deck_cy = (R - 60 + roof_front) / 2, 2500
FPIV.location = (deck_cx * MM, deck_cy * MM, ft * MM)
FPIV["array_azimuth_deg"] = P["flat_pv_azimuth"]; FPIV["building_axis_bearing_deg"] = P["building_axis_bearing"]
FPIV["tilt_deg"] = P["flat_pv_tilt"]
fcv = FPIV.driver_add("rotation_euler", 2); drv = fcv.driver; drv.type = 'SCRIPTED'
for nm, path in (("az", '["array_azimuth_deg"]'), ("b", '["building_axis_bearing_deg"]')):
    v = drv.variables.new(); v.name = nm; v.targets[0].id = FPIV; v.targets[0].data_path = path
drv.expression = "(b - az)*0.0174533"   # pivot +X = facing direction
tilt = math.radians(P["flat_pv_tilt"])
row_pitch = P["pv_short"] * math.cos(tilt) + 300
rot_local = math.radians(P["building_axis_bearing"] - P["flat_pv_azimuth"])
def to_deck(px, py):
    return (deck_cx + px * math.cos(rot_local) - py * math.sin(rot_local), deck_cy + px * math.sin(rot_local) + py * math.cos(rot_local))
def try_layout(rows, cols):
    out = []
    for r in rows:
        for cidx in cols:
            pcx, pcy = r * row_pitch, cidx * (P["pv_long"] + P["pv_gap"])
            hx, hy = P["pv_short"] * math.cos(tilt) / 2, P["pv_long"] / 2
            corners = [to_deck(pcx + sx * hx, pcy + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
            if not all(R + P["pv_edge_clear"] <= cx_ <= roof_front - P["pv_edge_clear"] and P["pv_edge_clear"] <= cy_ <= 5000 - P["pv_edge_clear"] for cx_, cy_ in corners):
                return None
            out.append((True, abs(cidx), pcx, pcy))
    return out
fits = []
for rows, cols in (((-0.5, 0.5), (-0.5, 0.5)), ((0,), (-1.0, 0.0, 1.0)), ((0,), (-0.5, 0.5)), ((0,), (0,))):
    lay = try_layout(rows, cols)
    if lay and len(rows) * len(cols) <= P["flat_pv_count"]:
        fits = lay; break
print("FLAT_PV_LAYOUT", len(fits))
n_flat = 0
for ok, _, pcx, pcy in fits:
    n_flat += 1
    nm = f"FlatPV_Module_{n_flat:02d}"
    hx = P["pv_short"] / 2
    me = hexa_mesh(nm, [bx(-hx, -P["pv_long"] / 2, 0, hx, P["pv_long"] / 2, P["pv_t"])])
    ob = link(bpy.data.objects.new(nm, me), pf, FPIV, MATS["PV_Cell"], {"wp": P["pv_wp"], "facing": "true South (editable via pivot)"})
    ob.location = (pcx * MM, pcy * MM, (250 + P["pv_short"] / 2 * math.sin(tilt)) * MM)
    ob.rotation_euler = (0, tilt, 0)   # low edge toward +X (= facing direction)
    for k, sx in enumerate((-1, 1)):
        hgt = 250 + (P["pv_short"] / 2 - 80) * math.sin(tilt) * (-sx) + P["pv_short"] / 2 * math.sin(tilt) - 20
        box(f"{nm}_Leg_{k + 1}", pf, pcx + sx * (hx - 80) * math.cos(tilt) - 20, pcy - P["pv_long"] / 2 + 100, 0, pcx + sx * (hx - 80) * math.cos(tilt) + 20,
            pcy + P["pv_long"] / 2 - 100, max(hgt, 120), MATS["Aluminium"], parent=FPIV)
flat_kwp = n_flat * P["pv_wp"] / 1000

# ---- cables (detailed) -----------------------------------------------------
ec = COLS["Electrical"]; eq = DETAIL["eq"]
ix0, ix1, iy0, iy1 = eq["inner"]
inv_x, inv_y = eq["inv"]
pen_x, pen_y = inv_x, iy1 - 60
polyline("Cable_DC_PV_to_Inverter", ec, [(2400, y_start + arr_w, zr(2400) + 250), (pen_x, pen_y, zr(pen_x) + 220), (pen_x, pen_y, zr(pen_x) - 260),
                                          (pen_x, pen_y, 1720 + FL)], 14, MATS["Cable_DC_Orange"], {"type": "PV DC string cable route (concept, via roof penetration + gland)"})
bat_x = ix0 + 100 + 325
polyline("Cable_DC_Battery_to_Inverter", ec, [(bat_x, iy1 - 120, 1100), (bat_x, iy1 - 120, 1250), (inv_x - 250, iy1 - 120, 1250), (inv_x - 250, iy1 - 120, 1350)], 16,
         MATS["Cable_DC_Orange"], {"type": "battery DC cable (concept)"})
acx, acy = eq["acp"]
polyline("Cable_AC_Inverter_to_Panel", ec, ([(inv_x + 250, iy1 - 60, 1300), (acx, iy1 - 60, 1300)] if eq.get("linear") else
                                           [(inv_x - 250, iy1 - 60, 1500), (ix0 + 60, iy1 - 60, 1500), (ix0 + 60, acy, 1500), (acx, acy, 1500)]), 12,
         MATS["Cable_AC_Grey"], {"type": "AC output to distribution board"})
dxo = o["desk_x"] + 900
polyline("Cable_AC_Panel_to_Office", ec, [(acx, acy, 1800), (acx, acy, 2350), (acx, iy0 - 250, 2350), (dxo, iy0 - 250, 2350), (dxo, 200, 2350), (dxo, 200, 350)],
         12, MATS["Cable_AC_Grey"], {"type": "office small-power circuit (concept)"})
polyline("Cable_Earth_Bonding", ec, [(ix0 + 50, iy0 + 300, 340), (ix0 + 60, iy1 - 80, 340), (bat_x, iy1 - 80, 340), (inv_x, iy1 - 80, 340), (inv_x, iy1 - 80, 1000)], 8,
         MATS["Cable_Earth_GreenYellow"], {"type": "earthing/bonding (concept) - electrode & route TBC"})
rx_ = o.get("X0", 25) + 275
polyline("Cable_Data_Network", ec, [(X1 - 200, o["office_door"][1] + 120, 2300), (rx_, o["office_door"][1] + 120, 2300), (rx_, 260, 2300), (rx_, 260, 400),
                                    (o["desk_x"] + 300, 200, 400)], 8, MATS["Cable_Data_Blue"], {"type": "network cable route (concept, entry point TBC)"})
for i, xx in enumerate((o["desk_x"] + 200, o["desk_x"] + 900)):
    box(f"Office_Socket_{i + 1}", ec, xx, 175, 300, xx + 140, 190, 390, MATS["Furniture_White"], props={"type": "double socket + data"})
for nm in ("Cable_DC_Battery_to_Inverter", "Cable_AC_Inverter_to_Panel", "Cable_AC_Panel_to_Office", "Cable_Earth_Bonding", "Cable_Data_Network", "Office_Socket_1", "Office_Socket_2"):
    bpy.data.objects[nm].location.z += FL * MM

# ---- lighting --------------------------------------------------------------
lc = COLS["Lighting"]
def area_light(name, x, y, z, sx, sy, power, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = sx * MM; ld.size_y = sy * MM; ld.energy = power
    ld.color = (1.0, 0.93, 0.85)
    ob = bpy.data.objects.new(name, ld); link(ob, lc); ob.location = (x * MM, y * MM, z * MM); ob.rotation_euler = rot
    return ob
dx = o["desk_x"]
box("Luminaire_Linear_Desk", lc, dx + 150, 500, 2420, dx + 1350, 560, 2460, MATS["Luminaire"], props={"type": "linear LED pendant, 4000K (concept)"})
rod("Luminaire_Linear_Desk_Hanger1", lc, (dx + 250, 530, 2460 + FL), (dx + 250, 530, roof_underside(dx + 250)), 6, m=MATS["Steel_Charcoal_Coated"])
rod("Luminaire_Linear_Desk_Hanger2", lc, (dx + 1250, 530, 2460 + FL), (dx + 1250, 530, roof_underside(dx + 1250)), 6, m=MATS["Steel_Charcoal_Coated"])
area_light("Light_Desk_Linear", dx + 750, 530, 2410, 1200, 80, 70)
area_light("Light_Office_General", 1600, 1500, 2600, 900, 900, 90)
area_light("Light_Office_Leg", (o.get("X0", 25) + X1) / 2, o["by0"] - 700, 2600, 600, 600, 40)
box("Luminaire_Battery_Room", lc, (ix0 + ix1) / 2 - 300, (iy0 + iy1) / 2 + 200, 2560, (ix0 + ix1) / 2 + 300, (iy0 + iy1) / 2 + 280, 2600, MATS["Luminaire"])
area_light("Light_Battery_Room", (ix0 + ix1) / 2, (iy0 + iy1) / 2 + 240, 2550, 600, 100, 50)
for n, d in (("Office", o["office_door"]), ("Battery", o["batt_door"])):
    pl = bpy.data.lights.new(f"Light_Ext_{n}_Door", 'POINT'); pl.energy = 25; pl.color = (1, 0.85, 0.7); pl.shadow_soft_size = 0.05
    ob = bpy.data.objects.new(f"Light_Ext_{n}_Door", pl); link(ob, lc); ob.location = ((X1 + 120) * MM, ((d[0] + d[1]) / 2) * MM, 2350 * MM)
# door canopies
for n, d in (() if roof_to_tum else (("Office", o["office_door"]), ("Battery", o["batt_door"]))):
    box(f"Canopy_{n}_Door", COLS["New_Walls"], X1, d[0] - 150, 2300 + FL, X1 + 650, d[1] + 150, 2360 + FL, MATS["Aluminium_Dark_Frame"],
        props={"note": "small door canopy - rain protection for entrances (keeps battery door out of direct rain)"})
for nm in ("Luminaire_Linear_Desk", "Light_Desk_Linear", "Light_Office_General", "Light_Office_Leg", "Luminaire_Battery_Room", "Light_Battery_Room",
           "Light_Ext_Office_Door", "Light_Ext_Battery_Door"):
    bpy.data.objects[nm].location.z += FL * MM

# --------------------------------------------------------------------------
# sun for Da Nang
# --------------------------------------------------------------------------
def sun_position(lat, lon, tz, Y, Mo, D, h, mi):
    import datetime
    n = datetime.date(Y, Mo, D).timetuple().tm_yday
    hour = h + mi / 60
    g = 2 * math.pi / 365 * (n - 1 + (hour - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    tst = hour * 60 + eqt + 4 * lon - 60 * tz
    ha = math.radians(tst / 4 - 180)
    la = math.radians(lat)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha)
    el = 90 - math.degrees(math.acos(cz))
    az = (math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180) % 360
    return az, el
az, el = sun_position(P["lat"], P["lon"], P["tz"], *P["sun_datetime"])
sd = bpy.data.lights.new("Sun_DaNang", 'SUN'); sd.energy = 4.5; sd.angle = math.radians(0.6); sd.color = (1.0, 0.96, 0.9)
SUN = bpy.data.objects.new("Sun_DaNang", sd); COLS["Lighting"].objects.link(SUN)
SUN.rotation_euler = (math.radians(90 - el), 0, math.radians(180 - az))
SUN["azimuth_deg"] = round(az, 2); SUN["elevation_deg"] = round(el, 2)
SUN["datetime_local"] = "%04d-%02d-%02d %02d:%02d UTC+7" % P["sun_datetime"]
SUN["note"] = "World-aligned (world +Y = true North). Computed with NOAA approximation for Da Nang."
scene["sun_azimuth_deg"] = round(az, 2); scene["sun_elevation_deg"] = round(el, 2)

world = bpy.data.worlds.new("World_Sky"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexGradient") if False else None
bg.inputs["Color"].default_value = (0.62, 0.74, 0.92, 1); bg.inputs["Strength"].default_value = 0.9
world.color = (0.62, 0.74, 0.92)

# --------------------------------------------------------------------------
# cameras (parented to SITE: building-aligned frames)
# --------------------------------------------------------------------------
camc = COLS["Cameras"]
def camera(name, loc, target=None, ortho=None, lens=35, rot=None):
    cd = bpy.data.cameras.new(name)
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho * MM
    else: cd.lens = lens
    cd.clip_start = 0.05; cd.clip_end = 400
    ob = bpy.data.objects.new(name, cd); link(ob, camc)
    ob.location = Vector(loc) * MM
    if target is not None:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if rot: ob.rotation_euler = rot
    return ob
camera("CAM_01_Top_Existing", (7875, 2500, 30000), ortho=21000, rot=(0, 0, 0))
camera("CAM_Compare_Reference", (cx, cy, 30000), ortho=W / s, rot=(0, 0, 0))
camera("CAM_03_Plan_Option", (2350, 2550, 30000), ortho=8600, rot=(0, 0, 0))
south_local = math.radians(local_angle_of_bearing(180))
bc_ = Vector((1900, 2500, 1600))
camera("CAM_04_South_Exterior", bc_ + Vector((math.cos(south_local) * 11500, math.sin(south_local) * 11500, 1400)), bc_, lens=32)
camera("CAM_05_Iso_Rooftop", (-9000, -11000, 14000), (6000, 2500, -500), lens=40)
camera("CAM_06_Cutaway", (7600, -4300, 7600), (1800, 2600, 400), lens=26)
camera("CAM_Options_3D", (7600, -4300, 7600), (1800, 2600, 400), lens=26)
camera("CAM_07_Solar_Top", (1100, 2500, 30000), ortho=8800, rot=(0, 0, 0))
camera("CAM_07_Solar_Persp", (-4200, -5200, 7600), (1900, 2500, 3000), lens=30)
camera("CAM_08_Office_Interior", (o["X1"] - 300, o["by0"] - 220, 1550 + FL), (o.get("X0", 25) + 200, 700, 1050 + FL), lens=16)
camera("CAM_09_Battery_Interior", (o["X1"] - 450, o["by0"] + 180, 1750 + FL), (o.get("X0", 25) + 700, o["Y1"] - 200, 1000 + FL), lens=13)
camera("CAM_10_Structure", (8200, -5500, 6500), (1800, 2500, 1500), lens=26)
scene.camera = bpy.data.objects["CAM_05_Iso_Rooftop"]

# --------------------------------------------------------------------------
# plan-comparison scene (collection instances side by side)
# --------------------------------------------------------------------------
pctx = bpy.data.collections.new("Plan_Context"); pctx.use_fake_user = True
def pbox(n, *a, m=None):
    ob = bpy.data.objects.new(n, hexa_mesh(n, [bx(*a)])); pctx.objects.link(ob); ob.data.materials.append(m); return ob
pbox("Ctx_Slab_Bay", 0, 0, -100, 4250, 5000, 0, m=MATS["Existing_Concrete_Slab"])
pbox("Ctx_Slab_Strip", 4250, 0, -100, 5150, 5000, 0, m=MATS["Existing_Concrete_Slab"])
for nm, x in (("5", 0), ("4", 4250), ("4p", 5150)):
    pbox("Ctx_Grid_" + nm, x - 8, -1300, 1, x + 8, 5800, 5, m=MATS["Existing_Grid_Line"])
for nm, y in (("A", 0), ("B", 5000)):
    pbox("Ctx_Grid_" + nm, -1300, y - 8, 1, 5600, y + 8, 5, m=MATS["Existing_Grid_Line"])
for nm, x0_, x1_, y0_, y1_ in (("5A", 0, 290, 0, 200), ("5B", 0, 290, 4800, 5000), ("4A", 4150, 4450, 0, 200), ("4B", 4150, 4450, 4800, 5000)):
    pbox("Ctx_Col_" + nm, x0_, y0_, 0, x1_, y1_, 30, m=MATS["Existing_Concrete_Column"])

existing_terrace_context(pctx, pctx, pctx, None, "Ctx_")
ps = bpy.data.scenes.new("Plans_Compare"); ps.unit_settings.system = 'METRIC'; ps.world = world
SPACING = 7800
for i, k in enumerate(OPTIONS):
    e = bpy.data.objects.new(f"Inst_Option_{k}", None); e.instance_type = 'COLLECTION'; e.instance_collection = COLS[f"Option_{k}"]
    e.rotation_euler = (0, 0, -math.radians(local_rot)); e.location = (i * SPACING * MM, 0, 0); ps.collection.objects.link(e)
    e2 = bpy.data.objects.new(f"Inst_Context_{k}", None); e2.instance_type = 'COLLECTION'; e2.instance_collection = pctx
    e2.location = (i * SPACING * MM, 0, 0); ps.collection.objects.link(e2)
    # north arrow in plan frame: true North is at local angle +15 deg
    na = text(f"Plan_North_{k}", COLS["Existing_Labels"], "N", 0, 0, 0, 260, MATS["Compass_North"], parent=None)
    COLS["Existing_Labels"].objects.unlink(na); ps.collection.objects.link(na)
    ang = math.radians(P["building_axis_bearing"])
    base = Vector(((i * SPACING - 900) * MM, 5900 * MM, 3.0))
    na.location = base + Vector((math.cos(ang), math.sin(ang), 0)) * 0.75
    ar = rod(f"Plan_North_Arrow_{k}", COLS["Existing_Labels"], tuple(base / MM), tuple((base + Vector((math.cos(ang), math.sin(ang), 0)) * 0.55) / MM), 40, 10, MATS["Compass_North"], parent=None)
    COLS["Existing_Labels"].objects.unlink(ar); ps.collection.objects.link(ar)
pcam = bpy.data.cameras.new("CAM_Plans_Compare"); pcam.type = 'ORTHO'; pcam.ortho_scale = (3 * SPACING + 200) * MM
pco = bpy.data.objects.new("CAM_Plans_Compare", pcam); ps.collection.objects.link(pco)
pco.location = ((SPACING + 1850) * MM, 2400 * MM, 30.0); ps.camera = pco

# --------------------------------------------------------------------------
# default visibility in the main scene
# --------------------------------------------------------------------------
def lc_find(lc, name):
    if lc.name == name: return lc
    for ch in lc.children:
        r = lc_find(ch, name)
        if r: return r
vl = scene.view_layers[0]
for n in ("Layout_Options", "Roof_Flat_Alt", "PV_FlatRoof_South_Alt"):
    lc_find(vl.layer_collection, n).exclude = True
bpy.data.objects["Terrace_Bay_Highlight"].hide_render = True; bpy.data.objects["Terrace_Bay_Highlight"].hide_viewport = True

# --------------------------------------------------------------------------
# summary + save
# --------------------------------------------------------------------------
def write_frame_geometry():
    """Wireline of the detailed steel frame for scripts/frame_analysis.py (drawing frame, mm).
    Concentric idealisation: every roof member lies on the rafter centre line."""
    zc = lambda x: zr(x) - P["rafter_d"] / 2
    x_of_u = lambda u: R + u * math.cos(pitch)
    pt3 = lambda x, y: [round(x, 1), round(y, 1), round(zc(x), 1)]
    beam_xs = [175, X1 - 75] + ([4250] if roof_to_tum else [])
    rafter_ys = [175, 2500, 4825]
    u_st = sorted(set([0.0, Lr] + [round(u, 1) for u in pur_u] + [round(u_of_x(x), 1) for x in beam_xs]))
    members = []
    for n, y in zip(("Rafter_A", "Rafter_Mid", "Rafter_B"), rafter_ys):
        members.append(dict(name=n, group="rafter", pts=[pt3(x_of_u(u), y) for u in u_st]))
    for i, u in enumerate(pur_u):
        members.append(dict(name=f"Purlin_{i + 1}", group="purlin", pts=[pt3(x_of_u(u), y) for y in [0] + rafter_ys + [5000]]))
    for n, x in zip(("MainBeam_Rear", "MainBeam_Front_Header", "MainBeam_Grid4"), beam_xs):
        ys = sorted(set(rafter_ys + [cy for cx, cy in col_pts if cx == x]))
        members.append(dict(name=n, group="main_beam", pts=[pt3(x, y) for y in ys]))
    supports = []
    for i, (x, y) in enumerate(col_pts):
        g = "grid4_column" if i >= 5 else "column"
        members.append(dict(name=f"Column_{i + 1}", group=g, pts=[[x, y, 0.0], pt3(x, y)]))
        supports.append(dict(name=f"Column_{i + 1}", at=[x, y, 0.0],
                             on="Grid 5 beam (D1T3)" if x < 300 else ("Grid 4 beam" if i >= 5 else "slab / A-B perimeter beam, inside parapet")))
    xa, xb = 175, X1 - 75
    for i, (ya, yb) in enumerate(roof_brace_bays):
        members.append(dict(name=f"RoofBrace_{i + 1}_a", group="roof_brace", pts=[pt3(xa, ya), pt3(xb, yb)]))
        members.append(dict(name=f"RoofBrace_{i + 1}_b", group="roof_brace", pts=[pt3(xa, yb), pt3(xb, ya)]))
    for i, (ya, yb) in enumerate(((700, 2500), (2500, 4300))):
        members.append(dict(name=f"RearBrace_{i + 1}_a", group="wall_brace", pts=[[175, ya, 0.0], pt3(175, yb)]))
        members.append(dict(name=f"RearBrace_{i + 1}_b", group="wall_brace", pts=[[175, yb, 0.0], pt3(175, ya)]))
    for i, ((xa, y), (xb, _)) in enumerate(side_bays):
        nb = "AB"[i]
        members.append(dict(name=f"SideBrace_{nb}_a", group="side_brace", pts=[[xa, y, 0.0], pt3(xb, y)]))
        members.append(dict(name=f"SideBrace_{nb}_b", group="side_brace", pts=[[xb, y, 0.0], pt3(xa, y)]))
    pv_u0 = u_c - arr_d / 2
    geo = dict(
        note="Generated by build_scene.py - do not edit. Wireline for the screening check; concentric idealisation.",
        terrace_level_mm=7480, pitch_deg=P["roof_pitch"], roof_rear_x=R, roof_front_x=roof_front, Lr=round(Lr, 1),
        eave_top=P["eave_top"], roof_y=[0, 5000], panel_overhang_u=60, roof_top_max=round(zr(roof_front) + P["purlin_d"] + P["roof_panel_t"], 1),
        rafter_d=P["rafter_d"], purlin_u=[round(u, 1) for u in pur_u],
        enclosed_x=[X0d, X1], walls=dict(rear_x=X0d, front_x=X1, floor_z=FL + 20, parapet_top=PARAPET["h"],
                                          underside_rear=round(roof_underside(X0d), 1), underside_front=round(roof_underside(X1), 1)),
        pv=dict(modules=n_pv, module_mm=[P["pv_long"], P["pv_short"]], u=[round(pv_u0, 1), round(pv_u0 + arr_d, 1)], y=[y_start, y_start + arr_w]),
        steel={g: s["name"] for g, s in STEEL.items()},
        members=members, supports=supports)
    with open(os.path.join(PROJ, "scripts", "frame_geometry.json"), "w") as f:
        json.dump(geo, f, indent=1)
    print("FRAME GEOMETRY", len(members), "members")

import json
write_frame_geometry()
summary = dict(options={k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "eq"} for k, v in INFOS.items()},
               detail_option=DETAIL_OPTION, pv_mono=dict(modules=n_pv, kwp=pv_kwp, facing_bearing=bearing_of_local(180), pitch=P["roof_pitch"]),
               pv_flat=dict(modules=n_flat, kwp=flat_kwp, facing_bearing=P["flat_pv_azimuth"], tilt=P["flat_pv_tilt"]),
               sun=dict(az=round(az, 1), el=round(el, 1), when=P["sun_datetime"]), roof=dict(Lr=round(Lr), front=roof_front, rise=round((roof_front - R) * math.tan(pitch)), eave_top=P["eave_top"]),
               steel={g: f"{v['name']} ({v['status']})" for g, v in STEEL.items()})
import json
with open(os.path.join(PROJ, "scripts", "build_summary.json"), "w") as f: json.dump(summary, f, indent=1, default=str)
print("SUMMARY", json.dumps(summary, default=str))

txt = bpy.data.texts.new("build_scene.py"); txt.from_string(open(__file__).read())
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJ, "blend", "rooftop-office.blend"))
print("SAVED OK")
