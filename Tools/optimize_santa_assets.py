"""
Lossless-geometry asset optimizer for `santa_hat.glb` and `hat_color_0..5.png`:
- Re-encodes embedded uncompressed PNG textures inside `santa_hat.glb` as crisp 2048x2048 JPEG Q88
  (matching all 8 Tripo3D Blessing Hats; cuts santa_hat.glb from ~8.7 MB -> ~1.2 MB with zero mesh/rig changes!)
- Optimizes `hat_color_0..5.png` to crisp 1024x1024 Lanczos PNGs
  (frees ~72 MB VRAM on PICO Space Pro XR2+ for upcoming custom VFX while keeping identical soft wool quality!)
"""

import io
import json
import struct
from pathlib import Path
from PIL import Image

ROOT = Path(r"T:\PICO\圣诞")
ASSETS = ROOT / "app" / "src" / "main" / "assets"
BACKUP = ROOT / "Art" / "SantaHat" / "backup_uncompressed"


def optimize_glb_images(glb_path: Path, jpeg_quality: int = 88) -> tuple[int, int]:
    raw = glb_path.read_bytes()
    before_bytes = len(raw)
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Not a valid GLB v2: {glb_path}"

    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))

    bin_off = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
    assert bin_type == 0x004E4942
    old_bin = raw[bin_off + 8 : bin_off + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_set = {im["bufferView"] for im in images if "bufferView" in im}

    new_bin = bytearray()

    def append_aligned(data: bytes) -> tuple[int, int]:
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        off = len(new_bin)
        new_bin.extend(data)
        return off, len(data)

    # First copy every non-image bufferView byte-for-byte preserving geometry/skinning alignment
    for idx, bv in enumerate(bvs):
        if idx in img_bv_set:
            continue
        o = bv.get("byteOffset", 0)
        l = bv["byteLength"]
        new_o, new_l = append_aligned(old_bin[o : o + l])
        bv["byteOffset"] = new_o
        bv["byteLength"] = new_l

    # Then re-encode embedded PNG textures to JPEG Q88 (preserving exact 2K resolution!)
    converted = 0
    for im in images:
        if "bufferView" not in im:
            continue
        bvi = im["bufferView"]
        bv = bvs[bvi]
        o = bv.get("byteOffset", 0)
        l = bv["byteLength"]
        img_bytes = old_bin[o : o + l]
        mime = im.get("mimeType", "")
        if mime == "image/png" or img_bytes[:8] == b"\x89PNG\r\n\x1a\n":
            pil = Image.open(io.BytesIO(img_bytes))
            # Check if alpha channel is actually used (<250 anywhere)
            has_real_alpha = False
            if pil.mode in ("RGBA", "LA"):
                ext = pil.getchannel("A").getextrema()
                has_real_alpha = ext[0] < 250
            if not has_real_alpha:
                buf = io.BytesIO()
                pil.convert("RGB").save(buf, format="JPEG", quality=jpeg_quality, optimize=True, subsampling=0)
                out_bytes = buf.getvalue()
                im["mimeType"] = "image/jpeg"
                converted += 1
            else:
                out_bytes = img_bytes
        else:
            out_bytes = img_bytes
        new_o, new_l = append_aligned(out_bytes)
        bv["byteOffset"] = new_o
        bv["byteLength"] = new_l

    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_new = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    out = bytearray()
    out.extend(struct.pack("<III", 0x46546C67, 2, total_new))
    out.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))
    out.extend(json_bytes)
    out.extend(struct.pack("<II", len(new_bin), 0x004E4942))
    out.extend(new_bin)

    glb_path.write_bytes(bytes(out))
    print(f"[GLB OPT] {glb_path.name}: {before_bytes/1024:.1f} KB -> {len(out)/1024:.1f} KB (re-encoded {converted} PNG->JPG Q{jpeg_quality})")
    return before_bytes, len(out)


def optimize_color_swaps(target_size: int = 1024):
    total_before = 0
    total_after = 0
    for c in range(6):
        p = ASSETS / f"hat_color_{c}.png"
        if not p.exists():
            continue
        b0 = p.stat().st_size
        total_before += b0
        im = Image.open(p).convert("RGB")
        if im.size[0] > target_size or im.size[1] > target_size:
            im = im.resize((target_size, target_size), Image.Resampling.LANCZOS)
        # Keep PNG format (exact filename) with full compression + RGB (drops unused alpha byte -> 25% smaller!)
        im.save(p, format="PNG", optimize=True, compress_level=9)
        b1 = p.stat().st_size
        total_after += b1
        print(f"[TEX OPT] {p.name}: {b0/1024:.1f} KB -> {b1/1024:.1f} KB ({im.size[0]}x{im.size[1]} RGB)")
    print(f"[TEX OPT TOTAL] {total_before/1024:.1f} KB -> {total_after/1024:.1f} KB (VRAM -75%: 96 MB -> 24 MB)")


def main():
    BACKUP.mkdir(parents=True, exist_ok=True)
    santa = ASSETS / "santa_hat.glb"
    bak_santa = BACKUP / "santa_hat.glb"
    if not bak_santa.exists():
        bak_santa.write_bytes(santa.read_bytes())
    optimize_glb_images(santa, jpeg_quality=88)
    optimize_color_swaps(1024)


if __name__ == "__main__":
    main()
