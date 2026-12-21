"""
Blender 5.2 EEVEE renderer for the street walking Santa hat test:
- Loads Art/SantaHat/SantaHat_Rigged.blend (2,997 tris, oval human-skull fit, 2K PBR, 12 bones)
- Spawns 6 pooled rigged hats (3 auto-replenishing foreground tray hats + 3 active flying/worn hats)
- Swaps cloth-only BaseColor textures (app/src/main/assets/hat_color_0..5.png) so randomized holiday
  wool colors (Crimson, Emerald, Sapphire, Purple, Gold, Rose) keep white plush fur & pom-pom pristine
- Drives all 6 hats + all 12 bones directly from production C++17 sim_cli.exe output
- Renders Disney-style magical cartoon flight VFX: glowing golden swirling pixie-dust ribbon +
  twinkling 4-point cartoon stars on flight, landing starburst poof, and tray auto-replenish pop!
"""

import json
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector

PROJECT_ROOT = Path(r"T:\PICO\圣诞")
HAT_BLEND = PROJECT_ROOT / "Art" / "SantaHat" / "SantaHat_Rigged.blend"
ASSETS_DIR = PROJECT_ROOT / "app" / "src" / "main" / "assets"
QA_DIR = PROJECT_ROOT / "QA" / "StreetHatTest"

HAT_COUNT = 6
COLOR_COUNT = 6
BONE_NAMES = [
    "hat_root",
    "brim_front", "brim_back", "brim_left", "brim_right",
    "crown_01", "crown_02", "crown_03",
    "tail_01", "tail_02", "tail_03", "pom_pom",
]

OUT_HEADER_SIZE = 32
OUT_HAT_HEADER = 12
OUT_BONE_STRIDE = 7
OUT_HAT_STRIDE = OUT_HAT_HEADER + len(BONE_NAMES) * OUT_BONE_STRIDE  # 96
OUT_EVENT = 15
OUT_EVENT_HAT = 16
OUT_REPLENISH_HAT = 17
OUT_HAT_COLOR_BASE = 18
OUT_HAT_MAGIC_BASE = 24
EVT_LANDED = 4

# Stage (glTF Y-up: +X right, +Y up, -Z forward) -> Blender (Z-up: +X right, +Y forward, +Z up)
M_S2B = Matrix((
    (1.0,  0.0,  0.0),
    (0.0,  0.0, -1.0),
    (0.0,  1.0,  0.0),
))
M_B2S = M_S2B.transposed()


def vec_s2b(x: float, y: float, z: float) -> Vector:
    return Vector((x, -z, y))


def quat_s2b(qx: float, qy: float, qz: float, qw: float) -> Quaternion:
    q_stage = Quaternion((qw, qx, qy, qz)).normalized()
    r_stage = q_stage.to_matrix()
    r_blender = M_S2B @ r_stage @ M_B2S
    return r_blender.to_quaternion().normalized()


def create_four_point_star_mesh(name: str, outer_r: float = 0.048, inner_r: float = 0.011):
    """Build a crisp 3D Disney 4-pointed sparkle star mesh facing -Y (toward camera)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    # Front/back center apexes along Y (camera looks along +Y)
    v_front = bm.verts.new((0.0, -inner_r * 0.9, 0.0))
    v_back = bm.verts.new((0.0,  inner_r * 0.9, 0.0))
    ring = []
    for k in range(8):
        ang = math.pi * 0.5 + 2.0 * math.pi * k / 8.0
        r = outer_r if (k % 2 == 0) else inner_r
        ring.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
    for k in range(8):
        a = ring[k]
        b = ring[(k + 1) % 8]
        bm.faces.new((v_front, a, b))
        bm.faces.new((v_back, b, a))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_emissive_mat(name: str, rgb, strength: float = 10.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def precompute_disney_particles(sim_lines, dt: float):
    """Simulate deterministic 3D Disney cartoon star & fairy-dust particle trajectories across all frames."""
    rng = random.Random(20261225)
    n_frames = len(sim_lines)
    particles = []  # list of dicts: spawn_f, life_f, p0(Vec3), v0(Vec3), color_idx, scale, spin0, spin_v, twinkle
    trail_histories = [[] for _ in range(HAT_COUNT)]  # per-hat recent positions during flight
    frame_ribbons = [[] for _ in range(n_frames)]     # list of polylines (list[Vector]) per frame

    for fi, out in enumerate(sim_lines):
        # 1. Track flying hats -> emit swirling Disney 4-point stars + golden pixie-dust ribbon
        for hi in range(HAT_COUNT):
            base = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            st = int(round(out[base + 0]))
            vis = out[base + 1] > 0.5
            if vis and st == 2:  # HAT_FLYING
                hp = vec_s2b(out[base + 3], out[base + 4] + 0.08, out[base + 5])
                trail_histories[hi].append((fi, hp.copy()))
                # Keep last 18 frames (~0.6s) of smooth ribbon tail
                trail_histories[hi] = [pt for pt in trail_histories[hi] if fi - pt[0] <= 18]
                # Emit 4 twinkling Disney stars + pixie-dust motes every frame of flight!
                for k in range(4):
                    ang = fi * 0.85 + k * 1.57 + rng.uniform(-0.35, 0.35)
                    rad = rng.uniform(0.03, 0.13)
                    off = Vector((math.cos(ang) * rad, rng.uniform(-0.06, 0.06), math.sin(ang) * rad))
                    vel = Vector((
                        math.cos(ang) * rng.uniform(0.18, 0.52),
                        rng.uniform(-0.18, 0.18),
                        rng.uniform(0.10, 0.45),
                    ))
                    particles.append({
                        "f0": fi,
                        "life": rng.uniform(0.42, 0.78),
                        "p0": hp + off,
                        "v0": vel,
                        "c": rng.choice([0, 0, 1, 2, 3]),  # rich gold + starlight white + fairy aqua + rose-gold
                        "scale": rng.uniform(0.55, 1.45),
                        "spin0": rng.uniform(0.0, 6.28),
                        "spinv": rng.uniform(4.0, 9.5) * rng.choice([-1.0, 1.0]),
                        "tw": rng.uniform(0.0, 6.28),
                        "kind": "star" if k < 3 else "orb",
                    })
            else:
                # Let ribbon fade out smoothly for 8 frames after landing
                trail_histories[hi] = [pt for pt in trail_histories[hi] if fi - pt[0] <= 10]

            if len(trail_histories[hi]) >= 3:
                frame_ribbons[fi].append([pt[1] for pt in trail_histories[hi]])

        # 2. Landing Disney Starburst Poof! (when hat lands on pedestrian's head)
        evt = int(round(out[OUT_EVENT]))
        evt_hat = int(round(out[OUT_EVENT_HAT]))
        if evt == EVT_LANDED and 0 <= evt_hat < HAT_COUNT:
            base = OUT_HEADER_SIZE + evt_hat * OUT_HAT_STRIDE
            hp = vec_s2b(out[base + 3], out[base + 4] + 0.06, out[base + 5])
            for k in range(22):
                ang = (2.0 * math.pi * k / 22.0) + rng.uniform(-0.15, 0.15)
                spd = rng.uniform(0.45, 1.05)
                off = Vector((math.cos(ang) * 0.11, math.sin(ang) * 0.07, rng.uniform(-0.02, 0.08)))
                vel = Vector((math.cos(ang) * spd, math.sin(ang) * spd * 0.55, rng.uniform(0.28, 0.78)))
                particles.append({
                    "f0": fi,
                    "life": rng.uniform(0.55, 0.95),
                    "p0": hp + off,
                    "v0": vel,
                    "c": rng.choice([0, 0, 1, 2, 3]),
                    "scale": rng.uniform(0.75, 1.65),
                    "spin0": rng.uniform(0.0, 6.28),
                    "spinv": rng.uniform(5.0, 11.0) * rng.choice([-1.0, 1.0]),
                    "tw": rng.uniform(0.0, 6.28),
                    "kind": "star" if (k % 3 != 0) else "orb",
                })

        # 3. Auto-Replenish Pop Sparkle! (when a brand-new random-color hat pops into the tray)
        rep_hat = int(round(out[OUT_REPLENISH_HAT]))
        if 0 <= rep_hat < HAT_COUNT:
            base = OUT_HEADER_SIZE + rep_hat * OUT_HAT_STRIDE
            hp = vec_s2b(out[base + 3], out[base + 4] + 0.08, out[base + 5])
            for k in range(14):
                ang = (2.0 * math.pi * k / 14.0) + rng.uniform(-0.2, 0.2)
                spd = rng.uniform(0.26, 0.62)
                vel = Vector((math.cos(ang) * spd, rng.uniform(-0.12, 0.12), math.sin(ang) * spd + 0.18))
                particles.append({
                    "f0": fi,
                    "life": rng.uniform(0.40, 0.70),
                    "p0": hp + Vector((math.cos(ang) * 0.06, 0.0, math.sin(ang) * 0.04)),
                    "v0": vel,
                    "c": rng.choice([0, 1, 2, 3]),
                    "scale": rng.uniform(0.55, 1.25),
                    "spin0": rng.uniform(0.0, 6.28),
                    "spinv": rng.uniform(5.5, 10.0) * rng.choice([-1.0, 1.0]),
                    "tw": rng.uniform(0.0, 6.28),
                    "kind": "star",
                })

    return particles, frame_ribbons


def main():
    meta = json.loads((QA_DIR / "test_meta.json").read_text(encoding="utf-8"))
    width = int(meta["width"])
    height = int(meta["height"])
    fps = float(meta["fps"])
    dt = 1.0 / fps
    hfov_deg = float(meta["hfov_deg"])
    eye_y = float(meta["eye_y"])
    frame_meta = meta["frames"]

    sim_lines = [
        [float(v) for v in ln.split()]
        for ln in (QA_DIR / "sim_out.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    n_frames = min(len(sim_lines), len(frame_meta))
    print(f"Rendering {n_frames} RGBA frames ({width}x{height}, hfov={hfov_deg} deg, {HAT_COUNT} pooled hats + Disney VFX)")

    bpy.ops.wm.open_mainfile(filepath=str(HAT_BLEND))
    sc = bpy.context.scene

    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)

    src_arm = bpy.data.objects["ARM_SantaHat"]
    src_mesh = bpy.data.objects["SK_SantaHat"]
    base_mat = src_mesh.data.materials[0]

    # Build 6 cloth-recolored PBR materials (keeps 2K Normal/RM maps & snow-white plush fur brim & pom-pom!)
    color_mats = []
    for c in range(COLOR_COUNT):
        mat = base_mat.copy()
        mat.name = f"M_SantaHat_Color_{c}"
        tex_path = ASSETS_DIR / f"hat_color_{c}.png"
        if tex_path.exists():
            img = bpy.data.images.load(str(tex_path), check_existing=True)
            img.colorspace_settings.name = "sRGB"
            # Swap ONLY the Base Color image node (connected to Principled BSDF Base Color)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and bsdf.inputs["Base Color"].is_linked:
                src_node = bsdf.inputs["Base Color"].links[0].from_node
                if src_node.type == "TEX_IMAGE":
                    src_node.image = img
        color_mats.append(mat)

    # Spawn 6 independent pooled rigged Santa hats (unique mesh data per hat so material swaps don't collide!)
    hat_rigs = []
    for i in range(HAT_COUNT):
        if i == 0:
            arm = src_arm
            mesh = src_mesh
        else:
            arm = src_arm.copy()
            arm.data = src_arm.data.copy()
            arm.name = f"ARM_SantaHat_{i}"
            mesh = src_mesh.copy()
            mesh.data = src_mesh.data.copy()
            mesh.name = f"SK_SantaHat_{i}"
            mesh.parent = arm
            for mod in mesh.modifiers:
                if mod.type == "ARMATURE":
                    mod.object = arm
            sc.collection.objects.link(arm)
            sc.collection.objects.link(mesh)

        arm.rotation_mode = "QUATERNION"
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        hat_rigs.append((arm, mesh))

    bone_rest_rot = {bn: src_arm.data.bones[bn].matrix_local.to_3x3() for bn in BONE_NAMES}

    # Anatomical oval cranium Holdout occluder (masks hollow underside cleanly behind wearer's forehead)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=28, ring_count=18)
    head_occluder = bpy.context.active_object
    head_occluder.name = "HeadHoldoutOccluder"
    head_occluder.rotation_mode = "QUATERNION"
    holdout_mat = bpy.data.materials.new("M_HeadHoldout")
    hnt = holdout_mat.node_tree
    hnt.nodes.clear()
    h_out = hnt.nodes.new("ShaderNodeOutputMaterial")
    h_node = hnt.nodes.new("ShaderNodeHoldout")
    hnt.links.new(h_node.outputs["Holdout"], h_out.inputs["Surface"])
    head_occluder.data.materials.append(holdout_mat)
    head_occluder.visible_shadow = False

    # Build Disney Magic VFX pool: 72 4-point cartoon stars + 28 glowing fairy-dust orbs + glowing ribbon curve!
    star_mesh = create_four_point_star_mesh("DisneyFourStar", outer_r=0.056, inner_r=0.013)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, segments=10, ring_count=8)
    orb_src = bpy.context.active_object
    orb_mesh = orb_src.data
    bpy.data.objects.remove(orb_src, do_unlink=True)

    disney_mats = [
        make_emissive_mat("M_DisneyGold",  (1.00, 0.78, 0.12), strength=1.45),
        make_emissive_mat("M_DisneyWhite", (1.00, 0.97, 0.80), strength=1.55),
        make_emissive_mat("M_DisneyAqua",  (0.28, 0.88, 1.00), strength=1.45),
        make_emissive_mat("M_DisneyRose",  (1.00, 0.45, 0.78), strength=1.45),
    ]
    ribbon_mat = make_emissive_mat("M_DisneyRibbon", (1.00, 0.78, 0.18), strength=1.45)

    star_pool = []
    for k in range(72):
        obj = bpy.data.objects.new(f"DisneyStar_{k}", star_mesh.copy())
        obj.data.materials.append(disney_mats[0])
        obj.visible_shadow = False
        obj.hide_render = True
        sc.collection.objects.link(obj)
        star_pool.append(obj)

    orb_pool = []
    for k in range(28):
        obj = bpy.data.objects.new(f"DisneyOrb_{k}", orb_mesh.copy())
        obj.data.materials.append(disney_mats[0])
        obj.visible_shadow = False
        obj.hide_render = True
        sc.collection.objects.link(obj)
        orb_pool.append(obj)

    # Tapered glowing fairy-dust ribbon object (rebuilt per flying frame)
    ribbon_curve = bpy.data.curves.new("DisneyRibbonCurve", type="CURVE")
    ribbon_curve.dimensions = "3D"
    ribbon_curve.bevel_depth = 0.015
    ribbon_curve.bevel_resolution = 4
    ribbon_obj = bpy.data.objects.new("DisneyRibbon", ribbon_curve)
    ribbon_obj.data.materials.append(ribbon_mat)
    ribbon_obj.visible_shadow = False
    ribbon_obj.hide_render = True
    sc.collection.objects.link(ribbon_obj)

    # Precompute all Disney magic star trajectories & ribbon polylines deterministically
    particles, frame_ribbons = precompute_disney_particles(sim_lines, dt)

    # Setup Camera matching Stage pinhole camera at (0, eye_y, 0) looking down -Z_stage (+Y_blender)
    cam_data = bpy.data.cameras.new("StreetCam")
    cam_data.lens_unit = "FOV"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.angle = math.radians(hfov_deg)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("StreetCam", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj
    cam_obj.location = Vector((0.0, 0.0, eye_y))
    cam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)

    # Daylight street lighting
    sun_data = bpy.data.lights.new("StreetSun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.97, 0.93)
    sun_obj = bpy.data.objects.new("StreetSun", sun_data)
    sc.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(15.0), math.radians(-35.0))

    fill_data = bpy.data.lights.new("SkyFill", type="SUN")
    fill_data.energy = 1.15
    fill_data.color = (0.82, 0.90, 1.0)
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new("SkyFill", fill_data)
    sc.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(-30.0), math.radians(-20.0), math.radians(140.0))

    world = bpy.data.worlds.new("StreetSky")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1.0)
        bg.inputs[1].default_value = 0.48

    sc.render.engine = "BLENDER_EEVEE"
    sc.render.film_transparent = True
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 16

    frames_dir = QA_DIR / "hat_rgba"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()

    only_frames = None
    if "--frames" in sys.argv:
        idx_arg = sys.argv.index("--frames") + 1
        if idx_arg < len(sys.argv):
            only_frames = {int(x) for x in sys.argv[idx_arg].split(",") if x.strip()}

    for fi in range(n_frames):
        if only_frames is not None and fi not in only_frames:
            continue
        out = sim_lines[fi]
        fm = frame_meta[fi]

        active_worn_hat = -1
        active_flying_hat = -1

        for hi in range(HAT_COUNT):
            arm, mesh = hat_rigs[hi]
            base = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            st = int(round(out[base + 0]))
            vis = out[base + 1] > 0.5
            arm.hide_render = not vis
            mesh.hide_render = not vis
            if not vis:
                continue

            if st == 3:
                active_worn_hat = hi
            elif st == 2:
                active_flying_hat = hi

            # Apply randomized holiday cloth color texture (white fur brim & pom-pom preserved!)
            cid = max(0, min(COLOR_COUNT - 1, int(round(out[OUT_HAT_COLOR_BASE + hi]))))
            if mesh.data.materials[0] != color_mats[cid]:
                mesh.data.materials[0] = color_mats[cid]

            arm.location = vec_s2b(out[base + 3], out[base + 4], out[base + 5])
            arm.rotation_quaternion = quat_s2b(out[base + 6], out[base + 7], out[base + 8], out[base + 9])
            s = out[base + 10]
            arm.scale = Vector((s, s, s))

            b_base = base + OUT_HAT_HEADER
            for bi, bname in enumerate(BONE_NAMES):
                pb = arm.pose.bones[bname]
                bo = b_base + bi * OUT_BONE_STRIDE
                dp_b = vec_s2b(out[bo + 0], out[bo + 1], out[bo + 2])
                dq_b = quat_s2b(out[bo + 3], out[bo + 4], out[bo + 5], out[bo + 6])

                rest_r = bone_rest_rot[bname]
                inv_r = rest_r.transposed()
                pb.location = inv_r @ dp_b
                local_rot_m = inv_r @ dq_b.to_matrix() @ rest_r
                pb.rotation_quaternion = local_rot_m.to_quaternion().normalized()

        # Position anatomical oval cranium holdout occluder inside active worn/landing hat
        t0 = fm.get("target")
        show_occluder = (active_worn_hat >= 0) or (active_flying_hat >= 0 and t0 is not None and t0.get("in_frame", False))
        head_occluder.hide_render = not show_occluder
        if show_occluder:
            if active_worn_hat >= 0:
                hb = OUT_HEADER_SIZE + active_worn_hat * OUT_HAT_STRIDE
                h_loc = vec_s2b(out[hb + 3], out[hb + 4], out[hb + 5])
                h_rot = quat_s2b(out[hb + 6], out[hb + 7], out[hb + 8], out[hb + 9])
                hs = out[hb + 10]
                b0 = hb + OUT_HAT_HEADER
                root_dp_b = vec_s2b(out[b0 + 0], out[b0 + 1], out[b0 + 2]) * hs
            else:
                tp = t0["pos"]
                tq = t0["quat"]
                h_loc = vec_s2b(tp[0], tp[1], tp[2])
                h_rot = quat_s2b(tq[0], tq[1], tq[2], tq[3])
                hs = float(t0.get("scale", 0.97))
                root_dp_b = Vector((0.0, 0.0, 0.0))
            local_skull_offset = Vector((0.0, 0.016 * hs, -0.044 * hs)) + root_dp_b
            head_occluder.location = h_loc + h_rot @ local_skull_offset
            head_occluder.rotation_quaternion = h_rot
            head_occluder.scale = Vector((0.088 * hs, 0.114 * hs, 0.112 * hs))

        # Update Disney golden swirling pixie-dust ribbon (silky NURBS curve!)
        ribbons = frame_ribbons[fi]
        ribbon_curve.splines.clear()
        if ribbons:
            ribbon_obj.hide_render = False
            for poly in ribbons:
                sp = ribbon_curve.splines.new("NURBS")
                sp.points.add(len(poly) - 1)
                sp.use_endpoint_u = True
                sp.order_u = min(4, len(poly))
                n_pts = len(poly)
                for pi, pt in enumerate(poly):
                    u_r = pi / max(1, n_pts - 1)
                    # Smooth Tinker-Bell S-swirl around the flight arc
                    swirl = 0.028 * math.sin(u_r * 7.5 - fi * 0.38) * (1.0 - 0.35 * u_r)
                    sp.points[pi].co = (pt.x + swirl, pt.y, pt.z + swirl * 0.6, 1.0)
                    # Taper gracefully from delicate tip at tail to luminous golden stream behind hat
                    sp.points[pi].radius = 0.06 + 0.94 * (u_r ** 1.25)
        else:
            ribbon_obj.hide_render = True

        # Update Disney twinkling 4-point cartoon stars & fairy-dust orbs for frame fi
        s_idx = 0
        o_idx = 0
        for p in particles:
            age = (fi - p["f0"]) * dt
            if age < 0.0 or age >= p["life"]:
                continue
            u = age / p["life"]
            # Gentle fairy-dust air drag & soft magical float downward
            damp = (1.0 - math.exp(-2.4 * age)) / 2.4
            pos = p["p0"] + p["v0"] * damp + Vector((0.0, 0.0, -0.35 * age * age))
            # Crisp cartoony pop-in & twinkle fade!
            env = (u / 0.15) if u < 0.15 else max(0.0, 1.0 - (u - 0.15) / 0.85)
            twinkle = 0.62 + 0.38 * math.sin(age * 26.0 + p["tw"])
            sc_v = max(0.001, p["scale"] * env * twinkle)
            rot_y = p["spin0"] + p["spinv"] * age

            if p["kind"] == "star" and s_idx < len(star_pool):
                obj = star_pool[s_idx]
                s_idx += 1
                obj.hide_render = False
                obj.location = pos
                obj.rotation_euler = (0.0, rot_y, 0.0)
                obj.scale = Vector((sc_v, sc_v, sc_v))
                obj.data.materials[0] = disney_mats[p["c"]]
            elif p["kind"] == "orb" and o_idx < len(orb_pool):
                obj = orb_pool[o_idx]
                o_idx += 1
                obj.hide_render = False
                obj.location = pos
                obj.scale = Vector((sc_v, sc_v, sc_v))
                obj.data.materials[0] = disney_mats[p["c"]]

        for k in range(s_idx, len(star_pool)):
            star_pool[k].hide_render = True
        for k in range(o_idx, len(orb_pool)):
            orb_pool[k].hide_render = True

        sc.render.filepath = str(frames_dir / f"hat_{fi:04d}.png")
        bpy.ops.render.render(write_still=True)
        if only_frames is None and (fi % 50 == 0 or fi == n_frames - 1):
            print(f"  Rendered frame {fi + 1}/{n_frames}")

    print("All RGBA frames rendered cleanly.")


if __name__ == "__main__":
    main()
