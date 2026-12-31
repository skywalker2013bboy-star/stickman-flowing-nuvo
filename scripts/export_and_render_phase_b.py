"""Phase B & C: Export all 3D formats + render 360 turntable, expression sheet, and transparent sprites."""
import bpy, math, os, shutil
from mathutils import Vector

ROOT = "/workspace/characters/flowing-nuvo"
WIP = os.path.join(ROOT, "wip")
MODELS = os.path.join(ROOT, "models")
RENDERS = os.path.join(ROOT, "renders")
SPRITES = os.path.join(ROOT, "sprites")
TT_FRAMES = os.path.join(WIP, "tt_frames")
EXPR_FRAMES = os.path.join(WIP, "expr_frames")
for d in (MODELS, RENDERS, SPRITES, TT_FRAMES, EXPR_FRAMES):
    os.makedirs(d, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(WIP, "01_nuvo_built.blend"))
scene = bpy.context.scene
arm = bpy.data.objects["NuvoRig"]
ob_eyes = bpy.data.objects["Nuvo_Eyes"]
ob_aura = bpy.data.objects["Nuvo_Aura"]

# ------------------------------------------------------------------
# 1. SAVE CLEAN PRODUCTION .blend AND EXPORT .glb, .gltf, .fbx, .obj
# ------------------------------------------------------------------
blend_out = os.path.join(MODELS, "flowing_nuvo.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print("EXPORTED:", blend_out)

# Select all character objects (armature + meshes)
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.type in ('MESH', 'ARMATURE'):
        o.select_set(True)
bpy.context.view_layer.objects.active = arm

# Export GLB
glb_out = os.path.join(MODELS, "flowing_nuvo.glb")
bpy.ops.export_scene.gltf(
    filepath=glb_out,
    export_format='GLB',
    use_selection=True,
    export_animations=True,
    export_morph=True,
    export_skins=True,
    export_materials='EXPORT',
)
print("EXPORTED:", glb_out)

# Export GLTF_SEPARATE
gltf_out = os.path.join(MODELS, "flowing_nuvo.gltf")
bpy.ops.export_scene.gltf(
    filepath=gltf_out,
    export_format='GLTF_SEPARATE',
    use_selection=True,
    export_animations=True,
    export_morph=True,
    export_skins=True,
    export_materials='EXPORT',
)
print("EXPORTED:", gltf_out)

# Export FBX
fbx_out = os.path.join(MODELS, "flowing_nuvo.fbx")
bpy.ops.export_scene.fbx(
    filepath=fbx_out,
    use_selection=True,
    apply_scale_options='FBX_SCALE_ALL',
    bake_anim=True,
    add_leaf_bones=False,
    mesh_smooth_type='FACE',
)
print("EXPORTED:", fbx_out)

# Export OBJ (posed stance)
obj_out = os.path.join(MODELS, "flowing_nuvo.obj")
bpy.ops.wm.obj_export(
    filepath=obj_out,
    export_selected_objects=True,
    export_eval_mode='DAG_EVAL_RENDER',
    export_materials=True,
)
print("EXPORTED:", obj_out)

# ------------------------------------------------------------------
# 2. SETUP EEVEE + CINEMATIC STUDIO LIGHTING
# ------------------------------------------------------------------
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.image_settings.file_format = 'PNG'

for o in list(scene.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)

def set_world_dark():
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    lp = nt.nodes.new('ShaderNodeLightPath')
    bg_cam = nt.nodes.new('ShaderNodeBackground')
    bg_cam.inputs['Color'].default_value = (0.013, 0.017, 0.029, 1.0)
    bg_cam.inputs['Strength'].default_value = 1.0
    bg_lit = nt.nodes.new('ShaderNodeBackground')
    bg_lit.inputs['Color'].default_value = (0.015, 0.018, 0.032, 1.0)
    bg_lit.inputs['Strength'].default_value = 0.08
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(bg_lit.outputs['Background'], mix.inputs[1])
    nt.links.new(bg_cam.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

def add_sun(name, energy, rot_deg, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo

set_world_dark()
add_sun("Key_Sun", 2.9, (46, 0, -40), (0.96, 0.98, 1.0))
add_sun("Rim_Sun", 3.4, (132, 0, 148), (0.92, 0.96, 1.0))
add_sun("Fill_Sun", 0.25, (65, 0, 130), (0.55, 0.65, 0.85))

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 58
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target, lens=58):
    cam.data.lens = lens
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# Ensure Nuvo_Stance active
stance_act = bpy.data.actions["Nuvo_Stance"]
arm.animation_data.action = stance_act
try:
    arm.animation_data.action_slot = stance_act.slots[0]
except Exception:
    pass
scene.frame_set(1)

# ------------------------------------------------------------------
# 3. RENDER 24-FRAME 360 TURNTABLE (DARK CINEMATIC STUDIO)
# ------------------------------------------------------------------
scene.render.film_transparent = False
scene.render.resolution_x = 640
scene.render.resolution_y = 640
n_tt = 24
target_tt = Vector((0.0, 0.0, 1.08))
radius_tt = 4.65
for i in range(n_tt):
    ang = 2.0 * math.pi * i / n_tt
    # Animate subtle aura mist sway over turntable loop too!
    if ob_aura.data.shape_keys:
        ob_aura.data.shape_keys.key_blocks["Aura_Flow_A"].value = 0.5 + 0.5 * math.sin(ang)
        ob_aura.data.shape_keys.key_blocks["Aura_Flow_B"].value = 0.5 + 0.5 * math.cos(ang)
    cx = radius_tt * math.sin(ang)
    cy = -radius_tt * math.cos(ang)
    aim_cam((cx, cy, 1.24), target_tt, lens=58)
    scene.render.filepath = os.path.join(TT_FRAMES, f"tt_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED 24 TURNTABLE FRAMES")

# Reset aura shape keys
if ob_aura.data.shape_keys:
    ob_aura.data.shape_keys.key_blocks["Aura_Flow_A"].value = 0.5
    ob_aura.data.shape_keys.key_blocks["Aura_Flow_B"].value = 0.5

# ------------------------------------------------------------------
# 4. RENDER 5 VISOR EXPRESSIONS CLOSE-UPS
# ------------------------------------------------------------------
scene.render.resolution_x = 512
scene.render.resolution_y = 512
aim_cam((0.10, -2.05, 1.66), (0.0, 0.0, 1.60), lens=66)
expr_list = ["FlowFocus", "FlowCalm", "FlowIntense", "Blink", "Neutral"]
kbs = ob_eyes.data.shape_keys.key_blocks
for ename in expr_list:
    for kb in kbs:
        if kb.name != "Basis":
            kb.value = 0.0
    if ename != "FlowFocus" and ename in kbs:
        kbs[ename].value = 1.0
    scene.render.filepath = os.path.join(EXPR_FRAMES, f"expr_{ename}.png")
    bpy.ops.render.render(write_still=True)
# Reset eyes to FlowFocus
for kb in kbs:
    if kb.name != "Basis":
        kb.value = 0.0
print("RENDERED 5 EXPRESSION FRAMES")

# ------------------------------------------------------------------
# 5. RENDER TRANSPARENT GAME SPRITES
# ------------------------------------------------------------------
scene.render.film_transparent = True
scene.render.image_settings.color_mode = 'RGBA'

# Full stance sprite (1024x1024) with aura
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
aim_cam((0.28, -4.55, 1.24), (0.0, 0.0, 1.08), lens=60)
ob_aura.hide_render = False
scene.render.filepath = os.path.join(SPRITES, "nuvo_stance.png")
bpy.ops.render.render(write_still=True)

# Full stance sprite (1024x1024) WITHOUT aura (proves toggleable Nuvo_Aura!)
ob_aura.hide_render = True
scene.render.filepath = os.path.join(SPRITES, "nuvo_stance_no_aura.png")
bpy.ops.render.render(write_still=True)
ob_aura.hide_render = False

# 4-frame idle sprite loop (512x512)
idle_act = bpy.data.actions["Nuvo_Idle"]
arm.animation_data.action = idle_act
try:
    arm.animation_data.action_slot = idle_act.slots[0]
except Exception:
    pass
scene.render.resolution_x = 512
scene.render.resolution_y = 512
for idx, f in enumerate((1, 13, 25, 37), start=1):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(SPRITES, f"nuvo_idle_{idx:02d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED TRANSPARENT SPRITES")
