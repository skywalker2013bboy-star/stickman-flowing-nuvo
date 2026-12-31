"""Build Flowing Nuvō: Blue Scarf Stickman + GS Ghost Fusion Super Flow State."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

ROOT = "/workspace/characters/flowing-nuvo"
WIP = os.path.join(ROOT, "wip")
os.makedirs(WIP, exist_ok=True)

STICKMAN_BLEND = "/workspace/characters/blue-scarf-stickman/models/blue_scarf_stickman.blend"
HANDS_BLEND = "/workspace/characters/blue-scarf-stickman/first_person/blue_scarf_stickman_fp_hands.blend"

bpy.ops.wm.open_mainfile(filepath=STICKMAN_BLEND)
scene = bpy.context.scene

for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)

for name in ("Mouth", "HandBall"):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)

arm = bpy.data.objects["StickmanRig"]
arm.name = "NuvoRig"
arm.data.name = "NuvoRig"
if arm.animation_data:
    arm.animation_data_clear()

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------
# 1. APPEND & ATTACH ARTICULATED WHITE HANDS (1.5x HEROIC SCALE)
# ------------------------------------------------------------------
with bpy.data.libraries.load(HANDS_BLEND, link=False) as (data_from, data_to):
    data_to.objects = ["Hand.L", "Hand.R", "StickmanHandsRig"]

for ob in data_to.objects:
    if ob is not None and ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)

bpy.context.view_layer.update()

hrig = bpy.data.objects["StickmanHandsRig"]
hand_L = bpy.data.objects["Hand.L"]
hand_R = bpy.data.objects["Hand.R"]

src_bones = {}
for b in hrig.data.bones:
    src_bones[b.name] = (
        hrig.matrix_world @ b.head_local.copy(),
        hrig.matrix_world @ b.tail_local.copy(),
        b.parent.name if b.parent else None,
    )

forearm_R_tail = arm.matrix_world @ arm.data.bones["forearm.R"].tail_local.copy()
forearm_L_tail = arm.matrix_world @ arm.data.bones["forearm.L"].tail_local.copy()
forearm_R_dir = (forearm_R_tail - (arm.matrix_world @ arm.data.bones["forearm.R"].head_local)).normalized()
forearm_L_dir = (forearm_L_tail - (arm.matrix_world @ arm.data.bones["forearm.L"].head_local)).normalized()

HAND_SCALE = 1.62  # ~1.5x larger so all 5 articulated fingers read clearly in full-body shots!

def build_hand_transform(side):
    wrist_src = src_bones[f"wrist.{side}"][0]
    if side == "R":
        x_axis = Vector((0.0, 1.0, 0.0))
        y_axis = forearm_R_dir.copy()
        z_axis = x_axis.cross(y_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        target_wrist = forearm_R_tail - forearm_R_dir * 0.025
    else:
        x_axis = Vector((0.0, -1.0, 0.0))
        y_axis = forearm_L_dir.copy()
        z_axis = x_axis.cross(y_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        target_wrist = forearm_L_tail - forearm_L_dir * 0.025

    rot = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
    T = Matrix.Translation(target_wrist) @ rot @ Matrix.Scale(HAND_SCALE, 4) @ Matrix.Translation(-wrist_src)
    return T, z_axis

T_R, z_R = build_hand_transform("R")
T_L, z_L = build_hand_transform("L")

for ob, T, side, ftail in ((hand_R, T_R, "R", forearm_R_tail), (hand_L, T_L, "L", forearm_L_tail)):
    mw = ob.matrix_world.copy()
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.data.transform(T @ mw)
    ob.data.update()
    pts = [v.co for v in ob.data.vertices]
    center = sum(pts, Vector((0, 0, 0))) / len(pts)
    dist = (center - ftail).length
    print(f"Hand.{side} center={tuple(round(c,3) for c in center)} dist_to_wrist={dist:.3f}")
    assert dist < 0.35, f"Hand.{side} transform off! dist={dist}"
    for m in ob.modifiers:
        if m.type == 'ARMATURE':
            m.object = arm
        elif m.type == 'SOLIDIFY':
            m.thickness = 0.0095
    ob.parent = arm

# Reassign Body's old hand.L / hand.R vertex groups to wrist.L / wrist.R so wrists deform cleanly!
body_ob = bpy.data.objects["Body"]
for side in ("L", "R"):
    vg = body_ob.vertex_groups.get(f"hand.{side}")
    if vg:
        vg.name = f"wrist.{side}"

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones

for old_name in ("hand.L", "hand.R"):
    if old_name in eb:
        eb.remove(eb[old_name])

finger_prefixes = ["wrist", "thumb_01", "thumb_02", "thumb_03",
                   "index_01", "index_02", "index_03",
                   "middle_01", "middle_02", "middle_03",
                   "ring_01", "ring_02", "ring_03",
                   "pinky_01", "pinky_02", "pinky_03"]

for side, T, z_align in (("R", T_R, z_R), ("L", T_L, z_L)):
    for pref in finger_prefixes:
        bname = f"{pref}.{side}"
        h_src, t_src, p_src = src_bones[bname]
        b = eb.new(bname)
        b.head = T @ h_src
        b.tail = T @ t_src
        b.align_roll(z_align)
        b.use_deform = True
    for pref in finger_prefixes:
        bname = f"{pref}.{side}"
        _, _, p_src = src_bones[bname]
        if pref == "wrist":
            eb[bname].parent = eb[f"forearm.{side}"]
            eb[bname].use_connect = False
        elif p_src in eb:
            eb[bname].parent = eb[p_src]
            eb[bname].use_connect = False

aura_bone = eb.new("aura")
aura_bone.head = Vector((0.0, 0.0, 0.05))
aura_bone.tail = Vector((0.0, 0.0, 0.95))
aura_bone.parent = eb["hips"]
aura_bone.use_deform = True

bpy.ops.object.mode_set(mode='OBJECT')
bpy.data.objects.remove(hrig, do_unlink=True)

# ------------------------------------------------------------------
# 2. BIGGER, LOWER, WRAP-AROUND SERIOUS GS GHOST VISOR & EYES
# ------------------------------------------------------------------
HEAD_CENTER = Vector((0.0, 0.0, 1.72))
HEAD_RADIUS = 0.40

def sph_pt(az_deg, el_deg, r):
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    x = r * math.cos(el) * math.sin(az)
    y = -r * math.cos(el) * math.cos(az)
    z = r * math.sin(el)
    return HEAD_CENTER + Vector((x, y, z))

# Centered lower on the face (el_base = -8.5 deg) and wider wrap-around (half_w = 51 deg, half_h = 16.5 deg)!
VISOR_W = 51.0
VISOR_H = 16.5
VISOR_EL = -8.5

def visor_boundary(t, half_w=VISOR_W, half_h=VISOR_H, corner_exp=3.6, brow_dip=2.2):
    ct = math.cos(t)
    st = math.sin(t)
    sx = math.copysign(abs(ct) ** (2.0 / corner_exp), ct)
    sy = math.copysign(abs(st) ** (2.0 / corner_exp), st)
    az = half_w * sx
    el = VISOR_EL + half_h * sy
    if sy > 0:
        # Sleek serious focused brow angle at center
        center_factor = math.exp(-((az / 22.0) ** 2))
        el -= brow_dip * sy * center_factor
    return az, el

def build_visor_assembly():
    bm = bmesh.new()
    segs = 72
    rings_spec = [
        (1.06, 0.002),
        (1.04, 0.020),
        (0.99, 0.033),
        (0.91, 0.035),
        (0.86, 0.025),
        (0.84, 0.016),
    ]
    rings = []
    for scale_f, r_off in rings_spec:
        ring = []
        for i in range(segs):
            t = 2.0 * math.pi * i / segs
            az, el = visor_boundary(t, half_w=VISOR_W * scale_f, half_h=VISOR_H * scale_f)
            notch = 0.0
            if abs(math.cos(t)) > 0.94 and scale_f > 0.95:
                notch = -0.0035 * ((abs(math.cos(t)) - 0.94) / 0.06)
            ring.append(bm.verts.new(sph_pt(az, el, HEAD_RADIUS + r_off + notch)))
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Nuvo_Visor_Frame")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    ob_frame = bpy.data.objects.new("Nuvo_Visor_Frame", mesh)
    scene.collection.objects.link(ob_frame)

    # Inner recessed curved visor screen
    bm = bmesh.new()
    nu, nv = 40, 16
    grid = []
    for iv in range(nv + 1):
        fv = iv / nv
        if iv == 0:
            grid.append([bm.verts.new(sph_pt(0.0, VISOR_EL, HEAD_RADIUS + 0.0175))])
        else:
            row = []
            for iu in range(nu):
                t = 2.0 * math.pi * iu / nu
                az, el = visor_boundary(t, half_w=VISOR_W * 0.86 * fv, half_h=VISOR_H * 0.86 * fv)
                row.append(bm.verts.new(sph_pt(az, el, HEAD_RADIUS + 0.0175)))
            grid.append(row)
    c_vert = grid[0][0]
    for iu in range(nu):
        ju = (iu + 1) % nu
        bm.faces.new((c_vert, grid[1][iu], grid[1][ju]))
    for iv in range(1, nv):
        for iu in range(nu):
            ju = (iu + 1) % nu
            bm.faces.new((grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][ju], grid[iv][ju]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_scr = bpy.data.meshes.new("Nuvo_Visor_Screen")
    bm.to_mesh(mesh_scr); bm.free()
    for p in mesh_scr.polygons: p.use_smooth = True
    ob_scr = bpy.data.objects.new("Nuvo_Visor_Screen", mesh_scr)
    scene.collection.objects.link(ob_scr)

    # Crisp glossy white/silver bezel trim highlight
    bm = bmesh.new()
    r0, r1 = [], []
    for i in range(segs):
        t = 2.0 * math.pi * i / segs
        az0, el0 = visor_boundary(t, half_w=VISOR_W * 0.925, half_h=VISOR_H * 0.925)
        az1, el1 = visor_boundary(t, half_w=VISOR_W * 0.962, half_h=VISOR_H * 0.962)
        r0.append(bm.verts.new(sph_pt(az0, el0, HEAD_RADIUS + 0.0365)))
        r1.append(bm.verts.new(sph_pt(az1, el1, HEAD_RADIUS + 0.0365)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_rim = bpy.data.meshes.new("Nuvo_Visor_Rim")
    bm.to_mesh(mesh_rim); bm.free()
    for p in mesh_rim.polygons: p.use_smooth = True
    ob_rim = bpy.data.objects.new("Nuvo_Visor_Rim", mesh_rim)
    scene.collection.objects.link(ob_rim)

    for ob in (ob_frame, ob_scr, ob_rim):
        vg = ob.vertex_groups.new(name="head")
        vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
        mod = ob.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm
        ob.parent = arm
    return ob_frame, ob_scr, ob_rim

ob_visor_frame, ob_visor_scr, ob_visor_rim = build_visor_assembly()

# ------------------------------------------------------------------
# 3. BRIGHT GLOWING FLOW-STATE EYES WITH 5 SHAPE KEYS
# ------------------------------------------------------------------
def eye_shape_point(side_sign, u_ring, v_ang, mode="FlowFocus"):
    base_az = side_sign * 17.5
    base_el = VISOR_EL - 0.3
    ca, sa = math.cos(v_ang), math.sin(v_ang)
    if mode == "FlowFocus":
        rx, ry = 10.6, 3.85
        px = rx * ca
        py = ry * sa * (0.70 + 0.30 * (1.0 - ca * ca))
        if py > 0: py *= 0.84
        tilt = math.radians(-8.5 * side_sign)
    elif mode == "FlowCalm":
        rx, ry = 10.2, 2.3
        px = rx * ca
        py = ry * sa - 1.0 * (1.0 - ca * ca)
        tilt = math.radians(-2.5 * side_sign)
    elif mode == "FlowIntense":
        rx, ry = 11.4, 2.45
        px = rx * ca
        py = ry * sa * (0.64 + 0.36 * (1.0 - ca * ca))
        if py > 0: py *= 0.76
        tilt = math.radians(-13.5 * side_sign)
    elif mode == "Blink":
        rx, ry = 10.5, 0.52
        px, py, tilt = rx * ca, ry * sa, 0.0
    elif mode == "Neutral":
        rx, ry = 6.0, 8.6
        px, py, tilt = rx * ca, ry * sa, 0.0
    else:
        px, py, tilt = 7.0 * ca, 4.5 * sa, 0.0

    rx_rot = (px * math.cos(tilt) - py * math.sin(tilt)) * u_ring
    ry_rot = (px * math.sin(tilt) + py * math.cos(tilt)) * u_ring
    return base_az + rx_rot, base_el + ry_rot

def build_eyes():
    n_ang, n_rad = 32, 4
    r_eye = HEAD_RADIUS + 0.023
    bm = bmesh.new()
    vert_meta = []
    for side_sign in (-1, 1):
        az, el = eye_shape_point(side_sign, 0.0, 0.0, "FlowFocus")
        vc = bm.verts.new(sph_pt(az, el, r_eye + 0.0012))
        vert_meta.append((side_sign, 0.0, 0.0, 0.0012))
        rings = []
        for ir in range(1, n_rad + 1):
            u = ir / n_rad
            z_bulge = 0.0012 * (1.0 - u * u)
            ring = []
            for ia in range(n_ang):
                ang = 2.0 * math.pi * ia / n_ang
                az, el = eye_shape_point(side_sign, u, ang, "FlowFocus")
                ring.append(bm.verts.new(sph_pt(az, el, r_eye + z_bulge)))
                vert_meta.append((side_sign, u, ang, z_bulge))
            rings.append(ring)
        for ia in range(n_ang):
            ja = (ia + 1) % n_ang
            bm.faces.new((vc, rings[0][ia], rings[0][ja]))
        for ir in range(n_rad - 1):
            for ia in range(n_ang):
                ja = (ia + 1) % n_ang
                bm.faces.new((rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][ja], rings[ir][ja]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Nuvo_Eyes")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("Nuvo_Eyes", mesh)
    scene.collection.objects.link(ob)

    ob.shape_key_add(name="Basis", from_mix=False)
    for key_name in ("FlowCalm", "FlowIntense", "Blink", "Neutral"):
        sk = ob.shape_key_add(name=key_name, from_mix=False)
        for idx, (side_sign, u, ang, z_bulge) in enumerate(vert_meta):
            az, el = eye_shape_point(side_sign, u, ang, key_name)
            sk.data[idx].co = sph_pt(az, el, r_eye + z_bulge)

    vg = ob.vertex_groups.new(name="head")
    vg.add(list(range(len(mesh.vertices))), 1.0, 'REPLACE')
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    ob.parent = arm
    return ob

ob_eyes = build_eyes()

# ------------------------------------------------------------------
# 4. POLISHED VOID-BLACK SCARF WITH FLOWING LIFT + WHITE CEL AURA
# ------------------------------------------------------------------
scarf_band = bpy.data.objects["ScarfBand"]
scarf_tail = bpy.data.objects["ScarfTail"]

zs = [v.co.z for v in scarf_tail.data.vertices]
z_min, z_max = min(zs), max(zs)
for v in scarf_tail.data.vertices:
    t = max(0.0, min(1.0, (z_max - v.co.z) / max(1e-5, z_max - z_min)))
    # Smooth calm updraft drape (no jagged zigzag!)
    v.co.x += 0.11 * (t ** 1.55)
    v.co.y += 0.08 * (t ** 1.45)
    v.co.z += 0.06 * (t ** 1.75)
scarf_tail.data.update()

def make_scarf_aura(src_ob, name, offset=0.008):
    new_mesh = src_ob.data.copy()
    new_mesh.name = name
    ob = bpy.data.objects.new(name, new_mesh)
    scene.collection.objects.link(ob)
    ob.parent = arm
    for vg in src_ob.vertex_groups:
        ob.vertex_groups.new(name=vg.name)
    for v in src_ob.data.vertices:
        for g in v.groups:
            ob.vertex_groups[g.group].add([v.index], g.weight, 'REPLACE')
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    if len(ob.data.materials) > 1:
        del_faces = [f for f in bm.faces if f.material_index != 0]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context='FACES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        v.co += v.normal * offset
    bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.materials.clear()
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    return ob

ob_scarf_band_aura = make_scarf_aura(scarf_band, "ScarfBand_Aura", offset=0.008)
ob_scarf_tail_aura = make_scarf_aura(scarf_tail, "ScarfTail_Aura", offset=0.008)

# ------------------------------------------------------------------
# 5. REAL CALM WHITE MISTY FLOWING AURA (Nuvo_Aura)
#    NO solid wrap/sheet and NO zigzag!
#    Built from 44 layered organic cel-stepped misty wisp plumes & curls
#    drifting softly upward around the entire silhouette (feet -> torso -> head),
#    with procedural wispy smoke/mist noise shader (3 stepped cel opacity bands)!
# ------------------------------------------------------------------
def build_nuvo_mist_aura():
    rng = random.Random(77)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vert_flow_info = []

    def add_billow_wisp(cx, cy, z_bot, height, max_width, yaw_rad, curl_amp, curl_freq, phase, n_segs=14):
        """Add a softly curved 3D billowy mist plume (5-point curved arc cross-section -> never edge-on thin lines!)."""
        tang = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0)).normalized()
        out_n = Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0)).normalized()
        cols = 4  # 5 verts across -> curved billow!
        rows = []
        for i in range(n_segs + 1):
            t = i / n_segs
            sway = curl_amp * math.sin(t * math.pi * curl_freq + phase) * (0.30 + 0.70 * t)
            drift_out = 0.05 * (t ** 1.35)
            c = Vector((cx, cy, z_bot + t * height)) + tang * sway + out_n * drift_out
            w = max_width * (math.sin(t * math.pi) ** 0.65) * (1.0 - 0.14 * t)
            row = []
            for j in range(cols + 1):
                u = j / cols  # 0..1
                ang_arc = (u - 0.5) * math.pi * 0.72  # gentle curved C-billow
                pt = c + tang * (math.sin(ang_arc) * w * 0.55) + out_n * ((math.cos(ang_arc) - 0.7) * w * 0.45)
                v = bm.verts.new(pt)
                vert_flow_info.append((t, phase, 0.7 + 0.5 * rng.random(), v.co.copy()))
                row.append((v, u))
            rows.append(row)
        for i in range(n_segs):
            t0, t1 = i / n_segs, (i + 1) / n_segs
            for j in range(cols):
                v00, u0 = rows[i][j]
                v01, u1 = rows[i][j + 1]
                v11, _  = rows[i + 1][j + 1]
                v10, _  = rows[i + 1][j]
                f = bm.faces.new((v00, v01, v11, v10))
                for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                    loop[uv_layer].uv = uv

    # Ring 1: Low ground/ankle mist billowing gently around & behind the planted feet (14 plumes)
    for k in range(14):
        ang = 2.0 * math.pi * k / 14.0 + rng.uniform(-0.14, 0.14)
        # Keep directly in front of the legs open
        if math.sin(ang) < -0.58:
            continue
        rad = rng.uniform(0.42, 0.66)
        cx = rad * math.cos(ang)
        cy = rad * math.sin(ang) + 0.12
        z0 = rng.uniform(0.0, 0.14)
        h = rng.uniform(0.55, 0.96)
        w = rng.uniform(0.24, 0.38)
        yaw = ang + math.pi * 0.5
        add_billow_wisp(cx, cy, z0, h, w, yaw, rng.uniform(0.05, 0.10), rng.uniform(1.1, 1.7), rng.uniform(0, 6.28))

    # Ring 2: Mid-body & outer silhouette calm rising mist (16 plumes)
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0 + rng.uniform(-0.12, 0.12)
        if math.sin(ang) < -0.42:
            continue
        rad = rng.uniform(0.48, 0.76)
        cx = rad * math.cos(ang)
        cy = rad * math.sin(ang) + 0.14
        z0 = rng.uniform(0.45, 1.10)
        h = rng.uniform(0.58, 1.05)
        w = rng.uniform(0.24, 0.40)
        yaw = ang + math.pi * 0.5
        add_billow_wisp(cx, cy, z0, h, w, yaw, rng.uniform(0.05, 0.11), rng.uniform(1.2, 1.8), rng.uniform(0, 6.28))

    # Ring 3: Upper shoulder, head & crown drifting mist wisps (14 plumes, framing behind & sides of head)
    for k in range(14):
        ang = 2.0 * math.pi * k / 14.0 + rng.uniform(-0.15, 0.15)
        if math.sin(ang) < -0.25:
            continue
        rad = rng.uniform(0.50, 0.78)
        cx = rad * math.cos(ang)
        cy = rad * math.sin(ang) + 0.16
        z0 = rng.uniform(1.22, 1.78)
        h = rng.uniform(0.44, 0.80)
        w = rng.uniform(0.20, 0.34)
        yaw = ang + math.pi * 0.5
        add_billow_wisp(cx, cy, z0, h, w, yaw, rng.uniform(0.04, 0.09), rng.uniform(1.3, 1.9), rng.uniform(0, 6.28))

    # Outer delicate floating mist curls around silhouette (6 curls)
    for ox, oy, oz, oh, ow, ph in (
        (-0.82, 0.08, 1.38, 0.50, 0.20, 0.2),
        ( 0.82, 0.10, 1.48, 0.52, 0.20, 1.5),
        (-0.62, 0.20, 1.94, 0.44, 0.18, 2.7),
        ( 0.58, 0.20, 2.00, 0.46, 0.18, 3.9),
        (-0.76, 0.14, 0.58, 0.52, 0.22, 5.0),
        ( 0.74, 0.14, 0.54, 0.50, 0.22, 5.8),
    ):
        add_billow_wisp(ox, oy, oz, oh, ow, 0.0, 0.06, 1.6, ph, n_segs=12)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Nuvo_Aura")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("Nuvo_Aura", mesh)
    scene.collection.objects.link(ob)

    ob.shape_key_add(name="Basis", from_mix=False)
    for sk_name, phase_shift in (("Aura_Flow_A", 0.0), ("Aura_Flow_B", math.pi * 0.5)):
        sk = ob.shape_key_add(name=sk_name, from_mix=False)
        for idx, (tv, ph, spd, base_co) in enumerate(vert_flow_info):
            co = base_co.copy()
            sway = 0.036 * math.sin(tv * 4.5 + ph + phase_shift) * (0.25 + 0.75 * tv)
            co.x += sway * math.cos(ph)
            co.y += sway * math.sin(ph)
            co.z += 0.07 * spd * math.sin(tv * math.pi) * math.cos(phase_shift + ph * 0.3)
            sk.data[idx].co = co

    vg = ob.vertex_groups.new(name="aura")
    vg.add(list(range(len(mesh.vertices))), 1.0, 'REPLACE')
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    ob.parent = arm
    return ob

ob_aura = build_nuvo_mist_aura()

# ------------------------------------------------------------------
# 6. HEAVY DARK CINEMATIC CEL MATERIALS + MIST SHADER
# ------------------------------------------------------------------
def make_heavy_toon(name, shadow, mid, light, t1=0.50, t2=0.78, rim_color=None, rim_thresh=0.68, rim_strength=0.85, spec_strength=0.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.location = (-500, 120)
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); s2r.location = (-300, 120)
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-80, 120)
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (*shadow, 1)
    cr.elements[1].position = t1;  cr.elements[1].color = (*mid, 1)
    e2 = cr.elements.new(t2);      e2.color = (*light, 1)
    nt.links.new(dif.outputs['BSDF'], s2r.inputs['Shader'])
    nt.links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    cur_col = ramp.outputs['Color']

    if spec_strength > 0.0:
        gloss = nt.nodes.new('ShaderNodeBsdfGlossy'); gloss.location = (-500, -140)
        gloss.inputs['Color'].default_value = (1, 1, 1, 1)
        gloss.inputs['Roughness'].default_value = 0.13
        gs2r = nt.nodes.new('ShaderNodeShaderToRGB'); gs2r.location = (-300, -140)
        gramp = nt.nodes.new('ShaderNodeValToRGB'); gramp.location = (-80, -140)
        gcr = gramp.color_ramp
        gcr.interpolation = 'CONSTANT'
        gcr.elements[0].position = 0.0;  gcr.elements[0].color = (0, 0, 0, 1)
        gcr.elements[1].position = 0.50; gcr.elements[1].color = (0.74, 0.82, 0.94, 1)
        ge2 = gcr.elements.new(0.72);    ge2.color = (1.0, 1.0, 1.0, 1)
        nt.links.new(gloss.outputs['BSDF'], gs2r.inputs['Shader'])
        nt.links.new(gs2r.outputs['Color'], gramp.inputs['Fac'])
        mix_s = nt.nodes.new('ShaderNodeMix'); mix_s.data_type = 'RGBA'; mix_s.blend_type = 'SCREEN'
        mix_s.location = (220, 60)
        mix_s.inputs['Factor'].default_value = spec_strength
        nt.links.new(cur_col, mix_s.inputs[6])
        nt.links.new(gramp.outputs['Color'], mix_s.inputs[7])
        cur_col = mix_s.outputs[2]

    if rim_color is not None:
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-300, -360)
        lw.inputs['Blend'].default_value = 0.36
        rramp = nt.nodes.new('ShaderNodeValToRGB'); rramp.location = (-80, -360)
        rcr = rramp.color_ramp
        rcr.interpolation = 'CONSTANT'
        rcr.elements[0].position = 0.0;        rcr.elements[0].color = (0, 0, 0, 1)
        rcr.elements[1].position = rim_thresh; rcr.elements[1].color = (*rim_color, 1)
        nt.links.new(lw.outputs['Facing'], rramp.inputs['Fac'])
        mix_r = nt.nodes.new('ShaderNodeMix'); mix_r.data_type = 'RGBA'; mix_r.blend_type = 'SCREEN'
        mix_r.location = (440, 40)
        mix_r.inputs['Factor'].default_value = rim_strength
        nt.links.new(cur_col, mix_r.inputs[6])
        nt.links.new(rramp.outputs['Color'], mix_r.inputs[7])
        cur_col = mix_r.outputs[2]

    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (660, 0)
    nt.links.new(cur_col, emit.inputs['Color'])
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    mat.diffuse_color = (*mid, 1)
    return mat

def make_outline_mat():
    mat = bpy.data.materials.get("Outline_Black") or bpy.data.materials.new("Outline_Black")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (500, 0)
    lp = nt.nodes.new('ShaderNodeLightPath'); lp.location = (-200, 120)
    trn = nt.nodes.new('ShaderNodeBsdfTransparent'); trn.location = (0, -80)
    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (0, 80)
    emit.inputs['Color'].default_value = (0.006, 0.007, 0.010, 1.0)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (260, 0)
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs['Fac'])
    nt.links.new(emit.outputs['Emission'], mix.inputs[1])
    nt.links.new(trn.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    mat.use_backface_culling = True
    mat.diffuse_color = (0.01, 0.01, 0.01, 1)
    return mat

def make_scarf_aura_mat():
    mat = bpy.data.materials.new("Toon_Scarf_Aura")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (760, 0)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-460, 100)
    lw.inputs['Blend'].default_value = 0.52
    aramp = nt.nodes.new('ShaderNodeValToRGB'); aramp.location = (-160, 140)
    acr = aramp.color_ramp
    acr.interpolation = 'CONSTANT'
    acr.elements[0].position = 0.0;  acr.elements[0].color = (0.0, 0.0, 0.0, 1)
    acr.elements[1].position = 0.56; acr.elements[1].color = (0.58, 0.58, 0.58, 1)
    ae2 = acr.elements.new(0.74);    ae2.color = (0.96, 0.96, 0.96, 1)
    nt.links.new(lw.outputs['Facing'], aramp.inputs['Fac'])
    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (180, -80)
    emit.inputs['Color'].default_value = (0.96, 0.98, 1.0, 1.0)
    emit.inputs['Strength'].default_value = 1.85
    trn = nt.nodes.new('ShaderNodeBsdfTransparent'); trn.location = (180, 120)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (480, 20)
    nt.links.new(aramp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(trn.outputs['BSDF'], mix.inputs[1])
    nt.links.new(emit.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND'
    mat.diffuse_color = (0.96, 0.98, 1.0, 0.65)
    return mat

def make_mist_aura_mat():
    """Real calm white cel-stepped mist shader: procedural wispy smoke noise * UV feather -> 3 stepped cel bands!"""
    mat = bpy.data.materials.new("Toon_Nuvo_Aura")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (980, 0)

    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-960, 120)
    # 1) Soft UV mask across each wisp ribbon (fades to 0 at U=0, U=1, V=0, V=1 so ZERO hard polygon edges!)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-740, 280)
    nt.links.new(tc.outputs['UV'], sep.inputs['Vector'])

    # Horizontal feather: 1 - |2*u - 1|
    u_sub = nt.nodes.new('ShaderNodeMath'); u_sub.operation = 'SUBTRACT'; u_sub.location = (-520, 360)
    u_sub.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs['X'], u_sub.inputs[0])
    u_abs = nt.nodes.new('ShaderNodeMath'); u_abs.operation = 'ABSOLUTE'; u_abs.location = (-340, 360)
    nt.links.new(u_sub.outputs['Value'], u_abs.inputs[0])
    u_ramp = nt.nodes.new('ShaderNodeValToRGB'); u_ramp.location = (-160, 360)
    ucr = u_ramp.color_ramp
    ucr.interpolation = 'EASE'
    ucr.elements[0].position = 0.0;  ucr.elements[0].color = (1, 1, 1, 1)
    ucr.elements[1].position = 0.48; ucr.elements[1].color = (0, 0, 0, 1)
    nt.links.new(u_abs.outputs['Value'], u_ramp.inputs['Fac'])

    # Vertical feather: fades in from bottom (0..0.18), fades out smoothly toward top (0.65..1.0)
    v_ramp = nt.nodes.new('ShaderNodeValToRGB'); v_ramp.location = (-160, 140)
    vcr = v_ramp.color_ramp
    vcr.interpolation = 'EASE'
    vcr.elements[0].position = 0.0;  vcr.elements[0].color = (0, 0, 0, 1)
    vcr.elements[1].position = 0.18; vcr.elements[1].color = (1, 1, 1, 1)
    ve2 = vcr.elements.new(0.62);    ve2.color = (0.85, 0.85, 0.85, 1)
    ve3 = vcr.elements.new(1.0);     ve3.color = (0, 0, 0, 1)
    nt.links.new(sep.outputs['Y'], v_ramp.inputs['Fac'])

    uv_mask = nt.nodes.new('ShaderNodeMath'); uv_mask.operation = 'MULTIPLY'; uv_mask.location = (100, 260)
    nt.links.new(u_ramp.outputs['Color'], uv_mask.inputs[0])
    nt.links.new(v_ramp.outputs['Color'], uv_mask.inputs[1])

    # 2) Vertically stretched wispy smoke/mist Noise Texture in Object coordinates
    mapping = nt.nodes.new('ShaderNodeMapping'); mapping.location = (-740, -140)
    mapping.inputs['Scale'].default_value = (2.8, 2.8, 1.35)  # stretched vertically like rising mist!
    nt.links.new(tc.outputs['Object'], mapping.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.location = (-500, -140)
    noise.inputs['Scale'].default_value = 2.4
    noise.inputs['Detail'].default_value = 4.0
    noise.inputs['Roughness'].default_value = 0.55
    noise.inputs['Distortion'].default_value = 0.85  # organic swirling mist wisps!
    nt.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])

    # Combine UV feather * wispy smoke noise
    density = nt.nodes.new('ShaderNodeMath'); density.operation = 'MULTIPLY'; density.location = (280, 100)
    nt.links.new(uv_mask.outputs['Value'], density.inputs[0])
    nt.links.new(noise.outputs['Fac'], density.inputs[1])

    # 3) Stepped 3-band cel opacity ramp (calm ethereal low-to-mid mist opacity!)
    aramp = nt.nodes.new('ShaderNodeValToRGB'); aramp.location = (460, 160)
    acr = aramp.color_ramp
    acr.interpolation = 'CONSTANT'
    acr.elements[0].position = 0.0;  acr.elements[0].color = (0.0, 0.0, 0.0, 1)
    acr.elements[1].position = 0.14; acr.elements[1].color = (0.09, 0.09, 0.09, 1)  # soft outer mist
    ae2 = acr.elements.new(0.28);    ae2.color = (0.22, 0.22, 0.22, 1)              # mid calm mist
    ae3 = acr.elements.new(0.45);    ae3.color = (0.44, 0.44, 0.44, 1)              # bright mist core
    nt.links.new(density.outputs['Value'], aramp.inputs['Fac'])

    # Stepped 2-band cool-white to pure white mist tint
    cramp = nt.nodes.new('ShaderNodeValToRGB'); cramp.location = (460, -100)
    ccr = cramp.color_ramp
    ccr.interpolation = 'CONSTANT'
    ccr.elements[0].position = 0.0;  ccr.elements[0].color = (0.80, 0.88, 1.0, 1)
    ccr.elements[1].position = 0.34; ccr.elements[1].color = (0.98, 0.99, 1.0, 1)
    nt.links.new(density.outputs['Value'], cramp.inputs['Fac'])

    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (680, -80)
    emit.inputs['Strength'].default_value = 1.55
    nt.links.new(cramp.outputs['Color'], emit.inputs['Color'])

    trn = nt.nodes.new('ShaderNodeBsdfTransparent'); trn.location = (680, 100)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (840, 20)
    nt.links.new(aramp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(trn.outputs['BSDF'], mix.inputs[1])
    nt.links.new(emit.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND'
    mat.diffuse_color = (0.94, 0.97, 1.0, 0.45)
    return mat

def make_eye_mat():
    mat = bpy.data.materials.new("Toon_Eye_FlowWhite")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (500, 0)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-260, 0)
    lw.inputs['Blend'].default_value = 0.35
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-40, 0)
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0;  cr.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr.elements[1].position = 0.66; cr.elements[1].color = (0.85, 0.93, 1.0, 1.0)
    emit = nt.nodes.new('ShaderNodeEmission'); emit.location = (240, 0)
    emit.inputs['Strength'].default_value = 3.2  # crisp bright flow-state glow!
    nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], emit.inputs['Color'])
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    mat.diffuse_color = (1.0, 1.0, 1.0, 1.0)
    return mat

mat_outline = make_outline_mat()
mat_body = make_heavy_toon(
    "Toon_DarkBody",
    shadow=(0.014, 0.016, 0.024), mid=(0.068, 0.075, 0.098), light=(0.165, 0.180, 0.225),
    t1=0.52, t2=0.80, rim_color=(0.82, 0.89, 1.0), rim_thresh=0.70, rim_strength=0.82,
)
mat_white = make_heavy_toon(
    "Toon_DarkCinematic_White",
    shadow=(0.28, 0.32, 0.42), mid=(0.74, 0.78, 0.85), light=(0.99, 0.995, 1.0),
    t1=0.46, t2=0.72, rim_color=(1.0, 1.0, 1.0), rim_thresh=0.72, rim_strength=0.72,
)
mat_scarf = make_heavy_toon(
    "Toon_VoidBlack_Scarf",
    shadow=(0.006, 0.007, 0.011), mid=(0.024, 0.028, 0.040), light=(0.088, 0.102, 0.135),
    t1=0.48, t2=0.78, rim_color=(1.0, 1.0, 1.0), rim_thresh=0.60, rim_strength=0.98, spec_strength=0.92,
)
# Higher-contrast obsidian visor band!
mat_visor_frame = make_heavy_toon(
    "Toon_Visor_Obsidian",
    shadow=(0.004, 0.005, 0.008), mid=(0.022, 0.026, 0.038), light=(0.095, 0.11, 0.155),
    t1=0.46, t2=0.76, rim_color=(0.90, 0.95, 1.0), rim_thresh=0.66, rim_strength=0.80, spec_strength=0.88,
)
mat_visor_scr = make_heavy_toon(
    "Toon_Visor_Screen",
    shadow=(0.002, 0.003, 0.005), mid=(0.008, 0.010, 0.015), light=(0.030, 0.036, 0.052),
    t1=0.58, t2=0.86, spec_strength=0.42,
)
mat_visor_trim = make_heavy_toon(
    "Toon_Visor_Trim",
    shadow=(0.60, 0.68, 0.80), mid=(0.92, 0.96, 1.0), light=(1.0, 1.0, 1.0),
    t1=0.30, t2=0.60,
)
mat_eye = make_eye_mat()
mat_scarf_aura = make_scarf_aura_mat()
mat_nuvo_aura = make_mist_aura_mat()

def set_mats(ob, primary, outline=None):
    if len(ob.data.materials) >= 2 and outline is not None:
        ob.data.materials[0] = primary
        ob.data.materials[1] = outline
    else:
        ob.data.materials.clear()
        ob.data.materials.append(primary)
        if outline is not None:
            ob.data.materials.append(outline)

set_mats(bpy.data.objects["Body"], mat_body, mat_outline)
set_mats(bpy.data.objects["Head"], mat_white, mat_outline)
set_mats(hand_L, mat_white, mat_outline)
set_mats(hand_R, mat_white, mat_outline)
set_mats(scarf_band, mat_scarf, mat_outline)
set_mats(scarf_tail, mat_scarf)
set_mats(ob_scarf_band_aura, mat_scarf_aura)
set_mats(ob_scarf_tail_aura, mat_scarf_aura)
set_mats(ob_visor_frame, mat_visor_frame)
set_mats(ob_visor_scr, mat_visor_scr)
set_mats(ob_visor_rim, mat_visor_trim)
set_mats(ob_eyes, mat_eye)
set_mats(ob_aura, mat_nuvo_aura)

for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)

# ------------------------------------------------------------------
# 7. EXACT REFERENCE STANCE & ANIMATIONS (PLANTED FEET + RAISED PALM-OUT HAND)
# ------------------------------------------------------------------
def clear_pose():
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)

def rot_local(name, rx=0, ry=0, rz=0):
    pb = arm.pose.bones.get(name)
    if pb:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))

def rot_world(name, wx=0, wy=0, wz=0):
    pb = arm.pose.bones.get(name)
    if not pb:
        return
    R_w = Euler((math.radians(wx), math.radians(wy), math.radians(wz)), 'XYZ').to_matrix()
    B = pb.bone.matrix_local.to_3x3()
    R_loc = B.transposed() @ R_w @ B
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = R_loc.to_euler('XYZ')

def loc_world(name, wx=0, wy=0, wz=0):
    pb = arm.pose.bones.get(name)
    if not pb:
        return
    B = pb.bone.matrix_local.to_3x3()
    pb.location = B.transposed() @ Vector((wx, wy, wz))

def aim_bone_world(bname, target_dir_world, desired_z_world=None):
    """Orient bone +Y along target_dir_world, and optionally align bone +Z toward desired_z_world."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bname]
    y_dir = Vector(target_dir_world).normalized()
    if desired_z_world is not None:
        z_proj = Vector(desired_z_world) - y_dir * Vector(desired_z_world).dot(y_dir)
        if z_proj.length > 1e-4:
            z_dir = z_proj.normalized()
            x_dir = y_dir.cross(z_dir).normalized()
            z_dir = x_dir.cross(y_dir).normalized()
            R_new = Matrix((x_dir, y_dir, z_dir)).transposed()
        else:
            cur_y = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
            R_new = cur_y.rotation_difference(y_dir).to_matrix() @ pb.matrix.to_3x3()
    else:
        cur_y = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
        R_new = cur_y.rotation_difference(y_dir).to_matrix() @ pb.matrix.to_3x3()

    parent_m = pb.parent.matrix.to_3x3() if pb.parent else Matrix.Identity(3)
    parent_rest = pb.parent.bone.matrix_local.to_3x3() if pb.parent else Matrix.Identity(3)
    rest_rel = parent_rest.transposed() @ pb.bone.matrix_local.to_3x3()
    M_local = rest_rel.transposed() @ parent_m.transposed() @ R_new
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = M_local.to_euler('XYZ')
    bpy.context.view_layer.update()

def key_all_pose(frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame)
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)

def set_nuvo_stance(breath=0.0):
    """
    Johnny's exact reference stance:
    - Body turned ~35 deg (3/4 martial stance), settled weight, BOTH feet planted flat on floor!
    - Right arm (viewer's left) raised beside face: elbow forward/down, forearm angled UP,
      big articulated white right hand raised beside visor, PALM OUT / fingers spread & curled!
    - Left arm (viewer's right) relaxed down at side with big open articulated hand!
    - Head turned to lock intense focused gaze straight forward!
    """
    clear_pose()
    # Settled hips, turned ~34 deg in 3/4 stance
    loc_world("hips", 0.0, 0.0, -0.055 + 0.008 * breath)
    rot_world("hips", -2, 0, -34)
    rot_world("spine", 2 - 1.2 * breath, 0, -4)
    rot_world("chest", 2 - 1.2 * breath, 0, -4)
    rot_world("neck", -2 + 0.8 * breath, 0, 16)
    rot_world("head", -4, 1, 24)  # intense gaze locked straight at camera!

    # PLANTED MARTIAL LEGS — both feet flat on ground, settled knee bend!
    # Right leg (front-left) stepped slightly forward & out, flat planted foot
    aim_bone_world("thigh.R", (-0.28, -0.30, -0.91))
    aim_bone_world("shin.R",  (-0.12,  0.10, -0.99))
    aim_bone_world("foot.R",  (-0.32, -0.94, -0.04))  # flat horizontal planted sole!

    # Left leg (back-right) stepped back & out, flat planted foot
    aim_bone_world("thigh.L", (0.28,  0.22, -0.93))
    aim_bone_world("shin.L",  (0.14,  0.32, -0.94))
    aim_bone_world("foot.L",  (0.36, -0.93, -0.04))   # flat horizontal planted sole!

    # Drop hips slightly so lowest foot sits right on Z=0.0!
    bpy.context.view_layer.update()
    z_fR = (arm.matrix_world @ arm.pose.bones["foot.R"].tail).z
    z_fL = (arm.matrix_world @ arm.pose.bones["foot.L"].tail).z
    min_z = min(z_fR, z_fL)
    if abs(min_z - 0.042) > 0.005:
        cur_h = arm.pose.bones["hips"].location.copy()
        B = arm.pose.bones["hips"].bone.matrix_local.to_3x3()
        arm.pose.bones["hips"].location = cur_h + B.transposed() @ Vector((0, 0, 0.042 - min_z))
        bpy.context.view_layer.update()

    # RIGHT ARM (viewer's left): raised beside face, PALM FACING OUT/FORWARD, fingers spread & curled!
    # Remember: Hand bone +Z is DORSUM (back of hand), -Z is PALM!
    # So desired_z_world = (+0.2, +0.9, 0.0) puts dorsum toward back (+Y) and PALM facing camera (-Y)!!
    aim_bone_world("upper_arm.R", (-0.86, -0.44, -0.26))
    aim_bone_world("forearm.R",   (-0.24, -0.28,  0.93))
    aim_bone_world("wrist.R",     (-0.12, -0.16,  0.98), desired_z_world=(0.28, 0.94, 0.12))

    # Right hand fingers: spread & slightly curled (calm martial claw, palm facing out!)
    rot_local("thumb_01.R", 22, -10, -28)
    rot_local("thumb_02.R", 18, 0, -10)
    rot_local("thumb_03.R", 14, 0, 0)
    for pref, c1, c2, c3, sp in (
        ("index",  14, 34, 24, -16),
        ("middle", 18, 38, 28,  -3),
        ("ring",   22, 42, 30,   9),
        ("pinky",  26, 44, 30,  20),
    ):
        rot_local(f"{pref}_01.R", c1, 0, sp)
        rot_local(f"{pref}_02.R", c2, 0, 0)
        rot_local(f"{pref}_03.R", c3, 0, 0)

    # LEFT ARM (viewer's right): relaxed down at side, big open articulated hand clearly visible!
    aim_bone_world("upper_arm.L", (0.52, -0.06, -0.85))
    aim_bone_world("forearm.L",   (0.32, -0.24, -0.92))
    aim_bone_world("wrist.L",     (0.26, -0.26, -0.93), desired_z_world=(0.55, 0.80, 0.18))

    rot_local("thumb_01.L", 12, 8, 16)
    rot_local("thumb_02.L", 10, 0, 6)
    rot_local("thumb_03.L", 8, 0, 0)
    for pref, c1, c2, c3, sp in (
        ("index",  10, 16, 12,  10),
        ("middle", 14, 20, 14,   2),
        ("ring",   18, 24, 16,  -5),
        ("pinky",  22, 26, 18, -12),
    ):
        rot_local(f"{pref}_01.L", c1, 0, sp)
        rot_local(f"{pref}_02.L", c2, 0, 0)
        rot_local(f"{pref}_03.L", c3, 0, 0)

    # Scarf drifting gently in calm updraft
    rot_world("scarf", 8 + 4 * breath, -12 + 3 * breath, 8)
    rot_world("scarf_tip", 12 + 5 * breath, -16 - 4 * breath, 10)

    # Aura gentle upward float
    loc_world("aura", 0.0, 0.0, 0.03 * breath)
    rot_world("aura", 0, 0, 3.5 * breath)

def make_action(name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    try:
        if not act.slots:
            act.slots.new(id_type='OBJECT', name=arm.name)
        arm.animation_data.action_slot = act.slots[0]
    except Exception:
        pass
    return act

# 1) Rest_APose
make_action("Rest_APose")
clear_pose()
key_all_pose(1)

# 2) Nuvo_Stance
make_action("Nuvo_Stance")
set_nuvo_stance(0.0)
key_all_pose(1)

# 3) Nuvo_Idle (48-frame calm breathing + scarf drift + mist flow)
make_action("Nuvo_Idle")
for f in (1, 13, 25, 37, 49):
    ph = 2.0 * math.pi * (f - 1) / 48.0
    set_nuvo_stance(math.sin(ph))
    key_all_pose(f)

# 4) Nuvo_Aura_Flow (48-frame mist aura flow loop)
make_action("Nuvo_Aura_Flow")
for f in (1, 13, 25, 37, 49):
    ph = 2.0 * math.pi * (f - 1) / 48.0
    set_nuvo_stance(0.30 * math.sin(ph))
    loc_world("aura", 0.0, 0.0, 0.05 * math.sin(ph))
    rot_world("aura", 0, 0, 8.0 * math.sin(ph))
    key_all_pose(f)

# 5) Nuvo_Strike (24-frame flowing palm strike)
make_action("Nuvo_Strike")
set_nuvo_stance(0.0); key_all_pose(1)
set_nuvo_stance(-0.5)
rot_world("hips", -3, 0, -44)
aim_bone_world("upper_arm.R", (-0.82, -0.35, -0.44))
aim_bone_world("forearm.R",   (-0.20, -0.25,  0.95))
key_all_pose(7)
set_nuvo_stance(0.8)
rot_world("hips", 4, 0, 16)
rot_world("spine", 6, 0, 10)
rot_world("head", -4, 0, -14)
aim_bone_world("upper_arm.R", (-0.18, -0.96, 0.18))
aim_bone_world("forearm.R",   (-0.08, -0.98, 0.14))
aim_bone_world("wrist.R",     ( 0.0,  -0.30, 0.95), desired_z_world=(0.0, 0.95, 0.30))
for pref in ("index", "middle", "ring", "pinky"):
    rot_local(f"{pref}_01.R", 4, 0, 0)
    rot_local(f"{pref}_02.R", 6, 0, 0)
    rot_local(f"{pref}_03.R", 4, 0, 0)
rot_world("scarf", 20, -24, 16)
rot_world("scarf_tip", 26, -28, 20)
key_all_pose(13)
set_nuvo_stance(0.0); key_all_pose(25)

if ob_aura.data.shape_keys:
    sk_id = ob_aura.data.shape_keys
    sk_id.animation_data_create()
    sk_act = bpy.data.actions.new("Nuvo_Aura_ShapeFlow")
    sk_act.use_fake_user = True
    sk_id.animation_data.action = sk_act
    try:
        if not sk_act.slots:
            sk_act.slots.new(id_type='KEY', name="Nuvo_Aura_Keys")
        sk_id.animation_data.action_slot = sk_act.slots[0]
    except Exception:
        pass
    kbA = sk_id.key_blocks["Aura_Flow_A"]
    kbB = sk_id.key_blocks["Aura_Flow_B"]
    for f in (1, 13, 25, 37, 49):
        ph = 2.0 * math.pi * (f - 1) / 48.0
        kbA.value = 0.5 + 0.5 * math.sin(ph)
        kbB.value = 0.5 + 0.5 * math.cos(ph)
        kbA.keyframe_insert(data_path="value", frame=f)
        kbB.keyframe_insert(data_path="value", frame=f)

stance_act = bpy.data.actions["Nuvo_Stance"]
arm.animation_data.action = stance_act
try:
    arm.animation_data.action_slot = stance_act.slots[0]
except Exception:
    pass
scene.frame_set(1)

total_verts = sum(len(o.data.vertices) for o in scene.objects if o.type == 'MESH')
total_polys = sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH')
print(f"BUILT FLOWING NUVO: bones={len(arm.data.bones)} meshes={sum(1 for o in scene.objects if o.type=='MESH')} verts={total_verts} polys={total_polys}")

out_blend = os.path.join(WIP, "01_nuvo_built.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("SAVED:", out_blend)
