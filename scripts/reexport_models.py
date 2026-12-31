import bpy, os
ROOT = "/workspace/characters/flowing-nuvo"
MODELS = os.path.join(ROOT, "models")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "wip", "01_nuvo_built.blend"))
scene = bpy.context.scene
arm = bpy.data.objects["NuvoRig"]
print("ACTIONS IN BLEND:", [a.name for a in bpy.data.actions])

# Push actions into NLA tracks so GLB/GLTF/FBX exporters include ALL 5 animations cleanly!
if not arm.animation_data:
    arm.animation_data_create()
for act_name in ("Nuvo_Stance", "Nuvo_Idle", "Nuvo_Aura_Flow", "Nuvo_Strike", "Rest_APose"):
    act = bpy.data.actions.get(act_name)
    if act:
        tr = arm.animation_data.nla_tracks.new()
        tr.name = act_name
        tr.strips.new(act_name, 1, act)
        tr.mute = True
arm.animation_data.action = bpy.data.actions["Nuvo_Stance"]
try:
    arm.animation_data.action_slot = bpy.data.actions["Nuvo_Stance"].slots[0]
except Exception:
    pass
scene.frame_set(1)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, "flowing_nuvo.blend"))

bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.type in ('MESH', 'ARMATURE'):
        o.select_set(True)
bpy.context.view_layer.objects.active = arm

bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "flowing_nuvo.glb"), export_format='GLB', use_selection=True, export_animations=True, export_morph=True, export_skins=True, export_materials='EXPORT')
bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "flowing_nuvo.gltf"), export_format='GLTF_SEPARATE', use_selection=True, export_animations=True, export_morph=True, export_skins=True, export_materials='EXPORT')
bpy.ops.export_scene.fbx(filepath=os.path.join(MODELS, "flowing_nuvo.fbx"), use_selection=True, apply_scale_options='FBX_SCALE_ALL', bake_anim=True, add_leaf_bones=False, mesh_smooth_type='FACE')
bpy.ops.wm.obj_export(filepath=os.path.join(MODELS, "flowing_nuvo.obj"), export_selected_objects=True, export_eval_mode='DAG_EVAL_RENDER', export_materials=True)
print("RE-EXPORTED ALL 5 MODEL FORMATS WITH ALL 5 ACTIONS!")
