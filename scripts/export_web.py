"""Export the developed scheme as docs/model.glb for the browser viewer (labels, zones and alternatives left out)."""
import bpy, os, sys
PROJ = sys.argv[sys.argv.index("--") + 1]
S = bpy.data.scenes["Rooftop_Main"]
vl = S.view_layers[0]
KEEP = {"Existing_Slab", "Existing_Beams", "Existing_Columns", "Existing_Walls", "Existing_Drainage", "New_Steel_Frame", "Steel_Roof_Members",
        "New_Walls", "Office", "Battery_Room", "Solar_PV", "PV_MonoPitch", "Roof", "Roof_MonoPitch", "Electrical", "Furniture", "Lighting", "Cameras"}
def prune(lc):
    for c in lc.children:
        if c.exclude: continue
        if c.name not in KEEP: c.exclude = True   # don't descend: toggling children of excluded collections crashes 5.3
        else: prune(c)
prune(vl.layer_collection)
LAYER = {"Roof_MonoPitch": "roof", "PV_MonoPitch": "roof", "Roof": "roof", "Steel_Roof_Members": "roof", "New_Steel_Frame": "frame",
         "Existing_Slab": "existing", "Existing_Beams": "existing", "Existing_Columns": "existing", "Existing_Walls": "existing", "Existing_Drainage": "existing"}
for o in list(S.objects):
    if o.type == 'FONT' or o.name.startswith(("PlanMark_", "Terrace_Bay_Highlight", "REF_")) or o.name.endswith("_Mark"):
        o.hide_viewport = True; continue
    cols = [c.name for c in o.users_collection]
    lay = next((LAYER[c] for c in cols if c in LAYER), "interior")
    if o.name.startswith("Wall_"): lay = "walls"
    o["layer"] = lay
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in S.objects if o.type == 'CURVE' and o.visible_get()]:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    m = bpy.data.objects.new(o.name + "_mesh", me); m.matrix_world = o.matrix_world.copy(); m["layer"] = o["layer"]
    o.users_collection[0].objects.link(m); o.hide_viewport = True
for o in S.objects:
    if o.type == 'CAMERA':
        o.data.sensor_fit = 'HORIZONTAL'
opts = dict(use_visible=True, use_active_scene=True, export_extras=True, export_cameras=True, export_lights=False, export_apply=True, export_yup=True)
out = os.path.join(PROJ, "docs", "model.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', **opts)
import base64
with open(os.path.join(PROJ, "docs", "model.js"), "w") as f:   # the artifact host serves scripts, not .glb, and blocks fetch
    f.write('window.MODEL_GLB_B64="' + base64.b64encode(open(out, "rb").read()).decode() + '";\n')
print("EXPORTED", out, os.path.getsize(out))
