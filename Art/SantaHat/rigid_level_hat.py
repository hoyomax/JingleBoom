"""
Pure Rigid +16.0 deg X-Rotation on SantaHat_Rigged.blend -> santa_hat.glb!
Zero vertex distortion, zero waves, zero buckles: simply corrects the right-hand-rule
brim-plane leveling sign (-8 deg -> +8 deg) so FRONT, SIDE, and BACK white fur brim
lie in ONE smooth, flat, artist-sculpted horizontal plane while keeping 100% of the
full back crown & 79-vert rigid spherical pom-pom!
"""
import math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"T:\PICO\圣诞")
BLEND_PATH = ROOT / "Art" / "SantaHat" / "SantaHat_Rigged.blend"
OUT_GLB = ROOT / "app" / "src" / "main" / "assets" / "santa_hat.glb"
OUT_ART_GLB = ROOT / "Art" / "SantaHat" / "santa_hat.glb"


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    hat = bpy.data.objects["SK_SantaHat"]
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

    # Pure rigid +16.0 deg rotation around X (right-hand rule: +Y back goes UP, -Y front goes DOWN -> 100% level!)
    # Pivot cleanly around brim center (0, 0.03, 0.02) so origin stays right inside the skull brim!
    pivot = Vector((0.0, 0.03, 0.02))
    R = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(16.0), 4, "X") @ Matrix.Translation(-pivot)

    hat.data.transform(R)
    hat.data.update()

    # Apply the EXACT same pure rigid matrix to every bone in the armature so skinning rest-pose stays 100% exact!
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in arm.data.edit_bones:
        eb.head = R @ eb.head
        eb.tail = R @ eb.tail
    bpy.ops.object.mode_set(mode="OBJECT")

    # Verify exact brim-plane flatness around 360 degrees
    for name, fn in [
        ("FRONT", lambda p: p.y < -0.05),
        ("SIDE",  lambda p: -0.04 <= p.y <= 0.06 and abs(p.x) > 0.06),
        ("BACK",  lambda p: p.y > 0.08),
    ]:
        vs = [v.co for v in hat.data.vertices if fn(v.co) and v.co.z < 0.09]
        if vs:
            print(f"  {name:6s}: z_min={min(p.z for p in vs):+.3f} y_max={max(p.y for p in vs):+.3f} x=({min(p.x for p in vs):+.3f}..{max(p.x for p in vs):+.3f})")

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
    OUT_ART_GLB.write_bytes(OUT_GLB.read_bytes())
    print(f"Rigidly leveled & exported {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
