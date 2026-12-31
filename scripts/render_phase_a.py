"""Render Phase A shots for Flowing Nuvō: dark hero, light hero, close-up, and 4 views."""
import bpy, math, os
from mathutils import Vector

ROOT = "/workspace/characters/flowing-nuvo"
WIP = os.path.join(ROOT, "wip")
RENDERS = os.path.join(ROOT, "renders")
os.makedirs(RENDERS, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(WIP, "01_nuvo_built.blend"))
scene = bpy.context.scene
arm = bpy.data.objects["NuvoRig"]

scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.0

for o in list(scene.objects):
    if o.type in ('LIGHT', 'CAMERA'):
        bpy.data.objects.remove(o, do_unlink=True)

def add_sun(name, energy, direction_vec, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(6)
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction_vec).normalized().to_track_quat('-Z', 'Y').to_euler()
    return ob

# Dramatic Cinematic Lighting:
add_sun("Key_Sun", 2.8, (-0.55, 0.65, -0.72), (1.0, 0.99, 0.98))
add_sun("Rim_Sun", 3.4, (0.25, -0.88, -0.32), (0.85, 0.92, 1.0))
add_sun("Fill_Sun", 0.30, (0.75, 0.35, -0.25), (0.72, 0.80, 0.95))

cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 52.0
cam_data.clip_start = 0.05
cam_data.clip_end = 100.0
cam = bpy.data.objects.new("MainCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target, lens=52.0):
    cam.location = Vector(loc)
    cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()

def set_world(mode="dark"):
    w = bpy.data.worlds.new("W_" + mode)
    scene.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); out.location = (700, 0)
    lp = nt.nodes.new('ShaderNodeLightPath'); lp.location = (-200, 260)
    bg_lit = nt.nodes.new('ShaderNodeBackground'); bg_lit.location = (180, -140)
    # Keep ambient world lighting dark & dramatic in BOTH modes so heavy dark shaders never wash out!
    bg_lit.inputs['Color'].default_value = (0.015, 0.018, 0.028, 1.0)
    bg_lit.inputs['Strength'].default_value = 0.6

    bg_cam = nt.nodes.new('ShaderNodeBackground'); bg_cam.location = (180, 120)
    if mode == "dark":
        tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-560, 120)
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-360, 120)
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-100, 120)
        cr = ramp.color_ramp
        cr.interpolation = 'EASE'
        cr.elements[0].position = 0.0;  cr.elements[0].color = (0.008, 0.011, 0.020, 1)
        cr.elements[1].position = 0.52; cr.elements[1].color = (0.036, 0.045, 0.072, 1)
        e2 = cr.elements.new(1.0);      e2.color = (0.006, 0.008, 0.016, 1)
        nt.links.new(tc.outputs['Window'], sep.inputs['Vector'])
        nt.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bg_cam.inputs['Color'])
        bg_cam.inputs['Strength'].default_value = 1.0
    else:
        bg_cam.inputs['Color'].default_value = (0.84, 0.86, 0.90, 1.0)
        bg_cam.inputs['Strength'].default_value = 1.0

    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (460, 0)
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(bg_lit.outputs['Background'], mix.inputs[1])
    nt.links.new(bg_cam.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    scene.render.film_transparent = False

def set_action(name, frame=1):
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    try:
        arm.animation_data.action_slot = act.slots[0]
    except Exception:
        pass
    scene.frame_set(frame)

def render_shot(path, w, h):
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", path, flush=True)

set_action("Nuvo_Stance", 1)

# 1) DARK CINEMATIC HERO (1280x1600) — slightly elevated camera matching Johnny's photo
set_world("dark")
aim_cam(loc=(-0.85, -4.45, 1.72), target=(0.0, 0.0, 1.10), lens=52.0)
render_shot(os.path.join(RENDERS, "hero_dark.png"), 1280, 1600)

# 2) HEAD / VISOR / SCARF / HAND CLOSE-UP (1280x1280, dark cinematic)
aim_cam(loc=(-0.45, -2.15, 1.66), target=(-0.08, 0.0, 1.54), lens=62.0)
render_shot(os.path.join(RENDERS, "closeup_head_visor.png"), 1280, 1280)

# 3) LIGHT HERO (1280x1600)
set_world("light")
aim_cam(loc=(-0.85, -4.45, 1.72), target=(0.0, 0.0, 1.10), lens=52.0)
render_shot(os.path.join(RENDERS, "hero_light.png"), 1280, 1600)

# 4) 4 STANDARD VIEWS (1024x1024, light backdrop)
views = [
    ("view_front.png",    (0.0, -4.5, 1.15), (0.0, 0.0, 1.10)),
    ("view_3quarter.png", (-2.9, -3.5, 1.45), (0.0, 0.0, 1.10)),
    ("view_side.png",     (-4.5, 0.0, 1.15), (0.0, 0.0, 1.10)),
    ("view_back.png",     (0.0,  4.5, 1.15), (0.0, 0.0, 1.10)),
]
for fname, loc, tgt in views:
    aim_cam(loc, tgt, lens=55.0)
    render_shot(os.path.join(RENDERS, fname), 1024, 1024)
