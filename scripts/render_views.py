"""Renders the required views from blend/rooftop-office.blend into renders/.

Run:  Blender -b blend/rooftop-office.blend -P scripts/render_views.py -- <project_dir> [view_prefix ...]
"""
import bpy, os, sys
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
PROJ = args[0]; ONLY = args[1:]
OUT = os.path.join(PROJ, "renders"); os.makedirs(OUT, exist_ok=True)
S = bpy.data.scenes["Rooftop_Main"]
DEFAULT_EXCLUDE = {"Existing_Reference", "Layout_Options", "Roof_Flat_Alt", "PV_FlatRoof_South_Alt"}
NEW = ["New_Steel_Frame", "New_Walls", "Office", "Battery_Room", "Solar_PV", "Roof", "Generator_Area",
       "Electrical", "Furniture", "Zones_Detail"]

def eevee_id():
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            S.render.engine = e; return e
        except TypeError:
            pass
EEVEE = eevee_id()

def walk(lc):
    yield lc
    for c in lc.children: yield from walk(c)

def state(exclude=(), include=(), hide=lambda o: False):
    vl = S.view_layers[0]
    for lc in walk(vl.layer_collection):
        if lc.name == "Scene Collection": continue
        lc.exclude = False
    ex = (DEFAULT_EXCLUDE | set(exclude)) - set(include)
    for lc in walk(vl.layer_collection):
        if lc.name in ex: lc.exclude = True
    for o in S.objects:
        o.hide_render = (bool(hide(o)) or o.name in ("Terrace_Bay_Highlight", "REF_Drawing_Plane")
                         or (o.name.startswith(("PlanMark_", "Lbl_PipeRun", "Lbl_Existing_Door", "Lbl_FloorDrain", "Lbl_Vents_5A", "Lbl_Parapet", "Lbl_Fall")) and S.render.engine != 'BLENDER_WORKBENCH')
                         or (o.name.startswith(("Existing_StairHall_Roof", "Ctx_Existing_StairHall_Roof")) and S.render.engine == 'BLENDER_WORKBENCH'))

def in_coll(o, name):
    return any(c.name == name for c in o.users_collection)

def label_obj(o):
    return in_coll(o, "Dimensions_Labels")

def setup(scene, engine, res, cam, transparent=False, exposure=0.0):
    r = scene.render
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    r.film_transparent = transparent
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.camera = bpy.data.objects[cam] if isinstance(cam, str) else cam
    scene.view_settings.exposure = exposure
    if engine == "WB":
        r.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading
        sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_object_outline = True
        sh.object_outline_color = (0, 0, 0); sh.show_cavity = False; sh.show_xray = False; sh.show_shadows = False
        scene.display.render_aa = '16'
        scene.view_settings.view_transform = 'Standard'
        scene.world.color = (1, 1, 1)
    else:
        r.engine = EEVEE
        scene.view_settings.view_transform = 'AgX'
        try: scene.view_settings.look = 'AgX - Medium High Contrast'
        except TypeError: pass
        ee = scene.eevee
        ee.taa_render_samples = 48
        for a, v in (("use_raytracing", True), ("use_shadows", True), ("use_gtao", True)):
            if hasattr(ee, a): setattr(ee, a, v)
        scene.world.color = (0.62, 0.74, 0.92)

def render(scene, name):
    if ONLY and not any(name.startswith(p) for p in ONLY): return None
    path = os.path.join(OUT, name + ".png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    print("RENDERED", path)
    return path

def cam_set(name, loc=None, ortho=None):
    c = bpy.data.objects[name]
    if loc: c.location = (loc[0] / 1000, loc[1] / 1000, loc[2] / 1000)
    if ortho: c.data.ortho_scale = ortho / 1000
    return c

compass_roof = lambda o: o.name.startswith("Compass_Roof")
compass_plan = lambda o: o.name.startswith("Compass_Plan")

# ---- 01 existing structural plan ------------------------------------------
cam_set("CAM_01_Top_Existing", (7200, 2500, 30000), 24500)
setup(S, "WB", (2400, 1100), "CAM_01_Top_Existing")
state(exclude=NEW + ["Lighting"], hide=lambda o: (label_obj(o) and not in_coll(o, "Existing_Labels")) or compass_roof(o) or o.name == "Terrace_Bay_Highlight")
slabs = [o for o in S.objects if in_coll(o, "Existing_Slab")]
for o in slabs: o.location.z -= 0.6      # drop slabs below the beams so beams read in plan
render(S, "01_existing_structure_top")
for o in slabs: o.location.z += 0.6

# ---- 01b overlay comparison with the original drawing ----------------------
setup(S, "WB", (2000, 1013), "CAM_Compare_Reference", transparent=True)
S.display.shading.color_type = 'OBJECT'; S.display.shading.show_object_outline = False
for o in S.objects:
    if in_coll(o, "Existing_Beams"): o.color = (1, 0, 0, 1)
    elif in_coll(o, "Existing_Columns"): o.color = (0, 0.3, 1, 1)
    elif in_coll(o, "Existing_Grid"): o.color = (0, 0.7, 0, 1)
state(exclude=NEW + ["Lighting", "Existing_Slab", "Dimensions_Labels", "Existing_Reference", "Existing_Walls", "Existing_Drainage"],
      hide=lambda o: in_coll(o, "Existing_Grid") and not (o.name.startswith("Grid_") and "_bubble" not in o.name and "Dim" not in o.name))
p = render(S, "01b_compare_overlay_raw")
if p:
    ref = bpy.data.images["REF_mat-bang-dam-tang-3"]
    ra = np.array(ref.pixels[:]).reshape(ref.size[1], ref.size[0], 4)
    mi = bpy.data.images.load(p); ma = np.array(mi.pixels[:]).reshape(mi.size[1], mi.size[0], 4)
    a = ma[..., 3:4] * 0.55
    out = ra.copy(); out[..., :3] = ra[..., :3] * (1 - a) + ma[..., :3] * a; out[..., 3] = 1
    im = bpy.data.images.new("cmp", ref.size[0], ref.size[1]); im.pixels = out.ravel()
    im.filepath_raw = os.path.join(OUT, "01b_compare_overlay_on_drawing.png"); im.file_format = 'PNG'; im.save()
    os.remove(p)
    print("RENDERED overlay")

# ---- 02 terrace bay highlighted --------------------------------------------
setup(S, "WB", (2400, 1100), "CAM_01_Top_Existing")
state(exclude=NEW + ["Lighting"], hide=lambda o: (label_obj(o) and not in_coll(o, "Existing_Labels")) or compass_roof(o) or o.name.startswith("Tag_"))
bpy.data.objects["Terrace_Bay_Highlight"].hide_render = False
render(S, "02_terrace_bay_highlight_top")

# ---- 03 option plans --------------------------------------------------------
PS = bpy.data.scenes["Plans_Compare"]
setup(PS, "WB", (3000, 1150), "CAM_Plans_Compare")
render(PS, "03_three_options_plans_side_by_side")
cam_set("CAM_03_Plan_Option", (1600, 2550, 30000), 10800)
setup(S, "WB", (1500, 1180), "CAM_03_Plan_Option")
for k in "ABC":
    others = [f"Option_{x}" for x in "ABC" if x != k]
    state(exclude=NEW + others + ["Lighting", "Existing_Grid"], include=["Layout_Options"],
          hide=lambda o: (label_obj(o) and not o.name.startswith(("Lbl_Existing", "Lbl_FloorDrain", "Lbl_PipeRun", "Existing_Terrace_Door", "Lbl_Vents_5A", "Lbl_Parapet", "Lbl_Fall", "PlanMark_Fall"))) or compass_roof(o) or (in_coll(o, "Existing_Labels") and not o.name.startswith(("Lbl_Existing", "Lbl_FloorDrain", "Lbl_PipeRun", "Existing_Terrace_Door", "Lbl_Vents_5A", "Lbl_Parapet", "Lbl_Fall", "PlanMark_Fall"))))
    render(S, f"03{k.lower()}_option_{k}_plan")
state(exclude=["Lighting", "Existing_Grid", "Roof", "Solar_PV", "Steel_Roof_Members"],
      hide=lambda o: (in_coll(o, "Existing_Labels") and not o.name.startswith(("Lbl_Existing", "Lbl_FloorDrain", "Lbl_PipeRun", "Existing_Terrace_Door", "Lbl_Vents_5A", "Lbl_Parapet", "Lbl_Fall", "PlanMark_Fall"))) or compass_roof(o) or o.name == "Terrace_Bay_Highlight" or o.name.startswith(("Generator_Exhaust_Stack", "Canopy_", "PV_Maintenance_Aisle")))
render(S, "03d_developed_plan_option_C")

# ---- 04 options 3D blockouts, same camera ----------------------------------
setup(S, "EEVEE", (1600, 1000), "CAM_Options_3D")
for k in "ABC":
    others = [f"Option_{x}" for x in "ABC" if x != k]
    state(exclude=NEW + others + [f"Option_{k}_Labels", "Existing_Grid", "Dimensions_Labels"], include=["Layout_Options"])
    render(S, f"04{k.lower()}_option_{k}_blockout_3d")

# ---- detailed scheme views --------------------------------------------------
detail_hide = lambda o: label_obj(o) or in_coll(o, "Zones_Detail") or o.name == "Terrace_Bay_Highlight" or o.name.startswith("Compass")
setup(S, "EEVEE", (1600, 1000), "CAM_04_South_Exterior")
state(exclude=["Existing_Grid", "Existing_Labels"], hide=detail_hide)
render(S, "05_south_facing_exterior")

setup(S, "EEVEE", (1800, 1100), "CAM_05_Iso_Rooftop")
state(exclude=["Existing_Labels", "Zones_Detail"], hide=lambda o: (label_obj(o)) or compass_roof(o) or o.name == "Terrace_Bay_Highlight"
      or (in_coll(o, "Existing_Grid") and ("Dim" in o.name)))
render(S, "06_isometric_entire_rooftop")

setup(S, "EEVEE", (1600, 1000), "CAM_06_Cutaway")
state(exclude=["Existing_Grid", "Existing_Labels", "Roof", "Solar_PV", "Steel_Roof_Members"], hide=lambda o: detail_hide(o) or o.name.startswith("Light_Ext"))
render(S, "07_cutaway_roof_hidden")

solar_hide = lambda o: (label_obj(o)) or o.name.startswith("Compass_Plan") or o.name == "Terrace_Bay_Highlight" or (in_coll(o, "Zones_Detail") and o.name != "PV_Maintenance_Aisle")
setup(S, "EEVEE", (1400, 1300), "CAM_07_Solar_Top")
state(exclude=["Existing_Grid", "Existing_Labels"], include=["Compass_Overlay"], hide=solar_hide)
render(S, "08a_solar_roof_top_monopitch")
setup(S, "EEVEE", (1600, 1000), "CAM_07_Solar_Persp")
state(exclude=["Existing_Grid", "Existing_Labels"], hide=lambda o: solar_hide(o) or compass_roof(o))
render(S, "08b_solar_roof_perspective_monopitch")
setup(S, "EEVEE", (1400, 1300), "CAM_07_Solar_Top")
state(exclude=["Existing_Grid", "Existing_Labels", "Roof_MonoPitch", "PV_MonoPitch"], include=["Roof_Flat_Alt", "PV_FlatRoof_South_Alt"],
      hide=lambda o: solar_hide(o) or o.name == "PV_Maintenance_Aisle")
render(S, "08c_solar_flat_roof_alt_true_south_top")
setup(S, "EEVEE", (1600, 1000), "CAM_07_Solar_Persp")
state(exclude=["Existing_Grid", "Existing_Labels", "Roof_MonoPitch", "PV_MonoPitch"], include=["Roof_Flat_Alt", "PV_FlatRoof_South_Alt"],
      hide=lambda o: solar_hide(o) or compass_roof(o) or o.name == "PV_Maintenance_Aisle")
render(S, "08d_solar_flat_roof_alt_perspective")

setup(S, "EEVEE", (1600, 1000), "CAM_08_Office_Interior", exposure=0.0)
state(exclude=["Existing_Grid", "Existing_Labels"], hide=detail_hide)
render(S, "09_office_interior")
setup(S, "EEVEE", (1600, 1000), "CAM_09_Battery_Interior", exposure=0.4)
render(S, "10_battery_room_interior")

setup(S, "EEVEE", (1600, 1000), "CAM_10_Structure")
state(exclude=["Existing_Grid", "Existing_Labels", "Furniture", "Electrical", "Generator_Area", "Existing_Slab"],
      hide=lambda o: detail_hide(o) or o.name.startswith(("Wall_", "Door_", "Window_", "Canopy_", "Floor_", "Roof_Panel", "PV_Module", "Battery_", "Hybrid_", "Exhaust", "Smoke", "Temperature", "AC_", "Luminaire")))
render(S, "11_structural_frame")
print("ALL DONE")
