import bpy, math, os
from mathutils import Vector

ROOT = "/workspace/characters/flowing-nuvo"
SPRITES = os.path.join(ROOT, "sprites")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "models", "flowing_nuvo.blend"))
scene = bpy.context.scene
arm = bpy.data.objects["NuvoRig"]
ob_aura = bpy.data.objects["Nuvo_Aura"]

scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 12
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.render.resolution_x = 512
scene.render.resolution_y = 512

for o in list(scene.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)

def add_sun(name, energy, rot_deg, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = color
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

add_sun("Key_Sun", 2.9, (46, 0, -40), (0.96, 0.98, 1.0))
add_sun("Rim_Sun", 3.4, (132, 0, 148), (0.92, 0.96, 1.0))
add_sun("Fill_Sun", 0.25, (65, 0, 130), (0.55, 0.65, 0.85))

cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 60
cam = bpy.data.objects.new("Cam", cam_data); scene.collection.objects.link(cam)
scene.camera = cam
cam.location = Vector((0.28, -4.55, 1.24))
cam.rotation_euler = (Vector((0.0, 0.0, 1.08)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

idle_act = bpy.data.actions["Nuvo_Idle"]
arm.animation_data.action = idle_act
try:
    arm.animation_data.action_slot = idle_act.slots[0]
except Exception:
    pass

for idx, f in enumerate((1, 13, 25, 37), start=1):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(SPRITES, f"nuvo_idle_{idx:02d}.png")
    bpy.ops.render.render(write_still=True)
print("IDLE SPRITES DONE")
