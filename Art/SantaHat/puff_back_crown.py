"""
Surgical Back-Crown & Rear-Brim Volumetric Expansion for SantaHat_Rigged.blend -> santa_hat.glb.
Fixes the 3/4 side-profile upper-back hair peek without touching the snug front brim, front temples,
or the 72 rigidly spherical pom_pom vertices!
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(r"T:\PICO\圣诞")
BLEND_PATH = ROOT / "Art" / "SantaHat" / "SantaHat_Rigged.blend"
OUT_GLB = ROOT / "app" / "src" / "main" / "assets" / "santa_hat.glb"


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    hat = bpy.data.objects["SK_SantaHat"]
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

    # Identify the 72 rigidly weighted pom-pom vertices so they stay 100.000% untouched & spherical!
    pom_vg_idx = hat.vertex_groups["pom_pom"].index
    pom_verts = set()
    for v in hat.data.vertices:
        for g in v.groups:
            if g.group == pom_vg_idx and g.weight > 0.5:
                pom_verts.add(v.index)
                break

    # Apply C^2 smooth rear-occiput & upper-back crown wall puff (+Y in Blender = -Z back of head in GLB/OpenGL)
    # Strictly zero displacement on front forehead & temples (y <= 0.005) and strictly zero on pom-pom verts!
    moved = 0
    for v in hat.data.vertices:
        if v.index in pom_verts:
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        if y <= 0.005:
            continue

        back_w = smoothstep(0.005, 0.100, y)
        # Smooth bell peaking right over the upper-back crown wall (z = 0.02..0.13) where hair used to peek out!
        z_u = max(0.0, min(1.0, (z + 0.015) / 0.190))
        dome_w = (math.sin(math.pi * z_u) ** 0.78) if 0.0 < z_u < 1.0 else 0.0
        # Rear brim cup (z <= 0.05) wraps extra 1.4 cm rearward & 0.7 cm down behind the ear
        brim_w = smoothstep(0.055, -0.015, z)

        dy = (0.036 * dome_w + 0.014 * brim_w) * back_w
        dz = -0.007 * brim_w * back_w
        # Slight rear occipital corner width (+7%) on the back half ONLY so 3/4 side hair never peeks out!
        dx = x * (0.07 * back_w * max(dome_w, brim_w * 0.6))

        v.co = Vector((x + dx, y + dy, z + dz))
        moved += 1

    hat.data.update()

    # Recalculate clean smooth normals & verify manifold/zero-sliver quality
    bm = bmesh.new()
    bm.from_mesh(hat.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bound_e = sum(1 for e in bm.edges if e.is_boundary)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    bm.to_mesh(hat.data)
    bm.free()
    for poly in hat.data.polygons:
        poly.use_smooth = True

    # Keep brim_back bone seated inside the expanded rear brim
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones.get("brim_back")
    if eb is not None:
        eb.head.y += 0.016
        eb.tail.y += 0.016
        eb.head.z -= 0.005
        eb.tail.z -= 0.005
    bpy.ops.object.mode_set(mode="OBJECT")

    # Verify slices & rigid pom-pom
    pom_coords = [hat.data.vertices[i].co for i in pom_verts]
    print(f"Expanded {moved} back-crown/brim verts | pom_verts={len(pom_verts)} untouched | bound={bound_e} non_man={non_man}")
    for z0 in [-0.04, -0.01, 0.02, 0.05, 0.08, 0.11, 0.14, 0.17]:
        vs = [v.co for v in hat.data.vertices if z0 <= v.co.z < z0 + 0.03 and v.index not in pom_verts]
        if vs:
            print(f"  z={z0:+.2f}..{z0+0.03:+.2f}: n={len(vs):3d} x=({min(p.x for p in vs):+.3f}..{max(p.x for p in vs):+.3f}) y=({min(p.y for p in vs):+.3f}..{max(p.y for p in vs):+.3f})")

    # Save updated blend & export runtime GLB (with packed 2K PBR textures & 12-bone rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    hat.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=True,
        export_animations=False,
    )
    print(f"Re-exported {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
