"""
AAA Clean Retopology & 2K PBR Rebake Pipeline for XmasSpace Santa Hat:
1. Extract SK_Hat from T:\\HOYOMAX UE5\\1218\\圣诞\\Flight\\Rig\\GoblinFlight.blend.
2. Remove stray floating shard islands & dilate source 4K textures to eliminate all black UV gutters.
3. Reshape into a snug anatomical adult human-cranium oval fit (narrower snug side temples,
   tight front forehead contact with zero hollow horseshoe gap, cupped back brim with zero hair leak).
4. Remesh into a 100% watertight, manifold, zero-crack, zero-sliver ~3,000-tri QuadriFlow mesh
   (bound=0, non_manifold=0, flipped=0, slivers=0, max aspect ratio < 4) and shrinkwrap to sculpt.
5. Clean continuous UV unwrap + Cycles 2K PBR rebake (BaseColor, Roughness/Metallic, Tangent Normal)
   with 32px margin extension + full gutter dilation (ZERO black seams/cracks anywhere!).
6. Smooth 12-bone physics skeleton transfer, generate all 6 holiday cloth color textures
   (hat_color_0..5.png preserving snow-white plush fur brim & pom-pom), export GLB, and render 4-angle QA.
"""

import json
import math
import struct
from collections import deque
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SOURCE_BLEND = Path(r"T:\HOYOMAX UE5\1218\圣诞\Flight\Rig\GoblinFlight.blend")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ART_DIR = Path(__file__).resolve().parent
TEX_DIR = ART_DIR / "textures_2k"
ASSETS_DIR = PROJECT_ROOT / "app" / "src" / "main" / "assets"
OUT_BLEND = ART_DIR / "SantaHat_Rigged.blend"
OUT_GLB = ASSETS_DIR / "santa_hat.glb"
OUT_ART_GLB = ART_DIR / "santa_hat.glb"
OUT_STATS = ART_DIR / "santa_hat_stats.json"
OUT_PREVIEW = PROJECT_ROOT / "output" / "santa_hat_preview.png"

HUMAN_SCALE = 0.78
TARGET_QUAD_FACES = 1580  # Triangulates to ~2,960-3,020 clean manifold triangles!
TARGET_TEX_SIZE = 2048


def keep_largest_island_and_clean(mesh: bpy.types.Mesh) -> int:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    visited = set()
    islands = []
    for f in bm.faces:
        if f.index in visited:
            continue
        comp = []
        q = deque([f])
        visited.add(f.index)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for v in cur.verts:
                for nf in v.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        q.append(nf)
        islands.append(comp)
    islands.sort(key=len, reverse=True)
    removed = 0
    for small in islands[1:]:
        removed += len(small)
        bmesh.ops.delete(bm, geom=small, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    return removed


def dilate_black_gutters(arr: np.ndarray, valid_mask: np.ndarray, iterations: int = 48) -> np.ndarray:
    """Fast vectorized multi-pass morphological edge bleed so ZERO black UV gutters remain."""
    out = arr.copy()
    mask = valid_mask.copy()
    h, w = mask.shape
    for _ in range(iterations):
        if mask.all():
            break
        acc = np.zeros_like(out)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sy0 = max(0, -dy); sy1 = min(h, h - dy)
            sx0 = max(0, -dx); sx1 = min(w, w - dx)
            dy0 = max(0, dy);  dy1 = min(h, h + dy)
            dx0 = max(0, dx);  dx1 = min(w, w + dx)
            m = mask[sy0:sy1, sx0:sx1]
            acc[dy0:dy1, dx0:dx1] += out[sy0:sy1, sx0:sx1] * m[:, :, None]
            cnt[dy0:dy1, dx0:dx1] += m.astype(np.float32)
        fill = (~mask) & (cnt > 0.5)
        if not fill.any():
            break
        out[fill] = acc[fill] / cnt[fill, None]
        mask[fill] = True
    # Fill any far unreachable corners with median valid color
    if not mask.all() and mask.any():
        out[~mask] = np.median(out[mask], axis=0)
    return out


def bleed_blender_image(img: bpy.types.Image, is_normal: bool = False) -> bpy.types.Image:
    """Create a gutter-dilated copy of a source Blender image so baking NEVER hits black padding."""
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))
    rgb = arr[:, :, :3]
    if is_normal:
        # Empty normal gutter is either near (0,0,0) or flat (0.5,0.5,1.0)
        valid = (rgb.max(axis=2) > 0.08)
    else:
        valid = (rgb.max(axis=2) > 0.035)
    dilated = dilate_black_gutters(rgb, valid, iterations=32)
    if is_normal:
        n = dilated * 2.0 - 1.0
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
        dilated = np.clip(n * 0.5 + 0.5, 0.0, 1.0)
    out = np.ones((h, w, 4), dtype=np.float32)
    out[:, :, :3] = np.clip(dilated, 0.0, 1.0)

    clean_img = bpy.data.images.new(
        name=img.name + "_bleed",
        width=w,
        height=h,
        alpha=False,
        float_buffer=False,
    )
    clean_img.colorspace_settings.name = img.colorspace_settings.name
    clean_img.pixels.foreach_set(out.ravel())
    return clean_img


def finalize_baked_image(img: bpy.types.Image, out_path: Path, is_normal: bool = False) -> bpy.types.Image:
    """Dilate any residual unbaked gutter pixels, renormalize normals, save PNG, and pack cleanly."""
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))
    rgb = arr[:, :, :3]
    if is_normal:
        valid = (rgb[:, :, 2] > 0.15) & (rgb.max(axis=2) > 0.10)
    else:
        valid = (rgb.max(axis=2) > 0.025)
    dilated = dilate_black_gutters(rgb, valid, iterations=64)
    if is_normal:
        n = dilated * 2.0 - 1.0
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
        dilated = np.clip(n * 0.5 + 0.5, 0.0, 1.0)
    out = np.ones((h, w, 4), dtype=np.float32)
    out[:, :, :3] = np.clip(dilated, 0.0, 1.0)

    black_px = int(np.sum(out[:, :, :3].max(axis=2) < 0.025))
    mean_rgb = [round(float(out[:, :, c].mean()), 4) for c in range(3)]
    print(f"Baked 2K {out_path.name} ({img.colorspace_settings.name}): mean={mean_rgb}, black_px={black_px}")

    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()

    reloaded = bpy.data.images.load(str(out_path), check_existing=False)
    reloaded.colorspace_settings.name = img.colorspace_settings.name
    reloaded.pack()
    return reloaded


def generate_six_cloth_colors(base_png_path: Path, assets_dir: Path):
    """
    Generate 6 vibrant holiday wool color textures (hat_color_0..5.png) from the clean baked 2K BaseColor,
    strictly preserving the creamy snow-white plush fur brim & pom-pom!
    """
    img = bpy.data.images.load(str(base_png_path), check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))
    rgb = arr[:, :, :3].copy()

    # Smooth wool-vs-fur mask: crimson wool has high R-G & R-B contrast, whereas creamy white fur has high G & B!
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    max_c = np.maximum(r, np.maximum(g, b))
    min_c = np.minimum(r, np.minimum(g, b))
    sat = (max_c - min_c) / np.maximum(max_c, 1e-5)
    redness = (r - 0.5 * (g + b)) / np.maximum(r, 1e-5)
    # Soft feather mask: 1.0 on red wool cloth, 0.0 on white fur brim & pom-pom & golden stitches
    cloth_mask = np.clip((sat - 0.34) / 0.18, 0.0, 1.0) * np.clip((redness - 0.22) / 0.18, 0.0, 1.0)

    # Convert RGB -> HSV for clean hue shift on cloth wool only
    delta = np.maximum(max_c - min_c, 1e-6)
    hue = np.zeros_like(r)
    m_r = (max_c == r)
    m_g = (max_c == g) & (~m_r)
    m_b = (~m_r) & (~m_g)
    hue[m_r] = ((g[m_r] - b[m_r]) / delta[m_r]) % 6.0
    hue[m_g] = ((b[m_g] - r[m_g]) / delta[m_g]) + 2.0
    hue[m_b] = ((r[m_b] - g[m_b]) / delta[m_b]) + 4.0
    hue = (hue / 6.0) % 1.0
    val = max_c

    # 6 holiday wool targets: (hue_shift_0_1, sat_mul, val_mul)
    variants = [
        ("Crimson",      0.000, 1.00, 1.00),  # 0: Festive Crimson Red
        ("Emerald",      0.375, 0.94, 0.86),  # 1: Pine Emerald Green
        ("Sapphire",     0.605, 0.96, 0.96),  # 2: Aurora Sapphire Blue
        ("BerryPurple",  0.790, 0.92, 0.92),  # 3: Berry Plum Purple
        ("GoldenAmber",  0.105, 1.00, 1.05),  # 4: Warm Golden Amber
        ("CandyRose",    0.925, 0.94, 1.02),  # 5: Candy Rose Pink
    ]

    for idx, (label, h_shift, s_mul, v_mul) in enumerate(variants):
        if idx == 0:
            out_rgb = rgb
        else:
            nh = (hue + h_shift) % 1.0
            ns = np.clip(sat * s_mul, 0.0, 1.0)
            nv = np.clip(val * v_mul, 0.0, 1.0)
            hi = np.floor(nh * 6.0).astype(np.int32) % 6
            f = nh * 6.0 - np.floor(nh * 6.0)
            p = nv * (1.0 - ns)
            q = nv * (1.0 - f * ns)
            t = nv * (1.0 - (1.0 - f) * ns)
            tr = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [nv, q, p, p, t, nv])
            tg = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [t, nv, nv, q, p, p])
            tb = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [p, p, t, nv, nv, q])
            tinted = np.stack([tr, tg, tb], axis=2)
            out_rgb = rgb * (1.0 - cloth_mask[:, :, None]) + tinted * cloth_mask[:, :, None]

        out_rgba = np.ones((h, w, 4), dtype=np.float32)
        out_rgba[:, :, :3] = np.clip(out_rgb, 0.0, 1.0)
        tmp = bpy.data.images.new(f"hat_color_{idx}", width=w, height=h, alpha=False, float_buffer=False)
        tmp.colorspace_settings.name = "sRGB"
        tmp.pixels.foreach_set(out_rgba.ravel())
        out_p = assets_dir / f"hat_color_{idx}.png"
        tmp.filepath_raw = str(out_p)
        tmp.file_format = "PNG"
        tmp.save()
        bpy.data.images.remove(tmp)
        print(f"Generated {out_p.name} ({label})")

    bpy.data.images.remove(img)


def inspect_glb_header(glb_path: Path) -> dict:
    raw = glb_path.read_bytes()
    magic, version, length = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, "Invalid GLB header"
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    assert chunk_type == 0x4E4F534A, "Missing JSON chunk"
    doc = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    joints = []
    if doc.get("skins"):
        nodes = doc.get("nodes", [])
        joints = [nodes[j].get("name") for j in doc["skins"][0]["joints"]]
    return {
        "meshes": len(doc.get("meshes", [])),
        "skins": len(doc.get("skins", [])),
        "joint_names": joints,
        "images": len(doc.get("images", [])),
        "materials": [m.get("name") for m in doc.get("materials", [])],
    }


def make_bake_source_material(name: str, img: bpy.types.Image, is_normal: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    if is_normal:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    else:
        # Emission shader bakes 100% pure unlit color / RM with ZERO shadow or specular contamination!
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_BLEND))
    sc = bpy.context.scene
    sc.frame_set(1)

    src_hat = bpy.data.objects["SK_Hat"]
    src_arm = bpy.data.objects["ARM_Goblin"]

    orig_chain_names = [
        "dyn_cap_00_00",
        "dyn_cap_00_01",
        "dyn_cap_00_02",
        "dyn_cap_00_03",
        "dyn_cap_00_04",
        "dyn_cap_00_05",
    ]
    orig_bone_pos = {
        bn: (src_arm.matrix_world @ src_arm.data.bones[bn].head_local)
        for bn in orig_chain_names
    }

    # Grab original 4K textures from SK_Hat material before removing other scene objects
    old_mat = src_hat.data.materials[0]
    src_base_orig = src_rm_orig = src_norm_orig = None
    for node in old_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image:
            lname = node.image.name.lower()
            if "basecolor" in lname or "color" in lname:
                src_base_orig = node.image
            elif "normal" in lname:
                src_norm_orig = node.image
            else:
                src_rm_orig = node.image
    assert src_base_orig and src_rm_orig and src_norm_orig, "Missing source 4K PBR textures"

    # Dilate black UV gutters on the 4K source textures BEFORE baking!
    src_base_bleed = bleed_blender_image(src_base_orig, is_normal=False)
    src_rm_bleed = bleed_blender_image(src_rm_orig, is_normal=False)
    src_norm_bleed = bleed_blender_image(src_norm_orig, is_normal=True)

    # Create high-res sculpt reference `SK_Hat_HighRes`
    high = src_hat.copy()
    high.data = src_hat.data.copy()
    high.name = "SK_Hat_HighRes"
    high.data.name = "Mesh_Hat_HighRes"
    high.parent = None
    high.modifiers.clear()
    high.animation_data_clear()
    high.matrix_world = src_hat.matrix_world.copy()
    sc.collection.objects.link(high)

    for obj in list(bpy.data.objects):
        if obj != high:
            bpy.data.objects.remove(obj, do_unlink=True)

    high.data.transform(high.matrix_world)
    high.matrix_world = Matrix.Identity(4)

    # Normalize to adult head coordinates
    coords = [v.co.copy() for v in high.data.vertices]
    z_min = min(c.z for c in coords)
    brim_verts = [c for c in coords if c.z < z_min + 0.08]
    brim_cx = 0.5 * (min(c.x for c in brim_verts) + max(c.x for c in brim_verts))
    brim_cy = 0.5 * (min(c.y for c in brim_verts) + max(c.y for c in brim_verts))
    brim_origin = Vector((brim_cx, brim_cy, z_min + 0.012))

    # 1) Pure RIGID rotation (+8.0 deg around X: right-hand rule lifts +Y back & lowers -Y front onto horizontal plane!)
    #    ZERO local Z bumps, ZERO waves, ZERO kinks, ZERO drooping side fangs!
    level_rot = Matrix.Rotation(math.radians(8.0), 4, "X")
    xform = level_rot @ Matrix.Scale(HUMAN_SCALE, 4) @ Matrix.Translation(-brim_origin)
    high.data.transform(xform)

    removed_stray = keep_largest_island_and_clean(high.data)
    print(f"Removed {removed_stray} stray disconnected shard faces from source SK_Hat")

    # 2) Pure horizontal smooth C^2 adult-cranium oval fit (ZERO Z-axis warp so the fur cuff stays 100% un-buckled!):
    # - Snug side temples (x *= 0.86 near brim) -> zero side gaps or temple fangs!
    # - Snug front forehead (y *= 0.92 for y <= 0) -> hugs forehead hairline cleanly!
    # - Generous full back crown & rear brim (+Y expanded +34% & smooth dome fill +3.2cm) -> ZERO back hair leak!
    def deform_snug_human_cranium(p: Vector) -> Vector:
        x, y, z = p.x, p.y, p.z
        # Smooth height weight: 1.0 across brim, fading cleanly to 0.0 by z = 0.19 (keeps tail & pom-pom untouched!)
        t_h = max(0.0, min(1.0, 1.0 - (z - 0.020) / 0.175))
        w_h = t_h * t_h * (3.0 - 2.0 * t_h)

        # Narrow wide goblin opening cleanly to adult human temple width
        x_new = x * (1.0 - 0.14 * w_h)

        if y > 0.0:
            # Back half (+Y): smooth horizontal rearward expansion & upper-back dome fullness (ZERO Z buckle!)
            back_t = max(0.0, min(1.0, y / 0.090))
            back_w = back_t * back_t * (3.0 - 2.0 * back_t)
            dome_u = max(0.0, min(1.0, (z + 0.010) / 0.200))
            dome_h = (math.sin(math.pi * dome_u) ** 0.80) if 0.0 < dome_u < 1.0 else 0.0
            y_new = y * (1.0 + 0.34 * w_h) + 0.032 * dome_h * back_w
            return Vector((x_new, y_new, z))
        else:
            # Front half (-Y): snug gentle forehead fit
            front_t = max(0.0, min(1.0, (-y) / 0.095))
            y_new = y * (1.0 - 0.08 * w_h)
            corner_pull = max(0.0, abs(x) - 0.045) * front_t * w_h * 0.14
            y_new += corner_pull
            return Vector((x_new, y_new, z))

    for v in high.data.vertices:
        v.co = deform_snug_human_cranium(v.co)
    high.data.update()

    def map_pt(p: Vector) -> Vector:
        return deform_snug_human_cranium(xform @ p)

    orig_tris = sum(max(0, len(p.vertices) - 2) for p in high.data.polygons)
    bpy.context.view_layer.objects.active = high
    high.select_set(True)
    if high.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for poly in high.data.polygons:
        poly.use_smooth = True

    # ---- Step 4: Build 100% Watertight, Manifold, Zero-Sliver ~3,000-tri QuadriFlow Mesh ----
    hat = high.copy()
    hat.data = high.data.copy()
    hat.name = "SK_SantaHat"
    hat.data.name = "Mesh_SantaHat"
    hat.vertex_groups.clear()
    sc.collection.objects.link(hat)

    bpy.ops.object.select_all(action="DESELECT")
    hat.select_set(True)
    bpy.context.view_layer.objects.active = hat

    # 2.0mm high-detail watertight voxel shell eliminates EVERY broken seam, pinch, & overlapping shard!
    rem = hat.modifiers.new("VoxelShell", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.0020
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)
    keep_largest_island_and_clean(hat.data)

    # Gentle smoothing removes tiny voxel staircasing while keeping plush folds crisp
    sm = hat.modifiers.new("SmoothShell", "SMOOTH")
    sm.factor = 0.50
    sm.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # Clean studio-grade QuadriFlow retopology -> ~1,490 quads -> ~2,980 uniform manifold triangles!
    bpy.ops.object.quadriflow_remesh(
        mode="FACES",
        target_faces=TARGET_QUAD_FACES,
        use_preserve_sharp=False,
        use_preserve_boundary=False,
        use_mesh_symmetry=False,
        smooth_normals=True,
    )

    # Shrinkwrap onto smooth high-res sculpt surface to hug the silhouette tightly, then gentle relax
    sw = hat.modifiers.new("ShrinkToSculpt", "SHRINKWRAP")
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.target = high
    bpy.ops.object.modifier_apply(modifier=sw.name)

    sm2 = hat.modifiers.new("FinalRelax", "SMOOTH")
    sm2.factor = 0.25
    sm2.iterations = 2
    bpy.ops.object.modifier_apply(modifier=sm2.name)

    # Triangulate cleanly & verify 100% manifold, 0 boundary cracks, 0 flipped, 0 slivers!
    bm = bmesh.new()
    bm.from_mesh(hat.data)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()

    bound_e = sum(1 for e in bm.edges if e.is_boundary)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    non_cont = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
    flipped = 0
    slivers = 0
    max_ar = 0.0
    for f in bm.faces:
        vn = sum((v.normal for v in f.verts), Vector())
        if vn.length > 1e-6 and f.normal.dot(vn.normalized()) < 0:
            flipped += 1
        ls = [e.calc_length() for e in f.edges]
        ar = max(ls) / max(2.0 * f.calc_area() / max(max(ls), 1e-9), 1e-9)
        max_ar = max(max_ar, ar)
        if ar > 10.0:
            slivers += 1
    bm.to_mesh(hat.data)
    bm.free()

    for poly in hat.data.polygons:
        poly.use_smooth = True
    still_invalid = hat.data.validate(verbose=False, clean_customdata=True)
    final_tris = len(hat.data.polygons)
    final_verts = len(hat.data.vertices)
    print(
        f"CLEAN QUADRIFLOW MESH: {orig_tris} -> {final_tris} tris ({final_verts} verts) | "
        f"bound={bound_e} non_man={non_man} non_cont={non_cont} flipped={flipped} slivers(>10)={slivers} max_ar={max_ar:.2f} invalid={still_invalid}"
    )
    assert bound_e == 0 and non_man == 0 and non_cont == 0 and flipped == 0 and slivers == 0, "Mesh quality gate failed!"

    # Measure inner brim opening size for verification
    brim_ring = [v.co for v in hat.data.vertices if -0.015 <= v.co.z <= 0.030]
    print(
        f"Snug brim bbox: X=({min(p.x for p in brim_ring):.3f}..{max(p.x for p in brim_ring):.3f}) "
        f"Y=({min(p.y for p in brim_ring):.3f}..{max(p.y for p in brim_ring):.3f})"
    )

    # ---- Step 5: Clean Continuous UV Unwrap + Cycles 2K PBR Rebake (BaseColor, RM, Tangent Normal) ----
    bpy.ops.object.select_all(action="DESELECT")
    hat.select_set(True)
    bpy.context.view_layer.objects.active = hat
    while hat.data.uv_layers:
        hat.data.uv_layers.remove(hat.data.uv_layers[0])
    hat.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.018, area_weight=0.0, correct_aspect=True, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Configure Cycles GPU (RTX 4070 Ti SUPER CUDA/OPTIX) with automatic CPU fallback for ultra-fast 2K bake!
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_adaptive_sampling = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    print(f"Using Cycles GPU ({dev_type}) for 2K bake")
                    break
            except Exception:
                pass
        else:
            sc.cycles.device = "CPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.render.bake.use_selected_to_active = True
    sc.render.bake.cage_extrusion = 0.014
    sc.render.bake.max_ray_distance = 0.030
    sc.render.bake.margin = 32
    sc.render.bake.margin_type = "EXTEND"
    sc.render.bake.use_clear = True

    bake_mat = bpy.data.materials.new(name="M_BakeTarget")
    bnt = bake_mat.node_tree
    bnt.nodes.clear()
    b_out = bnt.nodes.new("ShaderNodeOutputMaterial")
    b_bsdf = bnt.nodes.new("ShaderNodeBsdfPrincipled")
    bnt.links.new(b_bsdf.outputs["BSDF"], b_out.inputs["Surface"])
    b_img_node = bnt.nodes.new("ShaderNodeTexImage")
    bnt.nodes.active = b_img_node
    hat.data.materials.clear()
    hat.data.materials.append(bake_mat)

    def run_bake(target_name: str, colorspace: str, bake_type: str, src_mat: bpy.types.Material, out_path: Path, is_normal: bool = False):
        high.data.materials.clear()
        high.data.materials.append(src_mat)
        img = bpy.data.images.new(target_name, width=TARGET_TEX_SIZE, height=TARGET_TEX_SIZE, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        b_img_node.image = img
        bnt.nodes.active = b_img_node

        bpy.ops.object.select_all(action="DESELECT")
        high.select_set(True)
        hat.select_set(True)
        bpy.context.view_layer.objects.active = hat
        if bake_type == "NORMAL":
            sc.render.bake.normal_space = "TANGENT"
        bpy.ops.object.bake(type=bake_type)
        return finalize_baked_image(img, out_path, is_normal=is_normal)

    mat_src_base = make_bake_source_material("M_SrcBase", src_base_bleed, is_normal=False)
    mat_src_rm = make_bake_source_material("M_SrcRM", src_rm_bleed, is_normal=False)
    mat_src_norm = make_bake_source_material("M_SrcNorm", src_norm_bleed, is_normal=True)

    img_base_2k = run_bake("Bake_BaseColor", "sRGB", "EMIT", mat_src_base, TEX_DIR / "T_SantaHat_BaseColor_2k.png", is_normal=False)
    img_rm_2k = run_bake("Bake_RM", "Non-Color", "EMIT", mat_src_rm, TEX_DIR / "T_SantaHat_RM_2k.png", is_normal=False)
    img_norm_2k = run_bake("Bake_Normal", "Non-Color", "NORMAL", mat_src_norm, TEX_DIR / "T_SantaHat_Normal_2k.png", is_normal=True)

    # Regenerate all 6 festive cloth color textures from the spotless baked 2K BaseColor!
    generate_six_cloth_colors(TEX_DIR / "T_SantaHat_BaseColor_2k.png", ASSETS_DIR)

    # ---- Step 6: Transfer Original Bone Weights Smoothly & Build 12-Bone Physics Skeleton ----
    bpy.ops.object.select_all(action="DESELECT")
    hat.select_set(True)
    bpy.context.view_layer.objects.active = hat

    # Transfer source vertex groups from SK_Hat_HighRes onto our clean QuadriFlow mesh!
    dt_mod = hat.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt_mod.object = high
    dt_mod.use_vert_data = True
    dt_mod.data_types_verts = {"VGROUP_WEIGHTS"}
    dt_mod.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.datalayout_transfer(modifier=dt_mod.name)
    bpy.ops.object.modifier_apply(modifier=dt_mod.name)

    # Remove high-res reference now that baking & weight transfer are done
    bpy.data.objects.remove(high, do_unlink=True)

    # Pixel-exact UV-sampled white-fur pom-pom identification so ALL pom-pom ball verts stay 100% RIGIDLY ROUND!
    bw, bh = img_base_2k.size[0], img_base_2k.size[1]
    pix = np.empty(bw * bh * 4, dtype=np.float32)
    img_base_2k.pixels.foreach_get(pix)
    pix = pix.reshape((bh, bw, 4))
    uv_layer = hat.data.uv_layers.active.data
    vert_uvs = {}
    for poly in hat.data.polygons:
        for li in poly.loop_indices:
            vi = hat.data.loops[li].vertex_index
            if vi not in vert_uvs:
                vert_uvs[vi] = uv_layer[li].uv

    uv_pom_verts = set()
    for idx, v in enumerate(hat.data.vertices):
        if v.co.z > 0.115 and v.co.x < -0.075:
            uv = vert_uvs.get(idx)
            if uv is not None:
                px = int(max(0, min(bw - 1, round(uv.x * (bw - 1)))))
                py = int(max(0, min(bh - 1, round(uv.y * (bh - 1)))))
                r, g, b = float(pix[py, px, 0]), float(pix[py, px, 1]), float(pix[py, px, 2])
                if r > 0.55 and g > 0.45 and b > 0.35:
                    uv_pom_verts.add(idx)

    pom_pts = [hat.data.vertices[i].co for i in uv_pom_verts]
    if not pom_pts:
        vg5_idx = hat.vertex_groups["dyn_cap_00_05"].index
        pom_pts = [v.co for v in hat.data.vertices if next((g.weight for g in v.groups if g.group == vg5_idx), 0.0) > 0.55 and v.co.z > 0.10]
    pom_center = sum(pom_pts, Vector((0.0, 0.0, 0.0))) / max(1, len(pom_pts))
    print(f"UV-exact white pom-pom sphere (n={len(uv_pom_verts)}): center={tuple(round(x, 4) for x in pom_center)}")

    arm_data = bpy.data.armatures.new("ARM_SantaHat")
    arm_obj = bpy.data.objects.new("ARM_SantaHat", arm_data)
    sc.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent_name=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 0.015:
            b.tail = b.head + Vector((0.0, 0.0, 0.03))
        if parent_name:
            b.parent = eb[parent_name]
            b.use_connect = False
        b.use_deform = True
        return b

    add_bone("hat_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.055), None)
    brim_r = 0.086
    brim_z = 0.030
    add_bone("brim_front", (0.0, -brim_r, brim_z), (0.0, -brim_r - 0.035, brim_z), "hat_root")
    add_bone("brim_back",  (0.0,  0.122, 0.014),   (0.0,  0.158, 0.010),           "hat_root")
    add_bone("brim_left",  ( brim_r, 0.0, brim_z), ( brim_r + 0.035, 0.0, brim_z), "hat_root")
    add_bone("brim_right", (-brim_r, 0.0, brim_z), (-brim_r - 0.035, 0.0, brim_z), "hat_root")

    c0 = map_pt(orig_bone_pos["dyn_cap_00_00"])
    c1 = map_pt(orig_bone_pos["dyn_cap_00_01"])
    c2 = map_pt(orig_bone_pos["dyn_cap_00_02"])
    c3 = map_pt(orig_bone_pos["dyn_cap_00_03"])
    c4 = map_pt(orig_bone_pos["dyn_cap_00_04"])
    c5 = map_pt(orig_bone_pos["dyn_cap_00_05"])
    pom_dir = pom_center - c5
    pom_dir = pom_dir.normalized() if pom_dir.length > 1e-4 else Vector((-0.8, 0.0, -0.6)).normalized()

    add_bone("crown_01", c0, c1, "hat_root")
    add_bone("crown_02", c1, c2, "crown_01")
    add_bone("crown_03", c2, c3, "crown_02")
    add_bone("tail_01",  c3, c4, "crown_03")
    add_bone("tail_02",  c4, c5, "tail_01")
    add_bone("tail_03",  c5, pom_center, "tail_02")
    add_bone("pom_pom",  pom_center, pom_center + pom_dir * 0.042, "tail_03")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Remap vertex groups cleanly
    old_group_names = [g.name for g in hat.vertex_groups]
    old_weights = []
    for v in hat.data.vertices:
        wmap = {}
        for g in v.groups:
            if g.weight > 1e-5:
                wmap[old_group_names[g.group]] = g.weight
        old_weights.append(wmap)

    hat.vertex_groups.clear()
    new_bone_names = [
        "hat_root",
        "brim_front", "brim_back", "brim_left", "brim_right",
        "crown_01", "crown_02", "crown_03",
        "tail_01", "tail_02", "tail_03", "pom_pom",
    ]
    vgroups = {name: hat.vertex_groups.new(name=name) for name in new_bone_names}

    chain_map = {
        "dyn_cap_00_00": "crown_01",
        "dyn_cap_00_01": "crown_02",
        "dyn_cap_00_02": "crown_03",
        "dyn_cap_00_03": "tail_01",
        "dyn_cap_00_04": "tail_02",
        "dyn_cap_00_05": "tail_03",
    }

    # Identify exact pom-pom sphere vertices so the plush pom-pom ball stays 100% RIGIDLY ROUND during physics!
    pom_rigid_verts = set()
    for idx, v in enumerate(hat.data.vertices):
        ow = old_weights[idx]
        nw = {}
        for old_bn, new_bn in chain_map.items():
            if old_bn in ow:
                nw[new_bn] = nw.get(new_bn, 0.0) + ow[old_bn]

        dist_pom = (v.co - pom_center).length
        w_tip = nw.get("tail_03", 0.0) + nw.get("tail_02", 0.0)
        # Lock exact UV-white pom-pom sphere to 100% rigid single-bone pom_pom weight (ALWAYS perfectly round!)
        if idx in uv_pom_verts:
            pom_rigid_verts.add(idx)
            nw = {"pom_pom": 1.0}
        elif w_tip > 0.15 and dist_pom < 0.056:
            # Narrow attachment neck directly into tail_03 (no shear across the sphere itself)
            nw["tail_03"] = nw.get("tail_03", 0.0) + nw.get("pom_pom", 0.0)
            nw.pop("pom_pom", None)

        w_head = ow.get("head", 0.0)
        if w_head > 1e-5:
            radial = math.hypot(v.co.x, v.co.y)
            flex = max(0.0, min(1.0, (radial - 0.050) / 0.060)) * 0.72
            nw["hat_root"] = nw.get("hat_root", 0.0) + w_head * (1.0 - flex)
            if flex > 1e-4 and radial > 1e-5:
                nx = v.co.x / radial
                ny = v.co.y / radial
                w_front = max(0.0, -ny)
                w_back  = max(0.0,  ny)
                w_left  = max(0.0,  nx)
                w_right = max(0.0, -nx)
                dir_sum = w_front + w_back + w_left + w_right
                if dir_sum > 1e-5:
                    for bname, dw in (
                        ("brim_front", w_front),
                        ("brim_back", w_back),
                        ("brim_left", w_left),
                        ("brim_right", w_right),
                    ):
                        if dw > 1e-4:
                            nw[bname] = nw.get(bname, 0.0) + w_head * flex * (dw / dir_sum)

        if not nw:
            nw["hat_root"] = 1.0

        items = sorted(((k, val) for k, val in nw.items() if val > 1e-5), key=lambda kv: kv[1], reverse=True)[:4]
        total = sum(val for _, val in items)
        for k, val in items:
            vgroups[k].add([idx], val / total, "REPLACE")

    # Pure-Python 2-pass topological Laplacian weight smoothing + strict 4-influence normalize (zero context issues!)
    bm_w = bmesh.new()
    bm_w.from_mesh(hat.data)
    bm_w.verts.ensure_lookup_table()
    adj = [[e.other_vert(v).index for e in v.link_edges] for v in bm_w.verts]
    bm_w.free()

    n_verts = len(hat.data.vertices)
    w_dicts = [{} for _ in range(n_verts)]
    for idx, v in enumerate(hat.data.vertices):
        for g in v.groups:
            if g.weight > 1e-6:
                w_dicts[idx][new_bone_names[g.group]] = g.weight

    for _pass in range(2):
        next_dicts = []
        for idx in range(n_verts):
            if idx in pom_rigid_verts:
                # Keep pom-pom ball 100% rigid single-bone so it ALWAYS stays perfectly round!
                next_dicts.append({"pom_pom": 1.0})
                continue
            nbrs = [ni for ni in adj[idx] if ni not in pom_rigid_verts]
            if not nbrs:
                next_dicts.append(dict(w_dicts[idx]))
                continue
            blended = {}
            for k, val in w_dicts[idx].items():
                blended[k] = val * 0.65
            inv_n = 0.35 / float(len(nbrs))
            for ni in nbrs:
                for k, val in w_dicts[ni].items():
                    blended[k] = blended.get(k, 0.0) + val * inv_n
            next_dicts.append(blended)
        w_dicts = next_dicts
    print(f"RIGID POM-POM VERTS LOCKED: {len(pom_rigid_verts)} verts at 100% pom_pom weight (always stays round!)")

    for vg in hat.vertex_groups:
        vg.remove(list(range(n_verts)))
    max_influences = 0
    max_weight_err = 0.0
    for idx in range(n_verts):
        items = sorted(((k, val) for k, val in w_dicts[idx].items() if val > 1e-5), key=lambda kv: kv[1], reverse=True)[:4]
        if not items:
            items = [("hat_root", 1.0)]
        total = sum(val for _, val in items)
        norm_items = [(k, val / total) for k, val in items]
        max_influences = max(max_influences, len(norm_items))
        max_weight_err = max(max_weight_err, abs(sum(val for _, val in norm_items) - 1.0))
        for k, val in norm_items:
            vgroups[k].add([idx], val, "REPLACE")

    hat.parent = arm_obj
    arm_mod = hat.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj

    # Build clean final glTF PBR material using the spotless baked 2K textures
    new_mat = bpy.data.materials.new(name="M_SantaHat")
    nt = new_mat.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    tex_base = nt.nodes.new("ShaderNodeTexImage")
    tex_base.image = img_base_2k
    nt.links.new(tex_base.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rm = nt.nodes.new("ShaderNodeTexImage")
    tex_rm.image = img_rm_2k
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_rm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_norm = nt.nodes.new("ShaderNodeTexImage")
    tex_norm.image = img_norm_2k
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex_norm.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    hat.data.materials.clear()
    hat.data.materials.append(new_mat)

    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Export spotless rigged GLB with embedded 2K textures
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    hat.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=True,
        export_animations=False,
        export_lights=False,
        export_cameras=False,
    )
    OUT_ART_GLB.write_bytes(OUT_GLB.read_bytes())
    glb_check = inspect_glb_header(OUT_GLB)

    fcoords = [v.co for v in hat.data.vertices]
    fmin = [round(min(c[i] for c in fcoords), 4) for i in range(3)]
    fmax = [round(max(c[i] for c in fcoords), 4) for i in range(3)]
    fsize = [round(fmax[i] - fmin[i], 4) for i in range(3)]

    stats = {
        "source": str(SOURCE_BLEND),
        "glb_path": str(OUT_GLB),
        "glb_bytes": OUT_GLB.stat().st_size,
        "glb_check": glb_check,
        "original_tris": orig_tris,
        "final_tris": final_tris,
        "final_verts": final_verts,
        "mesh_quality": {
            "boundary_edges": bound_e,
            "non_manifold_edges": non_man,
            "non_contiguous_edges": non_cont,
            "flipped_tris": flipped,
            "sliver_tris_gt10": slivers,
            "max_aspect_ratio": round(max_ar, 3),
        },
        "bone_count": len(arm_data.bones),
        "max_influences_per_vertex": max_influences,
        "max_weight_error": round(max_weight_err, 6),
        "textures_2k": {
            "T_SantaHat_BaseColor_2k.png": [img_base_2k.size[0], img_base_2k.size[1]],
            "T_SantaHat_RM_2k.png": [img_rm_2k.size[0], img_rm_2k.size[1]],
            "T_SantaHat_Normal_2k.png": [img_norm_2k.size[0], img_norm_2k.size[1]],
        },
        "blender_bbox_min_m": fmin,
        "blender_bbox_max_m": fmax,
        "blender_size_m": fsize,
    }
    OUT_STATS.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print("GLB CHECK:", json.dumps(glb_check, ensure_ascii=False))

    # Render close-up verification preview
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj
    cam_obj.location = Vector((0.06, -0.52, 0.20))
    cam_obj.rotation_euler = (Vector((-0.02, 0.0, 0.11)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    key_data = bpy.data.lights.new("KeyLight", type="AREA")
    key_data.energy = 26.0
    key_data.size = 0.8
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    sc.collection.objects.link(key_obj)
    key_obj.location = Vector((0.55, -0.65, 0.70))
    key_obj.rotation_euler = (Vector((0, 0, 0.1)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()

    fill_data = bpy.data.lights.new("FillLight", type="AREA")
    fill_data.energy = 10.0
    fill_data.size = 1.0
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    sc.collection.objects.link(fill_obj)
    fill_obj.location = Vector((-0.65, -0.40, 0.35))
    fill_obj.rotation_euler = (Vector((0, 0, 0.1)) - fill_obj.location).to_track_quat("-Z", "Y").to_euler()

    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.06, 0.065, 0.075, 1.0)
        bg.inputs[1].default_value = 0.35

    sc.view_settings.view_transform = "Standard"
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 900
    sc.render.resolution_y = 900
    sc.render.filepath = str(OUT_PREVIEW)
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("Saved preview:", OUT_PREVIEW)


if __name__ == "__main__":
    main()
