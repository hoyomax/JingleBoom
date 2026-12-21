"""
XmasSpace Real-Time GPU MR Live Player & Recorder (OpenGL 3.3 / ModernGL + C++17 xmas_sim.dll + MediaPipe).
Treats any street video (or live PC webcam) as the PICO Space Pro live VST passthrough camera feed,
runs 100% real-time streaming 3D head tracking + 480 Hz C++17 6-hat 12-bone physics + GPU PBR skinning +
GPU depth-only oval skull occlusion + real-time Disney cartoon magic trail & starburst VFX,
supporting BOTH live interactive mouse-pinch play AND live real-time wall-clock gameplay recording!
"""

import argparse
import ctypes
import math
import random
import subprocess
import sys
import time
from pathlib import Path

import cv2
import glfw
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from glb_loader import SkinnedGlbMesh, quat_xyzw_to_mat4, trs_to_mat4
from blessing_text_vfx import RealTimeBlessingTextVfx
from vfx_bridge import PCBlessingVfxHost

PROJECT_ROOT = Path(r"T:\PICO\圣诞")
TOOLS_DIR = PROJECT_ROOT / "Tools" / "LiveMRPlayer"
ASSETS_DIR = PROJECT_ROOT / "app" / "src" / "main" / "assets"
TEX_2K_DIR = PROJECT_ROOT / "Art" / "SantaHat" / "textures_2k"
QA_DIR = PROJECT_ROOT / "QA" / "StreetHatTest"
BUILDS_DIR = PROJECT_ROOT / "Builds"
OUTPUT_DIR = PROJECT_ROOT / "output"
FFMPEG = Path(r"C:\Program Files\DownloadHelper CoApp\ffmpeg.exe")
CN_FONT_PATH = Path(r"C:\Windows\Fonts\msyh.ttc")

# Synchronized native C++17 ABI (native/sim_world.h)
INPUT_SIZE = 128
OUTPUT_SIZE = 664
HAT_COUNT = 6
TRAY_SLOTS = 3
MAX_TARGETS = 3
COLOR_COUNT = 6
STYLE_COUNT = 9
SNOWBALL_COUNT = 4
OUT_HEADER_SIZE = 32
OUT_HAT_STRIDE = 96
OUT_SNOWBALL_BASE = 608
OUT_SNOWBALL_STRIDE = 12
OUT_HAT_STYLE_BASE = 656
OUT_PREFERRED_STYLE = 662
OUT_FOCUSED_TARGET = 10
OUT_WORN_COUNT = 14
OUT_EVENT = 15
OUT_EVENT_HAT = 16
OUT_REPLENISH_HAT = 17
OUT_HAT_COLOR_BASE = 18
OUT_FOCUSED_HAT = 30
OUT_GESTURE_FLAGS = 31

CMD_RECALL_ALL = 1
CMD_THROW_HAT = 3
CMD_RECOLOR_HAT = 4
CMD_SWIPE_DRESS_ALL = 5
CMD_THROW_SNOWBALL = 6
CMD_SET_STYLE = 7

EVT_LAUNCHED = 3
EVT_LANDED = 4
EVT_RECALLED = 5
EVT_RECOLORED = 8
EVT_SWIPE_ALL = 9
EVT_SNOWBALL_THROWN = 10
EVT_SNOWBALL_HIT = 11
EVT_STYLE_CHANGED = 12

COLOR_NAMES_ZH = ["圣诞红", "松林绿", "极光蓝", "浆果紫", "琥珀金", "糖果粉"]
STYLE_NAMES_ZH = [
    "经典圣诞帽",
    "中式福神帽",
    "奇幻地精帽",
    "中式虎头帽",
    "幸运牛仔帽",
    "锦鲤附体帽",
    "心想事成星愿帽",
    "柿柿如意福果帽",
    "中式财神帽",
]
STYLE_GLB_PATHS = [
    ASSETS_DIR / "santa_hat.glb",
    ASSETS_DIR / "hats" / "hat_01_fushen.glb",
    ASSETS_DIR / "hats" / "hat_02_goblin.glb",
    ASSETS_DIR / "hats" / "hat_03_tiger.glb",
    ASSETS_DIR / "hats" / "hat_04_cowboy.glb",
    ASSETS_DIR / "hats" / "hat_05_koi.glb",
    ASSETS_DIR / "hats" / "hat_06_star_beanie.glb",
    ASSETS_DIR / "hats" / "hat_07_persimmon.glb",
    ASSETS_DIR / "hats" / "hat_08_caishen.glb",
]
# Per-style visually verified ergonomic adult-head fit (meters in hat-local +Y, uniform scale)
STYLE_WEAR_FIT = {
    0: ( 0.000, 1.00),  # Santa (baseline)
    1: (-0.004, 1.08),  # Fushen (leveled + open cavity + sweeping silk ribbons)
    2: (-0.004, 1.08),  # Goblin (leveled + open cavity + curled velvet tail)
    3: (-0.004, 1.08),  # Tiger (leveled + open cavity -> fluffy fur sits right on hairline!)
    4: (-0.008, 1.05),  # Cowboy (snug molded leather crown + wide curved brim)
    5: (-0.006, 1.08),  # Koi (leveled fish visor + swimming organza fins)
    6: (-0.004, 1.00),  # Star Beanie (snug skull-hugging cable-knit fit on hairline + 3D Star Halo!)
    7: (-0.004, 1.08),  # Persimmon (snug unbroken velvet headband on hairline + bouncy green stem)
    8: (-0.006, 1.08),  # Caishen (leveled + open cavity -> gold yuanbao & twin 24K coins!)
}

# Camera optics matching real street lens (46 deg HFOV ~ 46mm DSLR)
HFOV_DEG = 46.0
EYE_Y = 1.55
FACE_WIDTH_M = 0.148
FACE_HEIGHT_M = 0.190

# ---------------- GLSL 330 Shaders ----------------

BACKDROP_VS = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    v_uv = in_uv;
    gl_Position = vec4(in_pos, 0.9999, 1.0);
}
"""

BACKDROP_FS = """
#version 330 core
uniform sampler2D u_tex;
in vec2 v_uv;
out vec4 f_color;
void main() {
    f_color = vec4(texture(u_tex, v_uv).rgb, 1.0);
}
"""

DEPTH_ONLY_VS = """
#version 330 core
in vec3 in_pos;
uniform mat4 u_mvp;
void main() {
    gl_Position = u_mvp * vec4(in_pos, 1.0);
}
"""

DEPTH_ONLY_FS = """
#version 330 core
out vec4 f_color;
void main() {
    f_color = vec4(0.0);
}
"""

SKINNED_HAT_VS = """
#version 330 core
layout(location = 0) in vec3 in_pos;
layout(location = 1) in vec3 in_norm;
layout(location = 2) in vec2 in_uv;
layout(location = 3) in vec4 in_joints;
layout(location = 4) in vec4 in_weights;

uniform mat4 u_view_proj;
uniform mat4 u_model;
uniform mat4 u_bones[12];

out vec3 v_world_pos;
out vec3 v_world_norm;
out vec2 v_uv;
out vec3 v_local_pos;
out vec3 v_local_norm;

void main() {
    ivec4 j = ivec4(in_joints + 0.5);
    mat4 skin =
        in_weights.x * u_bones[j.x] +
        in_weights.y * u_bones[j.y] +
        in_weights.z * u_bones[j.z] +
        in_weights.w * u_bones[j.w];

    vec4 skinned_pos = skin * vec4(in_pos, 1.0);
    vec4 world_pos = u_model * skinned_pos;
    mat3 norm_mat = mat3(u_model) * mat3(skin);

    v_world_pos = world_pos.xyz;
    v_world_norm = normalize(norm_mat * in_norm);
    v_uv = in_uv;
    v_local_pos = in_pos;
    v_local_norm = in_norm;
    gl_Position = u_view_proj * world_pos;
}
"""

SKINNED_HAT_FS = """
#version 330 core
uniform sampler2D u_base_tex;
uniform sampler2D u_rm_tex;
uniform sampler2D u_norm_tex;
uniform vec3 u_cam_pos;
uniform float u_ambient_boost;
uniform float u_is_worn;
uniform float u_cull_hollow;

in vec3 v_world_pos;
in vec3 v_world_norm;
in vec2 v_uv;
in vec3 v_local_pos;
in vec3 v_local_norm;

out vec4 f_color;

// Cotangent-frame tangent-space normal perturbation without requiring precomputed vertex tangents
vec3 perturbNormal(vec3 N, vec3 V, vec2 uv) {
    vec3 mapN = texture(u_norm_tex, uv).xyz * 2.0 - 1.0;
    mapN.xy *= 0.85;
    vec3 dp1 = dFdx(v_world_pos);
    vec3 dp2 = dFdy(v_world_pos);
    vec2 duv1 = dFdx(uv);
    vec2 duv2 = dFdy(uv);
    vec3 dp2perp = cross(dp2, N);
    vec3 dp1perp = cross(N, dp1);
    vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
    vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
    float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-6);
    mat3 TBN = mat3(T * invmax, B * invmax, N);
    return normalize(TBN * mapN);
}

void main() {
    if (u_is_worn > 0.5) {
        if (!gl_FrontFacing) discard;
        // Hollow cavity lining cull for Santa hat (style 0)
        if (u_cull_hollow > 0.5 && v_local_pos.y > 0.015 && v_local_pos.y < 0.195) {
            vec2 rel_xz = v_local_pos.xz - vec2(0.0, -0.040);
            vec2 ec = vec2(rel_xz.x / 0.092, rel_xz.y / 0.130);
            if (dot(ec, ec) < 1.0) {
                vec3 ln = normalize(v_local_norm);
                float r_len = length(rel_xz);
                float radial_out = (r_len > 1e-4) ? dot(ln.xz, rel_xz / r_len) : -1.0;
                if (radial_out < 0.16 && (radial_out < 0.02 || ln.y < -0.10)) {
                    discard;
                }
            }
        }
    }

    vec3 base_srgb = texture(u_base_tex, v_uv).rgb;
    vec3 albedo = pow(max(base_srgb, vec3(0.0)), vec3(2.2));
    vec3 rm = texture(u_rm_tex, v_uv).rgb;
    float roughness = clamp(rm.g, 0.14, 0.98);
    float metallic = clamp(rm.b, 0.0, 0.98);

    vec3 V = normalize(u_cam_pos - v_world_pos);
    vec3 N_geom = normalize(v_world_norm);
    if (!gl_FrontFacing) N_geom = -N_geom;
    vec3 N = perturbNormal(N_geom, V, v_uv);

    // Outdoor street daylight rig (warm key sun + soft overcast sky fill + subtle ground bounce)
    vec3 L_sun = normalize(vec3(0.45, 0.78, 0.42));
    vec3 L_fill = normalize(vec3(-0.62, 0.40, 0.65));

    // Soft wrapped diffuse for plush fabric/wool/leather, transitioning cleanly to metallic reflection on 24K gold!
    float ndl_sun = clamp((dot(N, L_sun) + 0.22 * (1.0 - metallic)) / (1.22 - 0.22 * metallic), 0.0, 1.0);
    float ndl_fill = clamp((dot(N, L_fill) + 0.35 * (1.0 - metallic)) / (1.35 - 0.35 * metallic), 0.0, 1.0);
    float hemi = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);

    vec3 key_light = vec3(0.95, 0.90, 0.84) * ndl_sun;
    vec3 fill_light = vec3(0.25, 0.29, 0.36) * ndl_fill;
    vec3 sky_amb = mix(vec3(0.11, 0.10, 0.10), vec3(0.22, 0.25, 0.30), hemi) * u_ambient_boost;

    vec3 diffuse_col = albedo * (1.0 - metallic * 0.88);
    vec3 F0 = mix(vec3(0.04), albedo, metallic);
    float ndv = max(dot(N, V), 0.0);
    float fresnel = pow(1.0 - ndv, 4.0);
    vec3 F = F0 + (vec3(1.0) - F0) * fresnel;

    // Physically calibrated specular for 24K gold coins, glossy jade, waxed leather, silk brocade & plush wool
    vec3 H_sun = normalize(L_sun + V);
    vec3 H_fill = normalize(L_fill + V);
    float spec_pow = mix(96.0, 6.0, roughness * roughness);
    float spec_gain = mix(0.20, 1.35, metallic) * (1.0 - roughness * 0.82);
    vec3 spec_sun = F * pow(max(dot(N, H_sun), 0.0), spec_pow) * spec_gain * vec3(1.10, 1.04, 0.94);
    vec3 spec_fill = F * pow(max(dot(N, H_fill), 0.0), spec_pow * 0.5) * spec_gain * 0.35 * vec3(0.75, 0.86, 1.0);

    // Smooth procedural daylight sky/warm-horizon IBL reflection for gleaming 24K pure gold & glossy emerald jade!
    vec3 R = reflect(-V, N);
    float ry = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 env_sky = mix(vec3(0.26, 0.21, 0.16), vec3(0.92, 0.96, 1.05), smoothstep(0.32, 0.82, ry));
    env_sky += vec3(0.55, 0.44, 0.24) * pow(max(dot(R, L_sun), 0.0), 8.0) * (1.0 - roughness);
    vec3 env_refl = env_sky * F * mix(0.08, 0.92, metallic) * (1.0 - roughness * 0.72);

    // Soft velvet/plush fuzz rim sheen (non-metallic fabrics only)
    vec3 fuzz_sheen = mix(albedo, vec3(0.95, 0.90, 0.82), 0.35) * pow(1.0 - ndv, 3.6) * 0.16 * (1.0 - metallic);

    vec3 lit = diffuse_col * (key_light + fill_light + sky_amb) + spec_sun + spec_fill + env_refl + fuzz_sheen;
    lit = clamp((lit * (2.51 * lit + 0.03)) / (lit * (2.43 * lit + 0.59) + 0.14), 0.0, 1.0);
    vec3 srgb = pow(lit, vec3(1.0 / 2.2));
    f_color = vec4(srgb, 1.0);
}
"""

# Multi-Style Feature-Film Disney & Celestial VFX GLSL 330 Shader:
# kind 0 = intricate 8-ray filigree diamond star (4 needle main spikes + 4 45-deg glints + spectral halo)
# kind 1 = ultra-fine shimmering pixie-dust glitter mote (pinpoint diamond spark)
# kind 2 = Style 1 silky prismatic fairy-dust ribbon with traveling glitter beads
# kind 3 = expanding delicate iridescent magic halo ring (landing & replenish wand-tap)
# kind 4 = delicate 6-pointed Christmas frost/starlight crystal glint
# kind 5 = Style 3 (C4) soft layered procedural fBm wispy celestial nebula mist puff
# kind 6 = Style 3 (C4) cinematic photographic lens bokeh circle with luminous edge rim
# kind 7 = Style 2 (A2) sheer gossamer translucent silk-veil ribbon (bright dual filaments + speckled mesh)
# kind 8 = Style 3 (C4) razor-fine incandescent copper-gold shooting comet light filament
STAR_VS = """
#version 330 core
in vec3 in_pos;
in vec2 in_uv;
in vec4 in_col;
in float in_kind;

uniform mat4 u_view_proj;

out vec2 v_uv;
out vec4 v_col;
out float v_kind;

void main() {
    v_uv = in_uv;
    v_col = in_col;
    v_kind = in_kind;
    gl_Position = u_view_proj * vec4(in_pos, 1.0);
}
"""

STAR_FS = """
#version 330 core
uniform float u_time;
in vec2 v_uv;
in vec4 v_col;
in float v_kind;
out vec4 f_color;

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.52;
    for (int i = 0; i < 4; ++i) {
        v += a * vnoise(p);
        p = p * 2.07 + vec2(1.7, 9.2);
        a *= 0.5;
    }
    return v;
}

void main() {
    // Premultiplied-alpha luminous output: f_color = vec4(emissive_rgb, tint_alpha)
    // With glBlendFunc(ONE, ONE_MINUS_SRC_ALPHA), tint_alpha preserves deep sapphire / turquoise / magenta /
    // copper saturation even over bright daytime buildings while emissive_rgb glows crisply like real magic!

    // --- Ribbon / Filament kinds (v_uv.x = along length [0..1], v_uv.y = cross [-1..1]) ---
    if (v_kind > 1.5 && v_kind < 2.5) {
        // Kind 2 (Style 1 Classic): Silky prismatic fairy-dust ribbon (zero grey outer fringe)
        float d = abs(v_uv.y);
        float u = v_uv.x;
        float core = exp(-d * d * 24.0);
        float mid_glow = exp(-d * d * 5.2) * 0.72;
        float mist = exp(-d * d * 2.0) * 0.24;
        float shimmer = 0.82 + 0.32 * sin(u * 42.0 - u_time * 18.0 + d * 8.0) * sin(u * 19.0 + u_time * 11.0);
        float tail_fade = smoothstep(0.0, 0.28, u) * smoothstep(1.0, 0.92, u * 0.95);
        float lum = (core * 1.30 + mid_glow + mist) * v_col.a * tail_fade * shimmer;
        vec3 prism = hsv2rgb(vec3(fract(u * 0.65 - u_time * 0.25 + 0.12), 0.78, 1.0));
        vec3 tinted = mix(v_col.rgb, prism, 0.48 * (1.0 - core));
        vec3 col = mix(tinted, vec3(1.0, 0.99, 0.94), core * 0.80);
        float occ = clamp((lum - 0.30) * 0.45, 0.0, 0.50);
        f_color = vec4(col * lum, occ);
        return;
    }
    if (v_kind > 6.5 && v_kind < 7.5) {
        // Kind 7 (Style 2 A2 Aurora Helix): Smooth luminous translucent electric-cyan & orchid-magenta silk ribbon (zero cog-wheel edges!)
        float d = abs(v_uv.y);
        float u = v_uv.x;
        float core_silk = exp(-d * d * 14.0) * 1.05;
        float soft_veil = exp(-d * d * 3.8) * 0.62 * smoothstep(1.0, 0.15, d);
        float shimmer = 0.84 + 0.26 * sin(u * 28.0 - u_time * 12.0 + d * 4.0);
        float tail_fade = smoothstep(0.0, 0.24, u) * smoothstep(1.0, 0.90, u * 0.95);
        float lum = (core_silk + soft_veil) * shimmer * v_col.a * tail_fade;
        vec3 col = mix(v_col.rgb, vec3(1.0, 0.98, 0.94), clamp(core_silk * 0.56, 0.0, 1.0));
        float occ = clamp((lum - 0.22) * 0.42, 0.0, 0.46);
        f_color = vec4(col * lum * 1.15, occ);
        return;
    }
    if (v_kind > 7.5 && v_kind < 8.5) {
        // Kind 8 (Style 3 C4 Celestial Nebula): Razor-fine incandescent copper-gold shooting comet light filament!
        float d = abs(v_uv.y);
        float u = v_uv.x;
        float razor_core = exp(-d * d * 75.0) * 2.05;
        float warm_sheath = exp(-d * d * 9.0) * 0.78;
        float flare_knot = 0.85 + 0.45 * pow(0.5 + 0.5 * sin(u * 16.0 - u_time * 10.0), 4.0);
        float tail_fade = smoothstep(0.0, 0.24, u) * smoothstep(1.0, 0.92, u * 0.95);
        float lum = (razor_core + warm_sheath) * flare_knot * v_col.a * tail_fade;
        vec3 col = mix(v_col.rgb, vec3(1.0, 0.97, 0.88), clamp(razor_core * 0.68, 0.0, 1.0));
        float occ = clamp((lum - 0.24) * 0.45, 0.0, 0.52);
        f_color = vec4(col * lum * 1.18, occ);
        return;
    }

    // --- Billboarded Particle kinds (v_uv in [-1..1]) ---
    vec2 p = v_uv;
    float r = length(p);
    if (r > 1.0) discard;
    float edge_zero = smoothstep(1.0, 0.72, r);

    if (v_kind < 0.5) {
        // Kind 0: Intricate 8-ray filigree Disney star (zero dark halo; crisp chromatic glow)
        vec2 ap = abs(p);
        float ray_main = exp(-ap.y * 28.0) * smoothstep(1.0, 0.03, ap.x)
                       + exp(-ap.x * 28.0) * smoothstep(1.0, 0.03, ap.y);
        vec2 p45 = abs(vec2(p.x + p.y, p.x - p.y) * 0.70710678);
        float ray_diag = (exp(-p45.y * 36.0) * smoothstep(0.62, 0.02, p45.x)
                        + exp(-p45.x * 36.0) * smoothstep(0.62, 0.02, p45.y)) * 0.76;
        float diamond = smoothstep(0.16, 0.02, ap.x + ap.y) * 1.45;
        float core = exp(-r * r * 42.0) * 1.65;
        float ring = exp(-pow((r - 0.24) * 16.0, 2.0)) * 0.28;
        float aura = exp(-r * r * 6.5) * 0.36 * edge_zero;

        float intensity = clamp(ray_main * 1.00 + ray_diag + diamond + core + ring + aura, 0.0, 2.2) * v_col.a;
        float ang = atan(p.y, p.x);
        vec3 spectral = hsv2rgb(vec3(fract(ang * 0.15915 + u_time * 0.35), 0.74, 1.0));
        vec3 mid_col = mix(v_col.rgb, spectral, 0.26 * smoothstep(0.15, 0.85, r));
        vec3 col = mix(mid_col, vec3(1.0, 0.99, 0.95), clamp(core * 0.64 + diamond * 0.44 + ray_main * 0.22, 0.0, 1.0));
        // Pure additive in soft outer glow (occ=0) so ZERO grey/brown circles ever appear!
        float occ = clamp((intensity - 0.42) * 0.38, 0.0, 0.42);
        f_color = vec4(col * intensity, occ);
    } else if (v_kind < 1.5) {
        // Kind 1: Ultra-fine shimmering pixie-dust pinpoint glitter speck (pure jewel sparkle, zero dark disc!)
        float pin = exp(-r * r * 64.0) * 1.80;
        float halo = exp(-r * r * 14.0) * 0.42 * edge_zero;
        float cross_glint = (exp(-abs(p.y) * 32.0) * smoothstep(0.66, 0.0, abs(p.x))
                           + exp(-abs(p.x) * 32.0) * smoothstep(0.66, 0.0, abs(p.y))) * 0.52;
        float lum = clamp(pin + halo + cross_glint, 0.0, 1.85) * v_col.a;
        vec3 col = mix(v_col.rgb, vec3(1.0, 0.99, 0.95), clamp(pin * 0.68, 0.0, 1.0));
        float occ = clamp((lum - 0.50) * 0.35, 0.0, 0.36);
        f_color = vec4(col * lum, occ);
    } else if (v_kind < 3.5) {
        // Kind 3: Expanding delicate iridescent fairy ring (pure additive iridescent light!)
        float ang = atan(p.y, p.x);
        float scallop = 0.03 * sin(ang * 12.0 + u_time * 9.0);
        float ring_d = abs(r - (0.78 + scallop));
        float crisp_ring = exp(-ring_d * ring_d * 280.0) * 1.25;
        float soft_ring = exp(-ring_d * ring_d * 48.0) * 0.42 * edge_zero;
        float beads = (0.72 + 0.38 * sin(ang * 16.0 - u_time * 14.0));
        float lum = (crisp_ring + soft_ring) * beads * v_col.a;
        vec3 rainbow = hsv2rgb(vec3(fract(ang * 0.15915 * 2.0 + u_time * 0.5), 0.78, 1.0));
        vec3 col = mix(mix(v_col.rgb, rainbow, 0.58), vec3(1.0, 0.99, 0.96), crisp_ring * 0.58);
        f_color = vec4(col * lum, 0.0);
    } else if (v_kind < 4.5) {
        // Kind 4: Crisp lacy 6-pointed Christmas snowflake crystal (reads clearly over daylight & dark backgrounds!)
        float ang = atan(p.y, p.x);
        float sector = mod(ang + 3.14159265, 1.04719755) - 0.52359877;
        vec2 fp = vec2(r * cos(sector), abs(r * sin(sector)));
        float main_arm = exp(-fp.y * 30.0) * smoothstep(0.96, 0.05, fp.x);
        float b1 = exp(-abs(fp.y - max(0.0, fp.x - 0.32) * 0.86) * 36.0) * smoothstep(0.62, 0.34, fp.x) * step(0.32, fp.x);
        float b2 = exp(-abs(fp.y - max(0.0, fp.x - 0.56) * 0.86) * 38.0) * smoothstep(0.84, 0.56, fp.x) * step(0.56, fp.x);
        float hex_ring = exp(-pow((fp.x - 0.22) * 26.0, 2.0)) * step(fp.x, 0.30) * 0.65;
        float core = exp(-r * r * 28.0) * 1.38;
        float aura = exp(-r * r * 6.5) * 0.30 * edge_zero;
        float crystal = clamp(main_arm * 1.15 + (b1 + b2) * 0.92 + hex_ring + core, 0.0, 2.0);
        float lum = clamp(crystal + aura, 0.0, 2.2) * v_col.a;
        vec3 col = mix(v_col.rgb, vec3(0.98, 0.995, 1.0), clamp(core * 0.65 + main_arm * 0.50 + (b1 + b2) * 0.45, 0.0, 1.0));
        // Zero occlusion in outer glow so snowflakes stay pure crisp snow-white with ZERO grey halo!
        float occ = clamp((crystal - 0.42) * v_col.a * 0.52, 0.0, 0.52);
        f_color = vec4(col * lum, occ);
    } else if (v_kind < 5.5) {
        // Kind 5 (Style 3 C4): Translucent luminous cosmic sapphire & burnt-copper fBm nebula mist cloud!
        float n = fbm(p * 2.8 + vec2(u_time * 0.32, -u_time * 0.20));
        float radial = pow(smoothstep(0.92, 0.04, r), 2.35);
        float cloud = radial * smoothstep(0.26, 0.82, n) * v_col.a;
        vec3 col = mix(v_col.rgb * 0.95, v_col.rgb * 1.60 + vec3(0.14, 0.08, 0.04), n);
        float occ = clamp(cloud * 0.14, 0.0, 0.20);
        f_color = vec4(col * cloud * 0.95, occ);
        return;
    } else if (v_kind < 6.5) {
        // Kind 6 (Style 3 C4): Creamy soft out-of-focus cinematic bokeh orb (zero dark rim, pure luminous lens blur!)
        float disc = smoothstep(0.94, 0.22, r) * edge_zero;
        float soft_center = exp(-r * r * 4.2);
        float lum = (disc * 0.46 + soft_center * 0.72) * v_col.a;
        vec3 col = mix(v_col.rgb, vec3(1.0, 0.95, 0.84), soft_center * 0.50);
        float occ = clamp((lum - 0.32) * 0.32, 0.0, 0.32);
        f_color = vec4(col * lum, occ);
    } else if (v_kind < 9.5) {
        // Kind 9 (X-Ref 17.5-18.5s): High-impact kinetic shockwave blast ring with turbulent frost-energy filaments!
        float ang = atan(p.y, p.x);
        float turb = (fbm(vec2(ang * 3.5 + u_time * 4.0, r * 6.0)) - 0.5) * 0.14;
        float ring_r = 0.76 + turb;
        float rd = abs(r - ring_r);
        float core_wave = exp(-rd * rd * 220.0) * 1.95;
        float plasma_wake = exp(-pow(max(0.0, ring_r - r) * 5.5, 2.0)) * smoothstep(ring_r + 0.06, ring_r - 0.02, r) * 0.75;
        float arc = pow(vnoise(vec2(ang * 14.0 - u_time * 12.0, r * 10.0)), 3.2) * exp(-rd * rd * 45.0) * 2.2;
        float lum = (core_wave + plasma_wake + arc) * v_col.a * edge_zero;
        vec3 col = mix(v_col.rgb, vec3(1.0, 0.99, 1.0), clamp(core_wave * 0.65 + arc * 0.55, 0.0, 1.0));
        float occ = clamp((lum - 0.45) * 0.30, 0.0, 0.38);
        f_color = vec4(col * lum * 1.25, occ);
    } else {
        // Kind 10 (X-Ref 5.4s & 17.5-19.0s): Blazing impact flash + jagged glowing frost-crystal fracture crater!
        float ang = atan(p.y, p.x);
        float n_ang = fbm(vec2(ang * 4.2 + 2.1, r * 4.5));
        float crack_wave = abs(sin(ang * 7.0 + n_ang * 4.8));
        float cracks = exp(-crack_wave * 18.0) * smoothstep(0.95, 0.08, r) * smoothstep(0.02, 0.18, r);
        float sub_cracks = exp(-abs(sin(ang * 13.0 - n_ang * 6.5)) * 22.0) * smoothstep(0.82, 0.15, r) * 0.72;
        float flash_core = exp(-r * r * 14.0) * 2.15;
        float radial_blast = exp(-r * r * 3.8) * (0.45 + 0.65 * n_ang) * edge_zero;
        float lum = (flash_core + (cracks * 1.55 + sub_cracks) + radial_blast * 0.65) * v_col.a;
        vec3 hot = vec3(1.0, 0.99, 1.0);
        vec3 edge_tint = mix(v_col.rgb, vec3(0.95, 0.40, 0.98), clamp(r * 0.85, 0.0, 1.0));
        vec3 col = mix(edge_tint, hot, clamp(flash_core * 0.72 + cracks * 0.52, 0.0, 1.0));
        float occ = clamp((lum - 0.38) * 0.34, 0.0, 0.42);
        f_color = vec4(col * lum * 1.22, occ);
    }
}
"""

# Procedural Snowball & Impact Shatter GLSL 330 Shader (ported from E:\1217\雪球\Snowball_V3 Snow.usf!)
# kind 0 = Ray-marched 3D hand-packed spinning snowball (hull SDF + thumb/palm dent + sky/sun snow lighting + ice crystal facets!)
# kind 1 = Fractured chunky irregular snow clump (3D bump-lit sunlit snow + cool winter shadow + ice sparkle)
# kind 2 = Wet-adhesion snow splat lobe / falling snow crumb
# kind 3 = Billowing cold fBm snow powder puff cloud
# kind 4 = Sparkling sunlit ice-crystal flake speck
SNOW_VS = """
#version 330 core
in vec3 in_pos;
in vec2 in_uv;
in vec4 in_col;   // rgb = tint/seed(x=seed, y=spin_pitch, z=spin_yaw), a = opacity (includes near-ground fade!)
in float in_kind;

uniform mat4 u_view_proj;

out vec2 v_uv;
out vec4 v_col;
out float v_kind;

void main() {
    v_uv = in_uv;
    v_col = in_col;
    v_kind = in_kind;
    gl_Position = u_view_proj * vec4(in_pos, 1.0);
}
"""

SNOW_FS = """
#version 330 core
uniform float u_time;
in vec2 v_uv;
in vec4 v_col;
in float v_kind;
out vec4 f_color;

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float n3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0,0,0));
    float n100 = hash31(i + vec3(1,0,0));
    float n010 = hash31(i + vec3(0,1,0));
    float n110 = hash31(i + vec3(1,1,0));
    float n001 = hash31(i + vec3(0,0,1));
    float n101 = hash31(i + vec3(1,0,1));
    float n011 = hash31(i + vec3(0,1,1));
    float n111 = hash31(i + vec3(1,1,1));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float snoise(vec3 p) { return n3(p) * 2.0 - 1.0; }

mat2 rot2(float a) {
    float s = sin(a), c = cos(a);
    return mat2(c, -s, s, c);
}

// Fast smooth hand-packed snowball SDF (zero contour stepping on close-up tray snowball!)
float snowHullMarch(vec3 p, vec3 shift) {
    vec3 q = p + shift;
    float d = length(p) - 0.90;
    float mass = 0.090 * snoise(q * 2.45) + 0.052 * snoise(q * 6.2) + 0.020 * snoise(q * 13.5);
    return d - mass * 0.92;
}

float snowHull(vec3 p, vec3 shift, float jag, float is_packed) {
    vec3 q = p + shift;
    float d = length(p) - 0.90;
    float broad = snoise(q * 2.45);
    float mass = 0.090 * broad + 0.052 * snoise(q * 6.2) + 0.022 * snoise(q * 13.5) + 0.010 * snoise(q * 28.0);
    return d - mass * jag;
}

// Cool sky ambient + warm daylight key + subsurface scattering + sparse crystalline facets (Snow.usf lightSnow!)
vec3 lightSnow(vec3 p, vec3 N, vec3 coarse, vec3 shift, float ao) {
    vec3 L = normalize(vec3(0.55, 0.72, 0.42));
    vec3 q = p + shift;
    float grain = n3(q * 26.0);
    float crystal = n3(q * 58.0);
    float nl = dot(N, L);
    float wrap = clamp((dot(coarse, L) + 0.52) / 1.52, 0.0, 1.0);
    float sky_up = clamp(0.5 + 0.5 * coarse.y, 0.0, 1.0);
    // Cool wintry shadow -> crisp sky-lit snow blue-white
    vec3 indirect = mix(vec3(0.42, 0.52, 0.68), vec3(0.76, 0.84, 0.96), sky_up);
    indirect += vec3(0.12, 0.14, 0.16) * clamp(N.z, 0.0, 1.0);
    float sun = clamp(0.65 * wrap + 0.25 * max(nl, 0.0) + 0.14 * pow(wrap, 2.6), 0.0, 1.2);
    vec3 direct = vec3(0.95, 0.90, 0.84) * (sun * 0.76);
    vec3 rgb = (indirect * 0.72 + direct) * (1.0 + (grain - 0.5) * 0.18 + (crystal - 0.5) * 0.16) * ao;
    // Subsurface rim glow + sparse sparkling ice facets!
    float rim = pow(clamp(1.0 - max(coarse.z, 0.0), 0.0, 1.0), 2.4) * clamp(dot(coarse, L) + 0.35, 0.0, 1.0);
    float facets = smoothstep(0.76, 0.96, crystal) * smoothstep(0.42, 0.80, grain);
    rgb += rim * vec3(0.28, 0.34, 0.42) + facets * (0.35 + sun * 0.85) * vec3(1.0, 0.98, 0.94);
    // Filmic soft shoulder keeps snowy highlights fluffy & detailed (never flat chalky white!)
    return min(rgb, vec3(0.84)) + 0.16 * (1.0 - exp(-max(rgb - 0.84, vec3(0.0)) * 4.5));
}

void main() {
    vec2 xy = v_uv;
    float r2 = dot(xy, xy);
    if (r2 > 1.0) discard;
    float seed = v_col.r;
    float alpha_in = v_col.a;
    if (alpha_in <= 0.004) discard;

    if (v_kind < 0.5) {
        // Kind 0: Ray-marched 3D hand-packed spinning snowball!
        vec3 shift = vec3(seed * 13.7, seed * 5.3, seed * 17.1);
        float pitch = v_col.g;
        float yaw = v_col.b;
        float z = sqrt(max(0.0, 1.02 - r2));
        vec3 ro = vec3(xy, z);
        float t = 0.0;
        float t_prev = 0.0;
        float nearest = 1.0;
        vec3 bestP = ro;
        for (int i = 0; i < 24; ++i) {
            vec3 p = vec3(xy, z - t);
            p.yz = rot2(pitch) * p.yz;
            p.xz = rot2(yaw) * p.xz;
            float d = snowHullMarch(p, shift);
            if (d < nearest) { nearest = d; bestP = p; }
            if (d < 0.008) {
                // Single bisection refinement step eliminates all ray-march contour rings on close-up tray snowballs!
                float tm = 0.5 * (t_prev + t);
                vec3 pm = vec3(xy, z - tm);
                pm.yz = rot2(pitch) * pm.yz;
                pm.xz = rot2(yaw) * pm.xz;
                if (snowHullMarch(pm, shift) < 0.004) bestP = pm;
                break;
            }
            if (z - t < -0.95) break;
            t_prev = t;
            t += max(d * 0.68, 0.022);
        }
        if (nearest > 0.036) discard;
        vec3 e = vec3(0.022, 0.0, 0.0);
        vec3 g = vec3(
            snowHull(bestP + e.xyy, shift, 0.95, 1.0) - snowHull(bestP - e.xyy, shift, 0.95, 1.0),
            snowHull(bestP + e.yxy, shift, 0.95, 1.0) - snowHull(bestP - e.yxy, shift, 0.95, 1.0),
            snowHull(bestP + e.yyx, shift, 0.95, 1.0) - snowHull(bestP - e.yyx, shift, 0.95, 1.0)
        );
        vec3 N = normalize(g + normalize(bestP) * 0.06);
        vec3 coarse = normalize(bestP);
        N.xz = rot2(-yaw) * N.xz; N.yz = rot2(-pitch) * N.yz;
        coarse.xz = rot2(-yaw) * coarse.xz; coarse.yz = rot2(-pitch) * coarse.yz;
        float ao = clamp(0.76 + 0.24 * length(bestP), 0.55, 1.0);
        vec3 col = lightSnow(bestP, normalize(mix(coarse, N, 0.78)), coarse, shift, ao);
        float edge_a = clamp((0.024 - nearest) / 0.016, 0.0, 1.0);
        f_color = vec4(col, edge_a * alpha_in);
        return;
    }

    float r = sqrt(r2);
    vec3 q = vec3(xy * 2.5, seed * 47.0);
    if (v_kind < 2.5) {
        // Kind 1 (Broken chunky snow clump) & Kind 2 (Wet-adhesion snow splat / crumb)
        float jag_amp = (v_kind < 1.5) ? 0.34 : 0.28;
        float a = snoise(q * 1.4) * 0.62 + snoise(q * 3.8) * 0.28 + snoise(q * 8.5) * 0.14;
        float rj = r + jag_amp * a;
        float mask = smoothstep(0.92, 0.64, rj);
        if (mask <= 0.01) discard;
        vec3 coarse = normalize(vec3(xy, sqrt(max(0.05, 1.0 - r2))));
        vec3 bump = vec3(snoise(q * 6.5), snoise(q * 6.5 + 17.3), snoise(q * 6.5 - 11.7)) * 0.35;
        vec3 N = normalize(coarse + bump);
        float ao = clamp(0.78 - 0.16 * a, 0.55, 1.0);
        // Pure matte photorealistic winter snow lighting (ZERO glow / ZERO neon rim!)
        vec3 col = lightSnow(vec3(xy, 0.5), N, coarse, vec3(seed * 23.0), ao);
        f_color = vec4(col, mask * alpha_in);
    } else if (v_kind < 3.5) {
        // Kind 3: Realistic matte cold snow-powder puff cloud (natural daylight white + cool winter shadow, zero emissive glow!)
        float fog = n3(q * 2.2) * 0.62 + n3(q * 5.8) * 0.28 + n3(q * 12.0) * 0.16;
        float soft = pow(clamp(1.0 - r2, 0.0, 1.0), 2.2) * fog;
        vec3 col = mix(vec3(0.74, 0.80, 0.88), vec3(0.94, 0.95, 0.97), clamp(xy.y * 0.5 + 0.55, 0.0, 1.0));
        f_color = vec4(col, clamp(soft * 1.15 * alpha_in, 0.0, 0.76));
    } else {
        // Kind 4: Realistic matte snow granule / drifting flake (zero neon glint!)
        float mask = smoothstep(0.90, 0.22, r) * (0.72 + 0.28 * n3(q * 3.0));
        vec3 col = mix(vec3(0.84, 0.88, 0.94), vec3(0.96, 0.97, 0.98), clamp(xy.y * 0.5 + 0.55, 0.0, 1.0));
        f_color = vec4(col, clamp(mask * 0.85 * alpha_in, 0.0, 0.92));
    }
}
"""


def make_perspective(hfov_deg: float, aspect: float, near: float = 0.05, far: float = 50.0) -> np.ndarray:
    fx = 1.0 / math.tan(math.radians(hfov_deg * 0.5))
    fy = fx * aspect
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = fx
    m[1, 1] = fy
    m[2, 2] = -(far + near) / (far - near)
    m[2, 3] = -(2.0 * far * near) / (far - near)
    m[3, 2] = -1.0
    return m


def make_view(eye_y: float) -> np.ndarray:
    m = np.eye(4, dtype=np.float32)
    m[1, 3] = -eye_y
    return m


def build_uv_sphere(stacks: int = 16, slices: int = 24):
    verts = []
    indices = []
    for i in range(stacks + 1):
        phi = math.pi * i / stacks
        sp, cp = math.sin(phi), math.cos(phi)
        for j in range(slices + 1):
            theta = 2.0 * math.pi * j / slices
            verts.append((sp * math.cos(theta), cp, sp * math.sin(theta)))
    stride = slices + 1
    for i in range(stacks):
        for j in range(slices):
            a = i * stride + j
            b = a + 1
            c = a + stride
            d = c + 1
            indices.extend([a, c, b, b, c, d])
    return np.array(verts, dtype=np.float32), np.array(indices, dtype=np.uint32)


def mat3_to_quat_xyzw(R: np.ndarray):
    U, _, Vt = np.linalg.svd(R)
    M = U @ Vt
    if np.linalg.det(M) < 0:
        U[:, -1] *= -1
        M = U @ Vt
    tr = M[0, 0] + M[1, 1] + M[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s; x = (M[2, 1] - M[1, 2]) / s; y = (M[0, 2] - M[2, 0]) / s; z = (M[1, 0] - M[0, 1]) / s
    elif M[0, 0] > M[1, 1] and M[0, 0] > M[2, 2]:
        s = math.sqrt(1.0 + M[0, 0] - M[1, 1] - M[2, 2]) * 2.0
        w = (M[2, 1] - M[1, 2]) / s; x = 0.25 * s; y = (M[0, 1] + M[1, 0]) / s; z = (M[0, 2] + M[2, 0]) / s
    elif M[1, 1] > M[2, 2]:
        s = math.sqrt(1.0 + M[1, 1] - M[0, 0] - M[2, 2]) * 2.0
        w = (M[0, 2] - M[2, 0]) / s; x = (M[0, 1] + M[1, 0]) / s; y = 0.25 * s; z = (M[1, 2] + M[2, 1]) / s
    else:
        s = math.sqrt(1.0 + M[2, 2] - M[0, 0] - M[1, 1]) * 2.0
        w = (M[1, 0] - M[0, 1]) / s; x = (M[0, 2] + M[2, 0]) / s; y = (M[1, 2] + M[2, 1]) / s; z = 0.25 * s
    n = math.sqrt(x * x + y * y + z * z + w * w)
    return (x / n, y / n, z / n, w / n)


def project_stage_to_px(pos, w, h, fx, fy, cx, cy):
    depth = -pos[2]
    if depth <= 0.05:
        return None
    return (cx + fx * (pos[0] / depth), cy - fy * ((pos[1] - EYE_Y) / depth))


class NativeSimWorld:
    """Direct ctypes binding to production C++17 `xmas_sim.dll` (exact native/sim_world.h)."""

    def __init__(self, dll_path: Path):
        self.dll = ctypes.CDLL(str(dll_path))
        self.dll.xmas_create.restype = ctypes.c_void_p
        self.dll.xmas_destroy.argtypes = [ctypes.c_void_p]
        self.dll.xmas_seed.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        self.dll.xmas_reset.argtypes = [ctypes.c_void_p]
        self.dll.xmas_tick.argtypes = [
            ctypes.c_void_p, ctypes.c_float,
            ctypes.POINTER(ctypes.c_float), ctypes.c_int,
            ctypes.POINTER(ctypes.c_float), ctypes.c_int,
        ]
        self.handle = self.dll.xmas_create()
        self.in_buf = np.zeros(INPUT_SIZE, dtype=np.float32)
        self.out_buf = np.zeros(OUTPUT_SIZE, dtype=np.float32)
        self._in_ptr = self.in_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        self._out_ptr = self.out_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_float))

    def seed(self, hx, hy, hz, fx, fy, fz):
        self.dll.xmas_seed(self.handle, hx, hy, hz, fx, fy, fz)

    def reset(self):
        self.dll.xmas_reset(self.handle)

    def tick(self, dt: float) -> np.ndarray:
        self.dll.xmas_tick(self.handle, float(dt), self._in_ptr, INPUT_SIZE, self._out_ptr, OUTPUT_SIZE)
        return self.out_buf

    def close(self):
        if self.handle:
            self.dll.xmas_destroy(self.handle)
            self.handle = None


class RealTimeHeadTracker:
    """Strict causal streaming multi-face MediaPipe FaceLandmarker (up to 3 simultaneous people) with oval skull center & zero-neck-drop exit gate."""

    def __init__(self, w: int, h: int, hfov_deg: float):
        self.w = w
        self.h = h
        self.fx = (w * 0.5) / math.tan(math.radians(hfov_deg * 0.5))
        self.fy = self.fx
        self.cx = w * 0.5
        self.cy = h * 0.5

        self.model_bytes = (QA_DIR / "face_landmarker.task").read_bytes()
        opts = mp_vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_buffer=self.model_bytes),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_faces=MAX_TARGETS,
            min_face_detection_confidence=0.42,
            min_face_presence_confidence=0.48,
            min_tracking_confidence=0.48,
            output_facial_transformation_matrixes=True,
        )
        self.detector = mp_vision.FaceLandmarker.create_from_options(opts)
        self.roi_detector = None
        self.last_roi_box = None
        self.roi_fastpath = False
        self.slot_anchors = [None] * MAX_TARGETS
        self.slot_depths = [None] * MAX_TARGETS
        self.slot_last = [None] * MAX_TARGETS
        self.ts_ms = 0

    def _ensure_roi_detector(self):
        if self.roi_detector is None:
            opts_roi = mp_vision.FaceLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_buffer=self.model_bytes),
                running_mode=mp_vision.RunningMode.VIDEO,
                num_faces=MAX_TARGETS,
                min_face_detection_confidence=0.22,
                min_face_presence_confidence=0.22,
                min_tracking_confidence=0.22,
                output_facial_transformation_matrixes=True,
            )
            self.roi_detector = mp_vision.FaceLandmarker.create_from_options(opts_roi)
        return self.roi_detector

    def reset_stream(self):
        self.slot_anchors = [None] * MAX_TARGETS
        self.slot_depths = [None] * MAX_TARGETS
        self.slot_last = [None] * MAX_TARGETS
        self.last_roi_box = None
        self.roi_fastpath = False

    def _build_face_state(self, slot: int, lms, M4_raw):
        p_l = np.array([lms[234].x * self.w, lms[234].y * self.h])
        p_r = np.array([lms[454].x * self.w, lms[454].y * self.h])
        p_forehead = np.array([lms[10].x * self.w, lms[10].y * self.h])
        p_chin = np.array([lms[152].x * self.w, lms[152].y * self.h])
        eye_top_y = min(lms[33].y, lms[263].y)

        if M4_raw is not None:
            M4 = np.asarray(M4_raw, dtype=np.float64)
            R = M4[:3, :3].copy()
            for col in range(3):
                n = np.linalg.norm(R[:, col])
                if n > 1e-6:
                    R[:, col] /= n
        else:
            R = np.eye(3, dtype=np.float64)

        cos_yaw = max(abs(float(R[0, 0])), 0.56)
        face_w_unyaw = float(np.linalg.norm(p_r - p_l)) / cos_yaw
        face_h_px = float(np.linalg.norm(p_forehead - p_chin))

        forehead_inside = (0.032 * self.w <= p_forehead[0] <= 0.968 * self.w) and (0.040 * self.h <= p_forehead[1] <= 0.95 * self.h)
        eyes_inside = (0.076 <= eye_top_y <= 0.94)
        aspect_ok = (face_h_px / max(face_w_unyaw, 12.0)) >= 0.84

        if not (forehead_inside and eyes_inside and aspect_ok):
            base = dict(self.slot_last[slot]) if self.slot_last[slot] else {
                "pos": [0.0, 1.6, -2.0], "quat": [0.0, 0.0, 0.0, 1.0], "scale": 0.97, "confidence": 0.0
            }
            base["valid"] = True
            base["in_frame"] = False
            return base

        depth_w = self.fx * FACE_WIDTH_M / max(face_w_unyaw, 14.0)
        depth_h = self.fy * FACE_HEIGHT_M / max(face_h_px, 16.0)
        raw_depth = float(np.clip(depth_w * 0.35 + depth_h * 0.65, 0.70, 10.5))
        prev_d = self.slot_depths[slot]
        smooth_d = raw_depth if prev_d is None else (prev_d * 0.52 + raw_depth * 0.48)
        self.slot_depths[slot] = smooth_d

        sx = ((p_forehead[0] - self.cx) / self.fx) * smooth_d
        sy = EYE_Y - ((p_forehead[1] - self.cy) / self.fy) * smooth_d
        sz = -smooth_d

        head_fwd = R[:, 2]
        head_up = R[:, 1]
        # Pitch-adaptive snug forehead seat: when looking straight ahead, hugs forehead cleanly;
        # when throwing head way back laughing (pitch_up > 0.2), rides naturally back onto the crown
        # so wide brims (like Cowboy Hat) NEVER drop down across the nose, cheeks, or teeth!
        pitch_up = max(0.0, float(head_fwd[1]))
        laugh_back = max(0.0, pitch_up - 0.18)
        pos_3d = (
            np.array([sx, sy, sz], dtype=np.float64)
            - head_fwd * (0.094 + 0.036 * laugh_back)
            + head_up * (-0.018 + 0.048 * laugh_back)
        )

        pitch_rad = math.radians(1.0 - 12.0 * laugh_back)
        cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
        R_wear = R @ np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]], dtype=np.float64)
        q_xyzw = mat3_to_quat_xyzw(R_wear)
        proj = project_stage_to_px(pos_3d, self.w, self.h, self.fx, self.fy, self.cx, self.cy)
        in_frame = (
            proj is not None
            and (0.025 * self.w <= proj[0] <= 0.975 * self.w)
            and (0.025 * self.h <= proj[1] <= 0.96 * self.h)
        )
        st = {
            "valid": True,
            "in_frame": bool(in_frame),
            "pos": [float(pos_3d[0]), float(pos_3d[1]), float(pos_3d[2])],
            "quat": [float(v) for v in q_xyzw],
            "scale": 0.97,
            "confidence": 0.96,
            "target_uv": proj,
        }
        self.slot_last[slot] = st
        return st

    def _detect_in_roi(self, rgb: np.ndarray, rois: list):
        roi_det = self._ensure_roi_detector()
        for x0, y0, cw, ch in rois:
            crop = np.ascontiguousarray(rgb[y0 : y0 + ch, x0 : x0 + cw])
            self.ts_ms += 1
            r_roi = roi_det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop), self.ts_ms)
            if r_roi.face_landmarks:
                remapped_faces = []
                for fl in r_roi.face_landmarks:
                    mapped = [
                        type("Lm", (), {
                            "x": (x0 + p.x * cw) / float(self.w),
                            "y": (y0 + p.y * ch) / float(self.h),
                            "z": p.z * (cw / float(self.w)),
                        })()
                        for p in fl
                    ]
                    remapped_faces.append(mapped)
                xs_p = [p.x * self.w for p in remapped_faces[0]]
                ys_p = [p.y * self.h for p in remapped_faces[0]]
                self.last_roi_box = (0.5 * (min(xs_p) + max(xs_p)), 0.5 * (min(ys_p) + max(ys_p)), max(ys_p) - min(ys_p))
                return remapped_faces, (r_roi.facial_transformation_matrixes or [])
        return [], []

    def track_frame(self, rgb: np.ndarray, dt_ms: int) -> list:
        self.ts_ms += max(1, dt_ms)
        faces = []
        mats = []

        # Fast-path for distant walkers: VIDEO-mode tight ROI (~200x200) skips BlazeFace -> ~3-5 ms!
        if self.roi_fastpath and self.last_roi_box is not None:
            lx, ly, lh = self.last_roi_box
            if lh < 96.0:
                s = max(140, int(lh * 3.6))
                x0 = max(0, min(self.w - s, int(lx - s * 0.5)))
                y0 = max(0, min(self.h - s, int(ly - s * 0.5)))
                faces, mats = self._detect_in_roi(rgb, [(x0, y0, min(s, self.w - x0), min(s, self.h - y0))])

        if not faces:
            # Downsample full-frame input to 480x270 (BlazeFace runs at 192x192 -> ultra-fast tracking!)
            rgb_small = cv2.resize(rgb, (480, 270), interpolation=cv2.INTER_LINEAR)
            res = self.detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_small), self.ts_ms)
            faces = res.face_landmarks or []
            mats = res.facial_transformation_matrixes or []
            if faces:
                self.roi_fastpath = False
                xs_p = [p.x * self.w for p in faces[0]]
                ys_p = [p.y * self.h for p in faces[0]]
                self.last_roi_box = (0.5 * (min(xs_p) + max(xs_p)), 0.5 * (min(ys_p) + max(ys_p)), max(ys_p) - min(ys_p))
            else:
                rois = []
                if self.last_roi_box is not None:
                    lx, ly, lh = self.last_roi_box
                    s = max(140, int(lh * 3.8))
                    x0 = max(0, min(self.w - s, int(lx - s * 0.5)))
                    y0 = max(0, min(self.h - s, int(ly - s * 0.5)))
                    rois.append((x0, y0, min(s, self.w - x0), min(s, self.h - y0)))
                rois.extend([
                    (int(self.w * 0.34), int(self.h * 0.16), int(self.w * 0.30), int(self.h * 0.38)),
                    (int(self.w * 0.28), int(self.h * 0.02), int(self.w * 0.44), int(self.h * 0.48)),
                ])
                faces, mats = self._detect_in_roi(rgb, rois)
                if faces:
                    self.roi_fastpath = True
        # Sort detected faces by screen area descending so primary people always get slots first
        ranked = []
        for idx_f, lms in enumerate(faces):
            xs = [p.x for p in lms]; ys = [p.y for p in lms]
            area = (max(xs) - min(xs)) * (max(ys) - min(ys))
            ranked.append((area, idx_f, (lms[10].x, lms[10].y)))
        ranked.sort(key=lambda x: x[0], reverse=True)

        assigned = [-1] * MAX_TARGETS
        used_faces = set()
        # 1) Match existing tracked slots by nearest forehead UV for rock-solid ID stability
        for slot in range(MAX_TARGETS):
            anc = self.slot_anchors[slot]
            if anc is None:
                continue
            best_d = 0.22
            best_f = -1
            for _area, idx_f, uv in ranked:
                if idx_f in used_faces:
                    continue
                d = math.hypot(uv[0] - anc[0], uv[1] - anc[1])
                if d < best_d:
                    best_d = d
                    best_f = idx_f
            if best_f >= 0:
                assigned[slot] = best_f
                used_faces.add(best_f)

        # 2) Fill remaining open slots with newly appearing people
        for _area, idx_f, _uv in ranked:
            if idx_f in used_faces:
                continue
            for slot in range(MAX_TARGETS):
                if assigned[slot] < 0:
                    assigned[slot] = idx_f
                    used_faces.add(idx_f)
                    break

        out_states = []
        for slot in range(MAX_TARGETS):
            fi = assigned[slot]
            if fi < 0:
                self.slot_anchors[slot] = None
                out_states.append({"valid": False, "in_frame": False})
            else:
                lms = faces[fi]
                self.slot_anchors[slot] = (lms[10].x, lms[10].y)
                m4 = mats[fi] if fi < len(mats) else None
                out_states.append(self._build_face_state(slot, lms, m4))
        return out_states

    def close(self):
        self.detector.close()
        if self.roi_detector is not None:
            self.roi_detector.close()


class RealTimeDisneyVfx:
    """
    Three distinct real-time GPU magical VFX styles (live-switchable via keys 1/2/3 or --vfx-style):
    - Style 1 (`classic`): Refined Disney Classic Prismatic Filigree (8-hue jewel stars, frost glints, wand rings, golden+aqua ribbons)
    - Style 2 (`helix`):   MJ V9 Ref A2 — Braided Translucent Cyan/Magenta/Gold Double-Helix Silk Ribbons + ultra-fine stardust cloud + golden crossing stars
    - Style 3 (`nebula`):  MJ V9 Ref C4 — Incandescent Copper-Gold Comet Filaments + Cosmic Sapphire & Amber Nebula Mist + Cinematic Bokeh Sparks
    """

    STYLE_LABELS = {
        "fusion":  "VFX 1+2: Disney Filigree x MJ-A2 Aurora",
        "classic": "VFX 1: Disney Filigree",
        "helix":   "VFX 2: MJ-A2 Aurora Helix",
        "nebula":  "VFX 3: MJ-C4 Celestial Nebula",
    }

    PALETTE_CLASSIC = [
        (1.00, 0.84, 0.22),  # 0: Sunburst Fairy Gold
        (1.00, 0.96, 0.78),  # 1: Champagne Starlight
        (0.22, 0.95, 1.00),  # 2: Lagoon Aqua
        (0.35, 1.00, 0.68),  # 3: Aurora Mint
        (0.45, 0.72, 1.00),  # 4: Cinderella Sky Blue
        (0.76, 0.45, 1.00),  # 5: Enchanted Lavender
        (1.00, 0.42, 0.78),  # 6: Pixie Rose
        (1.00, 0.62, 0.34),  # 7: Warm Coral
    ]
    # Exact color palette extracted from MJ V9 Ref A2 (electric turquoise + violet-rose + incandescent warm gold)
    PALETTE_HELIX = [
        (0.08, 0.88, 1.00),  # 0: Electric Aurora Cyan
        (0.22, 0.64, 1.00),  # 1: Deep Glacial Blue
        (0.95, 0.42, 0.92),  # 2: Luminous Orchid Magenta
        (0.74, 0.38, 1.00),  # 3: Amethyst Violet
        (1.00, 0.78, 0.28),  # 4: Warm Filigree Gold
        (1.00, 0.94, 0.76),  # 5: Starlight White-Gold
        (1.00, 0.56, 0.42),  # 6: Sunset Peach Spark
    ]
    # Exact color palette extracted from MJ V9 Ref C4 (incandescent copper-amber + cosmic sapphire blue + champagne bokeh)
    PALETTE_NEBULA = [
        (1.00, 0.58, 0.26),  # 0: Incandescent Copper-Amber
        (1.00, 0.82, 0.52),  # 1: Shooting-Star Champagne Gold
        (0.96, 0.44, 0.30),  # 2: Warm Rose-Copper Ember
        (0.22, 0.54, 0.96),  # 3: Cosmic Sapphire Nebula Blue
        (0.38, 0.76, 1.00),  # 4: Ethereal Ice-Starlight Blue
        (1.00, 0.96, 0.88),  # 5: Pure Supernova White
        (0.68, 0.42, 0.78),  # 6: Deep Galaxy Plum Dust
    ]

    def __init__(self, style: str = "classic"):
        self.style = style
        self.rng = random.Random(20261225)
        self.particles = []
        self.ribbons = [[] for _ in range(HAT_COUNT + SNOWBALL_COUNT + 1)]  # 0..5 hats, 6..9 snowballs, 10 wand swipe!
        self.tip_snow_timer = [0.0] * HAT_COUNT
        self.tip_snow_accum = [0.0] * HAT_COUNT
        self.clock = 0.0

    def set_style(self, style: str):
        if style in self.STYLE_LABELS:
            self.style = style
            self.reset()

    def reset(self):
        self.particles.clear()
        self.ribbons = [[] for _ in range(HAT_COUNT + SNOWBALL_COUNT + 1)]
        self.tip_snow_timer = [0.0] * HAT_COUNT
        self.tip_snow_accum = [0.0] * HAT_COUNT
        self.clock = 0.0

    def emit_wand_point(self, pt3):
        """Record right-hand bottom-left -> top-right magic wand swipe trail & sparkling stardust."""
        p = np.array(pt3, dtype=np.float32)
        self.ribbons[HAT_COUNT + SNOWBALL_COUNT].append((p, 0.0))
        pal = self._palette()
        for _ in range(6):
            off = np.array([self.rng.uniform(-0.04, 0.04), self.rng.uniform(-0.04, 0.04), 0.0], dtype=np.float32)
            vel = np.array([self.rng.uniform(-0.22, 0.28), self.rng.uniform(-0.08, 0.28), 0.0], dtype=np.float32)
            self._spawn(p + off, vel, self.rng.uniform(0.35, 0.72), self.rng.uniform(0.012, 0.032), 1, drag=2.8, grav=0.18, alpha_boost=1.40)
        self._spawn(p, (0.14, 0.16, 0.0), self.rng.uniform(0.35, 0.65), self.rng.uniform(0.048, 0.095), 0, c1=pal[0], c2=pal[2], drag=2.4, grav=0.15)

    def _emit_magic_trail_point(self, hp: np.ndarray, scale_mul: float = 1.0):
        """Emit style-matched magic stars/glitter/nebula behind a flying hat OR flying snowball!"""
        if self.style in ("fusion", "classic"):
            self._spawn(hp + np.array([self.rng.uniform(-0.07, 0.07), self.rng.uniform(-0.07, 0.07), 0.0], dtype=np.float32),
                        np.array([self.rng.uniform(-0.28, 0.28), self.rng.uniform(0.05, 0.30), 0.0], dtype=np.float32),
                        self.rng.uniform(0.42, 0.78), self.rng.uniform(0.048, 0.105) * scale_mul, 0,
                        c1=self.PALETTE_CLASSIC[self.rng.randrange(len(self.PALETTE_CLASSIC))],
                        c2=self.PALETTE_CLASSIC[self.rng.randrange(len(self.PALETTE_CLASSIC))],
                        drag=2.5, grav=0.35)
            for _ in range(6 if self.style == "classic" else 4):
                off_d = np.array([self.rng.uniform(-0.09, 0.09), self.rng.uniform(-0.09, 0.09), 0.0], dtype=np.float32)
                vel_d = np.array([self.rng.uniform(-0.28, 0.28), self.rng.uniform(-0.10, 0.22), 0.0], dtype=np.float32)
                self._spawn(hp + off_d, vel_d, self.rng.uniform(0.40, 0.85), self.rng.uniform(0.011, 0.028) * scale_mul, 1,
                            c1=self.PALETTE_CLASSIC[self.rng.randrange(len(self.PALETTE_CLASSIC))], drag=3.0, grav=0.26)
        if self.style in ("fusion", "helix"):
            self._spawn(hp, np.array([self.rng.uniform(-0.18, 0.18), self.rng.uniform(0.02, 0.18), 0.0], dtype=np.float32),
                        self.rng.uniform(0.44, 0.80), self.rng.uniform(0.044, 0.088) * scale_mul, 4,
                        c1=self.PALETTE_HELIX[4], c2=self.PALETTE_HELIX[0], drag=2.8, grav=0.18)
            for _ in range(14 if self.style == "helix" else 12):
                ang = self.rng.uniform(0.0, 6.28); rad = (self.rng.random() ** 0.7) * 0.12 * scale_mul
                off_d = np.array([math.cos(ang) * rad, math.sin(ang) * rad, 0.0], dtype=np.float32)
                vel_d = np.array([math.cos(ang) * 0.20, math.sin(ang) * 0.20, 0.0], dtype=np.float32)
                ci = self.rng.choice([0, 0, 1, 2, 3, 4, 5])
                self._spawn(hp + off_d, vel_d, self.rng.uniform(0.45, 0.95), self.rng.uniform(0.008, 0.022) * scale_mul, 1,
                            c1=self.PALETTE_HELIX[ci], c2=self.PALETTE_HELIX[4], drag=3.3, grav=0.15, alpha_boost=1.35)
        if self.style == "nebula":
            self._spawn(hp, np.array([self.rng.uniform(-0.14, 0.14), self.rng.uniform(-0.08, 0.12), 0.0], dtype=np.float32),
                        self.rng.uniform(0.50, 0.90), self.rng.uniform(0.11, 0.20) * scale_mul, 5,
                        c1=self.PALETTE_NEBULA[3], c2=self.PALETTE_NEBULA[0], drag=2.2, grav=0.05, alpha_boost=0.80)
            for _ in range(10):
                off_s = np.array([self.rng.uniform(-0.12, 0.12), self.rng.uniform(-0.10, 0.10), 0.0], dtype=np.float32)
                vel_s = np.array([self.rng.uniform(-0.24, 0.24), self.rng.uniform(-0.10, 0.20), 0.0], dtype=np.float32)
                sc = self.PALETTE_NEBULA[self.rng.choice([0, 1, 4, 5])]
                self._spawn(hp + off_s, vel_s, self.rng.uniform(0.45, 0.95), self.rng.uniform(0.008, 0.021) * scale_mul, 1,
                            c1=sc, c2=self.PALETTE_NEBULA[1], drag=3.0, grav=0.12, alpha_boost=1.35)

    def _palette(self):
        if self.style == "fusion":
            return self.PALETTE_HELIX + self.PALETTE_CLASSIC[:4]
        if self.style == "helix":
            return self.PALETTE_HELIX
        if self.style == "nebula":
            return self.PALETTE_NEBULA
        return self.PALETTE_CLASSIC

    def _spawn(self, p, v, life, size, kind, c1=None, c2=None, drag=2.3, grav=0.55, grow_ring=False, alpha_boost=1.25, snow_flutter=False):
        pal = self._palette()
        if c1 is None:
            c1 = pal[self.rng.randrange(len(pal))]
        if c2 is None:
            c2 = pal[self.rng.randrange(len(pal))]
        self.particles.append({
            "p": np.array(p, dtype=np.float32),
            "v": np.array(v, dtype=np.float32),
            "age": 0.0,
            "life": life,
            "size": size,
            "c1": np.array(c1, dtype=np.float32),
            "c2": np.array(c2, dtype=np.float32),
            "spin": self.rng.uniform(0.0, 6.28),
            "spinv": (self.rng.uniform(1.2, 2.8) if snow_flutter else self.rng.uniform(1.8, 8.5)) * self.rng.choice([-1.0, 1.0]),
            "tw": self.rng.uniform(0.0, 6.28),
            "tw_freq": self.rng.uniform(8.0, 15.0) if snow_flutter else (self.rng.uniform(32.0, 62.0) if kind == 1 else self.rng.uniform(14.0, 28.0)),
            "kind": kind,
            "drag": drag,
            "grav": grav,
            "grow_ring": grow_ring,
            "alpha_boost": alpha_boost,
            "snow_flutter": snow_flutter,
        })

    def _emit_tip_snowflake(self, tip_pos: np.ndarray, scale_mul: float = 1.0):
        """Spawn a delicate, airy 6-point winter snowflake gently fluttering down from the hat's pom-pom tip!"""
        off = np.array([self.rng.uniform(-0.020, 0.020), self.rng.uniform(-0.015, 0.010), self.rng.uniform(-0.018, 0.018)], dtype=np.float32)
        vel = np.array([self.rng.uniform(-0.08, 0.08), self.rng.uniform(-0.28, -0.12), self.rng.uniform(-0.03, 0.03)], dtype=np.float32)
        c1 = self.rng.choice([(0.97, 0.99, 1.00), (0.88, 0.96, 1.00), (1.00, 0.98, 0.92)])
        c2 = self.rng.choice([(0.75, 0.93, 1.00), (0.90, 0.97, 1.00)])
        self._spawn(
            tip_pos + off, vel,
            self.rng.uniform(1.05, 1.65),
            self.rng.uniform(0.013, 0.025) * scale_mul,
            4, c1=c1, c2=c2, drag=0.95, grav=0.12, alpha_boost=0.88, snow_flutter=True,
        )
        if self.rng.random() < 0.35:
            self._spawn(
                tip_pos + off * 1.3, vel * 0.85,
                self.rng.uniform(0.75, 1.25),
                self.rng.uniform(0.006, 0.012) * scale_mul,
                1, c1=(0.95, 0.99, 1.0), c2=(0.74, 0.94, 1.0),
                drag=1.2, grav=0.14, alpha_boost=1.05, snow_flutter=True,
            )

    def update(self, sim_out: np.ndarray, dt: float, hat_tips=None):
        self.clock += dt
        rib_max_age = 0.85 if self.style in ("fusion", "helix", "nebula") else 0.65

        for hi in range(HAT_COUNT):
            base = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            st = int(round(sim_out[base + 0]))
            vis = sim_out[base + 1] > 0.5
            self.ribbons[hi] = [(pt, age + dt) for (pt, age) in self.ribbons[hi] if age + dt < rib_max_age]
            if not vis:
                continue
            hp = np.array([sim_out[base + 3], sim_out[base + 4] + 0.08, sim_out[base + 5]], dtype=np.float32)

            if st == 1:  # Subtle enchanted glitter falling off the hat during 2-finger pinch swing!
                if self.rng.random() < 0.70:
                    off = np.array([self.rng.uniform(-0.10, 0.10), self.rng.uniform(-0.04, 0.12), self.rng.uniform(-0.06, 0.06)], dtype=np.float32)
                    vel = np.array([self.rng.uniform(-0.08, 0.08), self.rng.uniform(-0.05, 0.07), self.rng.uniform(-0.04, 0.04)], dtype=np.float32)
                    self._spawn(hp + off, vel, self.rng.uniform(0.45, 0.85), self.rng.uniform(0.014, 0.030), 1, drag=1.8, grav=0.30)

            elif st == 2:  # HAT_FLYING — style-specific magical flight signature!
                self.ribbons[hi].append((hp, 0.0))

                if self.style == "fusion":
                    # Refined Ultra-Delicate Style 1 + Style 2 FUSION (breathable fine-jewelry filigree + pinpoint stardust, ZERO clutter!)
                    if self.rng.random() < 0.62:
                        ang = self.clock * 12.0 + self.rng.uniform(-0.4, 0.4)
                        rad = self.rng.uniform(0.015, 0.075)
                        off = np.array([math.cos(ang) * rad, math.sin(ang) * rad, self.rng.uniform(-0.03, 0.03)], dtype=np.float32)
                        vel = np.array([math.cos(ang) * self.rng.uniform(0.08, 0.22), self.rng.uniform(0.03, 0.16), 0.0], dtype=np.float32)
                        self._spawn(hp + off, vel, self.rng.uniform(0.45, 0.78), self.rng.uniform(0.024, 0.050), 0,
                                    c1=self.PALETTE_CLASSIC[self.rng.randrange(len(self.PALETTE_CLASSIC))],
                                    c2=self.PALETTE_HELIX[self.rng.choice([0, 2, 4])],
                                    drag=2.8, grav=0.22, alpha_boost=1.05)
                    if self.rng.random() < 0.40:
                        ang_f = self.rng.uniform(0.0, 6.28); rad_f = self.rng.uniform(0.015, 0.080)
                        self._spawn(
                            hp + np.array([math.cos(ang_f) * rad_f, math.sin(ang_f) * rad_f, 0.0], dtype=np.float32),
                            np.array([math.cos(ang_f) * 0.12, self.rng.uniform(0.02, 0.12), 0.0], dtype=np.float32),
                            self.rng.uniform(0.48, 0.82), self.rng.uniform(0.020, 0.040), 4,
                            c1=self.PALETTE_HELIX[4], c2=self.PALETTE_HELIX[0], drag=2.6, grav=0.18, alpha_boost=1.00,
                        )
                    # Fine pinpoint diamond stardust hugging the slender aurora silk helix tightly!
                    for _ in range(8):
                        ang = self.rng.uniform(0.0, 6.28); rad = (self.rng.random() ** 0.75) * 0.095
                        off_d = np.array([math.cos(ang) * rad, math.sin(ang) * rad, self.rng.uniform(-0.04, 0.04)], dtype=np.float32)
                        vel_d = np.array([math.cos(ang) * self.rng.uniform(0.03, 0.14), math.sin(ang) * self.rng.uniform(0.02, 0.12), 0.0], dtype=np.float32)
                        ci = self.rng.choice([0, 0, 1, 2, 3, 4, 4, 5])
                        self._spawn(
                            hp + off_d, vel_d, self.rng.uniform(0.48, 0.95), self.rng.uniform(0.0045, 0.0115), 1,
                            c1=self.PALETTE_HELIX[ci], c2=self.PALETTE_HELIX[(ci + 2) % len(self.PALETTE_HELIX)],
                            drag=3.5, grav=0.12, alpha_boost=1.12,
                        )

                elif self.style == "classic":
                    # Style 1: Refined Classic Disney Filigree Stars + Frost Glints + 8-Hue Glitter Dust
                    for k in range(2):
                        ang = self.clock * 15.0 + k * 3.14 + self.rng.uniform(-0.4, 0.4)
                        rad = self.rng.uniform(0.02, 0.14)
                        off = np.array([math.cos(ang) * rad, math.sin(ang) * rad, self.rng.uniform(-0.06, 0.06)], dtype=np.float32)
                        vel = np.array([math.cos(ang) * self.rng.uniform(0.14, 0.46), self.rng.uniform(0.08, 0.36), self.rng.uniform(-0.14, 0.14)], dtype=np.float32)
                        self._spawn(hp + off, vel, self.rng.uniform(0.50, 0.90), self.rng.uniform(0.055, 0.125), 0, drag=2.4, grav=0.45)
                    ang_f = self.rng.uniform(0.0, 6.28)
                    rad_f = self.rng.uniform(0.03, 0.16)
                    self._spawn(
                        hp + np.array([math.cos(ang_f) * rad_f, math.sin(ang_f) * rad_f, 0.0], dtype=np.float32),
                        np.array([math.cos(ang_f) * 0.25, self.rng.uniform(0.04, 0.24), 0.0], dtype=np.float32),
                        self.rng.uniform(0.55, 0.95), self.rng.uniform(0.045, 0.095), 4,
                        c1=self.PALETTE_CLASSIC[self.rng.choice([2, 4, 1, 5])], c2=self.PALETTE_CLASSIC[self.rng.choice([1, 3, 6])],
                        drag=2.2, grav=0.35,
                    )
                    for _ in range(9):
                        off_d = np.array([self.rng.uniform(-0.14, 0.14), self.rng.uniform(-0.12, 0.12), self.rng.uniform(-0.10, 0.10)], dtype=np.float32)
                        vel_d = np.array([self.rng.uniform(-0.26, 0.26), self.rng.uniform(-0.12, 0.22), self.rng.uniform(-0.16, 0.16)], dtype=np.float32)
                        self._spawn(hp + off_d, vel_d, self.rng.uniform(0.55, 1.15), self.rng.uniform(0.013, 0.034), 1, drag=3.0, grav=0.28)

                elif self.style == "helix":
                    # Style 2 (MJ V9 Ref A2): Ultra-dense pinpoint cyan/lavender/gold stardust clinging to braided helix
                    # + crisp warm golden filigree hero stars & tiny snowflakes at helix crossing points!
                    for k in range(2):
                        ang = self.clock * 14.0 + k * 3.14
                        rad = self.rng.uniform(0.01, 0.11)
                        off = np.array([math.cos(ang) * rad, math.sin(ang) * rad, self.rng.uniform(-0.05, 0.05)], dtype=np.float32)
                        vel = np.array([math.cos(ang) * 0.18, self.rng.uniform(0.04, 0.22), self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                        # Crisp golden hero star & golden snowflake glint right on the braid
                        self._spawn(
                            hp + off, vel, self.rng.uniform(0.55, 1.00), self.rng.uniform(0.048, 0.105),
                            0 if k == 0 else 4,
                            c1=self.PALETTE_HELIX[4], c2=self.PALETTE_HELIX[5 if k == 0 else 6],
                            drag=2.8, grav=0.20,
                        )
                    # 22 microscopic pinpoint stardust sparks forming the signature dense starry cloud of A2!
                    for _ in range(22):
                        ang = self.rng.uniform(0.0, 6.28)
                        rad = (self.rng.random() ** 0.65) * 0.17
                        off_d = np.array([math.cos(ang) * rad, math.sin(ang) * rad, self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                        vel_d = np.array([math.cos(ang) * self.rng.uniform(0.04, 0.24), math.sin(ang) * self.rng.uniform(0.04, 0.22), self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                        c_idx = self.rng.choice([0, 0, 1, 2, 3, 4, 4, 5])
                        self._spawn(
                            hp + off_d, vel_d, self.rng.uniform(0.55, 1.25), self.rng.uniform(0.009, 0.024), 1,
                            c1=self.PALETTE_HELIX[c_idx], c2=self.PALETTE_HELIX[(c_idx + 2) % len(self.PALETTE_HELIX)],
                            drag=3.4, grav=0.14, alpha_boost=1.35,
                        )

                elif self.style == "nebula":
                    # Style 3 (MJ V9 Ref C4): Billowing sapphire & warm copper nebula mist + crisp starlight + cinematic bokeh!
                    # 1) 2 soft billowing nebula clouds (warm copper hugging core + cosmic sapphire drifting outward)
                    self._spawn(
                        hp + np.array([self.rng.uniform(-0.07, 0.07), self.rng.uniform(-0.06, 0.06), 0.0], dtype=np.float32),
                        np.array([self.rng.uniform(-0.14, 0.14), self.rng.uniform(-0.08, 0.10), 0.0], dtype=np.float32),
                        self.rng.uniform(0.75, 1.25), self.rng.uniform(0.16, 0.28), 5,
                        c1=self.PALETTE_NEBULA[0], c2=self.PALETTE_NEBULA[2],
                        drag=2.2, grav=0.05, alpha_boost=0.90,
                    )
                    self._spawn(
                        hp + np.array([self.rng.uniform(-0.16, 0.16), self.rng.uniform(-0.12, 0.14), -0.04], dtype=np.float32),
                        np.array([self.rng.uniform(-0.22, 0.22), self.rng.uniform(0.02, 0.20), 0.0], dtype=np.float32),
                        self.rng.uniform(0.85, 1.35), self.rng.uniform(0.20, 0.34), 5,
                        c1=self.PALETTE_NEBULA[3], c2=self.PALETTE_NEBULA[4],
                        drag=2.0, grav=-0.04, alpha_boost=0.82,
                    )
                    # 2) 1 bright warm supernova star flare along the comet filament
                    self._spawn(
                        hp + np.array([self.rng.uniform(-0.04, 0.04), self.rng.uniform(-0.04, 0.04), 0.0], dtype=np.float32),
                        np.array([self.rng.uniform(-0.12, 0.12), self.rng.uniform(-0.06, 0.12), 0.0], dtype=np.float32),
                        self.rng.uniform(0.45, 0.80), self.rng.uniform(0.065, 0.135), 0,
                        c1=self.PALETTE_NEBULA[5], c2=self.PALETTE_NEBULA[0],
                        drag=2.6, grav=0.10, alpha_boost=1.40,
                    )
                    # 3) 6 creamy soft cinematic out-of-focus bokeh orbs (warm amber / peach / sapphire blue!)
                    for _ in range(6):
                        off_b = np.array([self.rng.uniform(-0.20, 0.20), self.rng.uniform(-0.16, 0.16), self.rng.uniform(-0.06, 0.06)], dtype=np.float32)
                        vel_b = np.array([self.rng.uniform(-0.22, 0.22), self.rng.uniform(-0.10, 0.18), 0.0], dtype=np.float32)
                        bc = self.PALETTE_NEBULA[self.rng.choice([0, 1, 2, 3, 4])]
                        self._spawn(hp + off_b, vel_b, self.rng.uniform(0.65, 1.25), self.rng.uniform(0.015, 0.040), 6, c1=bc, c2=bc, drag=2.5, grav=0.14, alpha_boost=0.88)
                    # 4) 14 fine Milky-Way stardust specks
                    for _ in range(14):
                        off_s = np.array([self.rng.uniform(-0.22, 0.22), self.rng.uniform(-0.18, 0.18), self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                        vel_s = np.array([self.rng.uniform(-0.22, 0.22), self.rng.uniform(-0.14, 0.18), 0.0], dtype=np.float32)
                        sc = self.PALETTE_NEBULA[self.rng.choice([0, 1, 1, 4, 5, 5])]
                        self._spawn(hp + off_s, vel_s, self.rng.uniform(0.65, 1.30), self.rng.uniform(0.009, 0.023), 1, c1=sc, c2=self.PALETTE_NEBULA[1], drag=3.0, grav=0.12, alpha_boost=1.35)

        # Age wand-swipe ribbon (snowballs use PURE realistic non-glowing winter snow — NO magic/glow ribbons!)
        for ri in range(HAT_COUNT, len(self.ribbons)):
            self.ribbons[ri] = [(pt, age + dt) for (pt, age) in self.ribbons[ri] if age + dt < 0.42]

        # --- Refined Hat Event Flourishes (Landing, Doubao Recolor, Recall; Snowball stays 100% realistic non-glowing!) ---
        evt = int(round(sim_out[OUT_EVENT]))
        evt_hat = int(round(sim_out[OUT_EVENT_HAT]))
        if evt == EVT_RECOLORED and 0 <= evt_hat < HAT_COUNT:
            self.tip_snow_timer[evt_hat] = max(self.tip_snow_timer[evt_hat], 1.85)
            base = OUT_HEADER_SIZE + evt_hat * OUT_HAT_STRIDE
            hp = np.array([sim_out[base + 3], sim_out[base + 4] + 0.10, sim_out[base + 5]], dtype=np.float32)
            for k in range(10):
                ang = 2.0 * math.pi * k / 10.0; spd = self.rng.uniform(0.24, 0.62)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd + 0.14, math.sin(ang) * 0.15], dtype=np.float32)
                self._spawn(hp, vel, self.rng.uniform(0.45, 0.85), self.rng.uniform(0.024, 0.052), 0 if k % 2 == 0 else 4, drag=2.8, grav=0.25, alpha_boost=1.05)
            for _ in range(28):
                ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.10, 0.56)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd + 0.12, 0.0], dtype=np.float32)
                self._spawn(hp, vel, self.rng.uniform(0.50, 0.95), self.rng.uniform(0.005, 0.013), 1, drag=3.4, grav=0.18, alpha_boost=1.12)

        elif evt == EVT_RECALLED:
            for hi in range(TRAY_SLOTS):
                base = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
                if sim_out[base + 1] > 0.5:
                    hp = np.array([sim_out[base + 3], sim_out[base + 4] + 0.08, sim_out[base + 5]], dtype=np.float32)
                    for k in range(6):
                        ang = 2.0 * math.pi * k / 6.0; spd = self.rng.uniform(0.18, 0.45)
                        self._spawn(hp, (math.cos(ang) * spd, math.sin(ang) * spd + 0.12, 0.0), self.rng.uniform(0.38, 0.72), self.rng.uniform(0.022, 0.044), 0, drag=2.8, grav=0.25, alpha_boost=1.0)

        if evt == EVT_LANDED and 0 <= evt_hat < HAT_COUNT:
            # Tail-end signature: trigger 2.65s of delicate airy 6-point snowflakes drifting down from the hat tip / pom-pom!
            self.tip_snow_timer[evt_hat] = 2.65
            base = OUT_HEADER_SIZE + evt_hat * OUT_HAT_STRIDE
            hp = np.array([sim_out[base + 3], sim_out[base + 4] + 0.06, sim_out[base + 5]], dtype=np.float32)
            if self.style == "fusion":
                # Clean breathable 1+2 landing (NO expanding ring!): delicate filigree stars + fine diamond stardust!
                for k in range(10):
                    ang = 2.0 * math.pi * k / 10.0 + self.rng.uniform(-0.12, 0.12)
                    spd = self.rng.uniform(0.28, 0.72)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.14, 0.52), math.sin(ang) * spd * 0.40], dtype=np.float32)
                    self._spawn(hp, vel, self.rng.uniform(0.52, 0.92), self.rng.uniform(0.026, 0.056), 0 if k % 3 != 0 else 4,
                                c1=self.PALETTE_CLASSIC[k % len(self.PALETTE_CLASSIC)], c2=self.PALETTE_HELIX[k % len(self.PALETTE_HELIX)],
                                drag=2.8, grav=0.30, alpha_boost=1.05)
                for _ in range(36):
                    ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.10, 0.68)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.04, 0.48), math.sin(ang) * spd * 0.4], dtype=np.float32)
                    ci = self.rng.choice([0, 0, 1, 2, 3, 4, 4, 5])
                    self._spawn(hp, vel, self.rng.uniform(0.55, 1.05), self.rng.uniform(0.005, 0.013), 1,
                                c1=self.PALETTE_HELIX[ci], c2=self.PALETTE_CLASSIC[0], drag=3.5, grav=0.18, alpha_boost=1.12)

            elif self.style == "classic":
                for k in range(18):
                    ang = 2.0 * math.pi * k / 18.0 + self.rng.uniform(-0.14, 0.14)
                    spd = self.rng.uniform(0.45, 1.15)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.24, 0.85), math.sin(ang) * spd * 0.55], dtype=np.float32)
                    self._spawn(hp, vel, self.rng.uniform(0.60, 1.10), self.rng.uniform(0.055, 0.135), 0 if k % 3 != 0 else 4, drag=2.5, grav=0.52)
                for _ in range(42):
                    ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.15, 0.95)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.08, 0.72), math.sin(ang) * spd * 0.5], dtype=np.float32)
                    self._spawn(hp, vel, self.rng.uniform(0.65, 1.35), self.rng.uniform(0.014, 0.036), 1, drag=3.2, grav=0.30)

            elif self.style == "helix":
                for k in range(16):
                    ang = 2.0 * math.pi * k / 16.0
                    spd = self.rng.uniform(0.40, 1.05)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.18, 0.78), math.sin(ang) * spd * 0.5], dtype=np.float32)
                    self._spawn(hp, vel, self.rng.uniform(0.65, 1.15), self.rng.uniform(0.050, 0.115), 0 if k % 2 == 0 else 4,
                                c1=self.PALETTE_HELIX[4], c2=self.PALETTE_HELIX[0 if k % 2 == 0 else 2], drag=2.6, grav=0.35)
                for _ in range(85):
                    ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.12, 1.05)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.05, 0.75), math.sin(ang) * spd * 0.5], dtype=np.float32)
                    ci = self.rng.choice([0, 0, 1, 2, 3, 4, 4, 5])
                    self._spawn(hp, vel, self.rng.uniform(0.70, 1.45), self.rng.uniform(0.009, 0.025), 1,
                                c1=self.PALETTE_HELIX[ci], c2=self.PALETTE_HELIX[4], drag=3.3, grav=0.22, alpha_boost=1.40)

            elif self.style == "nebula":
                # C4 landing: warm copper supernova star flare + billowing sapphire/amber nebula puffs + dreamy bokeh cascade!
                self._spawn(hp, (0.0, 0.04, 0.0), 0.55, 0.26, 0, c1=self.PALETTE_NEBULA[5], c2=self.PALETTE_NEBULA[0], drag=1.0, grav=0.0, alpha_boost=1.65)
                for k in range(8):
                    ang = 2.0 * math.pi * k / 8.0
                    spd = self.rng.uniform(0.28, 0.62)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.08, 0.42), math.sin(ang) * spd * 0.4], dtype=np.float32)
                    c_pair = (self.PALETTE_NEBULA[0], self.PALETTE_NEBULA[2]) if k % 2 == 0 else (self.PALETTE_NEBULA[3], self.PALETTE_NEBULA[4])
                    self._spawn(hp, vel, self.rng.uniform(0.85, 1.40), self.rng.uniform(0.18, 0.32), 5, c1=c_pair[0], c2=c_pair[1], drag=2.2, grav=0.04, alpha_boost=0.88)
                for k in range(22):
                    ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.22, 0.90)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.08, 0.65), math.sin(ang) * spd * 0.5], dtype=np.float32)
                    bc = self.PALETTE_NEBULA[self.rng.choice([0, 1, 2, 3, 4])]
                    self._spawn(hp, vel, self.rng.uniform(0.75, 1.40), self.rng.uniform(0.016, 0.044), 6, c1=bc, c2=bc, drag=2.4, grav=0.18, alpha_boost=0.92)
                for _ in range(60):
                    ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.15, 1.05)
                    vel = np.array([math.cos(ang) * spd, self.rng.uniform(0.05, 0.72), math.sin(ang) * spd * 0.5], dtype=np.float32)
                    sc = self.PALETTE_NEBULA[self.rng.choice([0, 1, 1, 4, 5, 5])]
                    self._spawn(hp, vel, self.rng.uniform(0.70, 1.45), self.rng.uniform(0.010, 0.025), 1, c1=sc, c2=self.PALETTE_NEBULA[1], drag=3.0, grav=0.18, alpha_boost=1.40)

        # --- Auto-Replenish Pop Sparkle (NO expanding ring!) ---
        rep_hat = int(round(sim_out[OUT_REPLENISH_HAT]))
        if 0 <= rep_hat < HAT_COUNT:
            self.tip_snow_timer[rep_hat] = max(self.tip_snow_timer[rep_hat], 1.30)
            base = OUT_HEADER_SIZE + rep_hat * OUT_HAT_STRIDE
            hp = np.array([sim_out[base + 3], sim_out[base + 4] + 0.08, sim_out[base + 5]], dtype=np.float32)
            for k in range(10):
                ang = 2.0 * math.pi * k / 10.0; spd = self.rng.uniform(0.24, 0.65)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd + 0.20, self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                self._spawn(hp, vel, self.rng.uniform(0.45, 0.85), self.rng.uniform(0.028, 0.056), 0 if k % 3 != 0 else 4, drag=2.6, grav=0.35)
            for _ in range(24):
                ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.12, 0.58)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd + 0.14, self.rng.uniform(-0.08, 0.08)], dtype=np.float32)
                self._spawn(hp, vel, self.rng.uniform(0.50, 1.00), self.rng.uniform(0.008, 0.020), 1, drag=3.1, grav=0.22)

        # --- Tail-End Falling Snowflakes Drifting Down From Animated Hat Tip (pom_pom) ---
        for hi in range(HAT_COUNT):
            base = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            vis = sim_out[base + 1] > 0.5
            st = int(round(sim_out[base + 0]))
            if self.tip_snow_timer[hi] > 0.0:
                self.tip_snow_timer[hi] = max(0.0, self.tip_snow_timer[hi] - dt)
            if not vis:
                continue
            # Also sprinkle subtle snowflakes off the hat tip near the end of flight & while timer is active
            active_snow = (self.tip_snow_timer[hi] > 0.0) or (st == 2 and len(self.ribbons[hi]) >= 8)
            if not active_snow:
                continue
            self.tip_snow_accum[hi] += dt
            interval = 0.075 if self.tip_snow_timer[hi] > 0.9 else 0.115
            if self.tip_snow_accum[hi] >= interval:
                self.tip_snow_accum[hi] = 0.0
                if hat_tips is not None and hi < len(hat_tips) and hat_tips[hi] is not None:
                    tip_p = hat_tips[hi]
                else:
                    s = float(sim_out[base + 10])
                    rot_m = quat_xyzw_to_mat4(sim_out[base + 6 : base + 10])[:3, :3]
                    tip_p = np.array(sim_out[base + 3 : base + 6], dtype=np.float32) + rot_m @ np.array([-0.148 * s, 0.186 * s, -0.044 * s], dtype=np.float32)
                depth_tip = max(1.0, -float(tip_p[2]))
                dist_s = max(1.0, min(1.35, depth_tip / 2.8))
                self._emit_tip_snowflake(tip_p, scale_mul=dist_s)

        # Integrate all live particles
        alive = []
        for p in self.particles:
            p["age"] += dt
            if p["age"] >= p["life"]:
                continue
            p["v"] *= max(0.0, 1.0 - p["drag"] * dt)
            p["v"][1] -= p["grav"] * dt
            if p.get("snow_flutter"):
                # Graceful side-to-side winter snowflake breeze flutter as it drifts down from the hat tip!
                p["p"][0] += math.sin(self.clock * 4.2 + p["tw"]) * 0.16 * dt
                p["p"][2] += math.cos(self.clock * 3.1 + p["tw"]) * 0.06 * dt
            elif p["kind"] == 1:
                p["p"][0] += math.sin(self.clock * 7.5 + p["tw"]) * 0.042 * dt
            p["p"] += p["v"] * dt
            p["spin"] += p["spinv"] * dt
            alive.append(p)
        self.particles = alive[-1100:]

    def build_vertex_data(self) -> np.ndarray:
        """Build interleaved triangle vertices: pos(3), uv(2), rgba(4), kind(1) = 10 floats/vert."""
        tris = []

        # 1. Style-specific multi-strand Catmull-Rom flight ribbons!
        for rib in self.ribbons:
            if len(rib) < 3:
                continue
            pts = [pt for (pt, _a) in rib]
            smooth_pts = []
            n = len(pts)
            for i in range(n - 1):
                p0 = pts[max(0, i - 1)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(n - 1, i + 2)]
                for sub in (0.0, 0.2, 0.4, 0.6, 0.8):
                    t = sub; t2 = t * t; t3 = t2 * t
                    q = 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
                    smooth_pts.append(q)
            smooth_pts.append(pts[-1])

            m = len(smooth_pts)
            if self.style == "fusion":
                # Smooth flowing gossamer silk ribbons (gentle continuous wave — ZERO tight cog-wheel loops!)
                streams = [
                    (0.022, 0.00, 4.8, 0.85, (0.08, 0.90, 1.00), 0.70, 7.0),  # Silky Electric Turquoise veil
                    (0.022, 3.14, 4.8, 0.80, (0.96, 0.38, 0.94), 0.64, 7.0),  # Silky Orchid-Magenta counter-ribbon
                    (0.010, 1.57, 4.2, 0.48, (1.00, 0.86, 0.30), 0.76, 2.0),  # Fine Disney Golden micro-thread
                ]
            elif self.style == "classic":
                streams = [
                    (0.018, 0.00, 4.5, 0.95, (1.00, 0.84, 0.24), 0.90, 2.0),
                    (0.024, 3.14, 4.5, 0.60, (0.28, 0.92, 1.00), 0.78, 2.0),
                ]
            elif self.style == "helix":
                streams = [
                    (0.030, 0.00, 5.2, 1.35, (0.06, 0.88, 1.00), 0.88, 7.0),
                    (0.030, 3.14, 5.2, 1.25, (0.94, 0.34, 0.94), 0.84, 7.0),
                    (0.016, 1.57, 4.8, 0.70, (1.00, 0.78, 0.26), 0.82, 7.0),
                ]
            else:
                streams = [
                    (0.008, 0.00, 4.0, 0.95, (1.00, 0.60, 0.24), 0.95, 8.0),
                    (0.018, 2.10, 4.5, 0.55, (1.00, 0.86, 0.60), 0.85, 8.0),
                    (0.024, 4.20, 4.5, 0.50, (0.98, 0.42, 0.26), 0.80, 8.0),
                ]

            # Build 100% CONTINUOUS shared-vertex triangle strips (smooth averaged per-vertex normals -> ZERO sawtooth/cog-wheel fans!)
            for amp, phase, freq, width_mul, col, alpha_mul, rkind in streams:
                spine = []
                for i in range(m):
                    u = i / max(1, m - 1)
                    p = smooth_pts[i].copy()
                    env = math.sin(u * math.pi)
                    ang = u * freq - self.clock * 7.5 + phase
                    p[0] += math.cos(ang) * amp * env
                    p[1] += math.sin(ang) * amp * 0.75 * env
                    spine.append(p)

                # Compute smooth continuous perpendiculars with sign continuity (prevents twist/fan spikes!)
                perps = []
                prev_perp = None
                for i in range(m):
                    p_prev = spine[max(0, i - 1)]
                    p_next = spine[min(m - 1, i + 1)]
                    d = p_next - p_prev
                    perp = np.array([-d[1], d[0], 0.0], dtype=np.float32)
                    plen = float(np.linalg.norm(perp))
                    if plen > 1e-5:
                        perp /= plen
                    elif prev_perp is not None:
                        perp = prev_perp.copy()
                    else:
                        perp = np.array([1.0, 0.0, 0.0], dtype=np.float32)
                    if prev_perp is not None and float(np.dot(perp, prev_perp)) < 0.0:
                        perp = -perp
                    if prev_perp is not None:
                        perp = prev_perp * 0.45 + perp * 0.55
                        pn = float(np.linalg.norm(perp))
                        if pn > 1e-5:
                            perp /= pn
                    perps.append(perp)
                    prev_perp = perp

                # Emit continuous shared-edge quad strip (left[i]/right[i] match left[i+1]/right[i+1] seamlessly!)
                ring_v = []
                for i in range(m):
                    u = i / max(1, m - 1)
                    w = (0.005 + 0.028 * (u ** 1.1)) * width_mul
                    al = alpha_mul * (u ** 0.75) * min(1.0, (1.0 - u) * 8.0 + 0.25)
                    vl = (*(spine[i] - perps[i] * w), u, -1.0, col[0], col[1], col[2], al, rkind)
                    vr = (*(spine[i] + perps[i] * w), u,  1.0, col[0], col[1], col[2], al, rkind)
                    ring_v.append((vl, vr))

                for i in range(m - 1):
                    v00, v01 = ring_v[i]
                    v10, v11 = ring_v[i + 1]
                    tris.extend([v00, v01, v11, v00, v11, v10])

        # Sort particles so soft nebula clouds (kind=5) render behind stars & glitter!
        ordered = sorted(self.particles, key=lambda x: 0 if x["kind"] == 5 else (1 if x["kind"] == 6 else 2))
        for p in ordered:
            u = p["age"] / p["life"]
            if p["grow_ring"]:
                ease = 1.0 - (1.0 - u) * (1.0 - u)
                s = p["size"] * (0.18 + 0.82 * ease)
                alpha = (u / 0.12 if u < 0.12 else max(0.0, (1.0 - u) / 0.88)) ** 1.2 * 0.85
            elif p["kind"] == 5:  # Nebula mist cloud: smooth billow growth + soft fade
                s = p["size"] * (0.65 + 0.55 * u)
                alpha = math.sin(u * math.pi) * p["alpha_boost"]
            else:
                env = (u / 0.12) if u < 0.12 else max(0.0, 1.0 - (u - 0.12) / 0.88)
                tw_raw = 0.5 + 0.5 * math.sin(p["age"] * p["tw_freq"] + p["tw"])
                twinkle = (0.30 + 0.70 * (tw_raw ** 1.7)) if p["kind"] == 1 else (0.60 + 0.40 * tw_raw)
                s = p["size"] * (0.35 + 0.65 * env) * (0.78 + 0.22 * tw_raw)
                alpha = min(1.0, env * twinkle * p["alpha_boost"])

            if s <= 1e-4 or alpha <= 1e-3:
                continue

            col = p["c1"] * (1.0 - u * 0.65) + p["c2"] * (u * 0.65)
            cs, sn = math.cos(p["spin"]) * s, math.sin(p["spin"]) * s
            px0, py0, pz0 = float(p["p"][0]), float(p["p"][1]), float(p["p"][2])
            cr, cg, cb = float(col[0]), float(col[1]), float(col[2])
            al, kind = float(alpha), float(p["kind"])
            # Scalar billboard quad (zero per-particle numpy allocations -> 4x faster Python VFX build!)
            q0 = (px0 - cs + sn, py0 - sn - cs, pz0, -1.0, -1.0, cr, cg, cb, al, kind)
            q1 = (px0 + cs + sn, py0 + sn - cs, pz0,  1.0, -1.0, cr, cg, cb, al, kind)
            q2 = (px0 + cs - sn, py0 + sn + cs, pz0,  1.0,  1.0, cr, cg, cb, al, kind)
            q3 = (px0 - cs - sn, py0 - sn + cs, pz0, -1.0,  1.0, cr, cg, cb, al, kind)
            tris.extend((q0, q1, q2, q0, q2, q3))

        if not tris:
            return np.zeros((0, 10), dtype=np.float32)
        return np.array(tris, dtype=np.float32)


class RealTimeSnowballVfx:
    """
    Real-time GPU procedural snowball renderer & body-impact shatter physics
    (ported directly from E:\\1217\\雪球\\Snowball_V3 SnowMotion.h + Snow.usf):
    - Ray-marched hand-packed spinning 3D snowball (9.8 cm diameter)
    - In-flight scattering loose snow crumbs, cold powder mist & crystal sparks
    - High-impact body shatter scaled by AirHoops whip velocity:
      brief wet-snow adhesion creep on the coat -> chunky clumps & crumbs break free ->
      tumble downward under g=9.81 m/s² -> smoothly fade away as they approach ground!
    """

    def __init__(self):
        self.rng = random.Random(12172026)
        self.chunks = []
        self.clock = 0.0
        self.scene_balls = []  # flying snowballs (rendered strictly BEHIND foreground 3 hats + tray snowball!)
        self.tray_balls = []   # floating tray slot #4 & held snowballs (rendered in foreground tray layer!)

    def _spawn(self, p, v, life, size, kind, drag=0.6, grav=9.81, stick_delay=0.0, floor_y=0.0, target_slot=-1, local_off=None):
        self.chunks.append({
            "p": np.array(p, dtype=np.float32),
            "v": np.array(v, dtype=np.float32),
            "age": 0.0,
            "life": life,
            "size": size,
            "kind": float(kind),
            "seed": self.rng.uniform(0.05, 0.95),
            "spin": self.rng.uniform(0.0, 6.28),
            "spinv": self.rng.uniform(3.0, 14.0) * self.rng.choice([-1.0, 1.0]),
            "drag": drag,
            "grav": grav,
            "stick_delay": stick_delay,
            "floor_y": floor_y,
            "target_slot": target_slot,
            "local_off": np.array(local_off, dtype=np.float32) if local_off is not None else None,
        })

    def update(self, sim_out: np.ndarray, targets_list: list, dt: float):
        self.clock += dt
        self.scene_balls.clear()
        self.tray_balls.clear()

        # 1. Track spinning hand-packed snowballs (separate scene flying vs foreground tray/held for strict depth layering!)
        for si in range(SNOWBALL_COUNT):
            sb = OUT_SNOWBALL_BASE + si * OUT_SNOWBALL_STRIDE
            st = int(round(sim_out[sb + 0]))
            if st in (1, 3, 4):  # SNOW_FLYING, SNOW_HELD, or SNOW_FLOATING (tray slot #4!)
                pos = np.array([sim_out[sb + 2], sim_out[sb + 3], sim_out[sb + 4]], dtype=np.float32)
                vel = np.array([sim_out[sb + 5], sim_out[sb + 6], sim_out[sb + 7]], dtype=np.float32)
                rad = float(sim_out[sb + 8])
                spin = float(sim_out[sb + 9])
                seed = float(sim_out[sb + 11])
                depth_b = max(0.6, -float(pos[2]))
                # Keep distant flying snowballs crisp and readable across wide street plazas (4..8 m!)
                vis_rad = rad * (max(1.0, min(1.50, depth_b / 2.5)) if st == 1 else 1.0)
                if st == 1:
                    self.scene_balls.append((pos, vis_rad, spin, seed))
                else:
                    self.tray_balls.append((pos, vis_rad, spin, seed))

                if st == 1:  # SNOW_FLYING: realistic loose white snow crumbs & soft cold-air powder wisps (ZERO glow!)
                    dist_vis = max(1.0, min(1.25, depth_b / 3.8))
                    floor_est = pos[1] - 1.35
                    for _ in range(5):
                        ang = self.rng.uniform(0.0, 6.28); r = self.rng.uniform(0.012, vis_rad * 1.15)
                        off = np.array([math.cos(ang) * r, math.sin(ang) * r, self.rng.uniform(-0.02, 0.02)], dtype=np.float32)
                        v_s = vel * self.rng.uniform(0.06, 0.18) + np.array([math.cos(ang) * self.rng.uniform(0.18, 0.58), math.sin(ang) * self.rng.uniform(0.08, 0.38), self.rng.uniform(-0.12, 0.12)], dtype=np.float32)
                        self._spawn(pos + off, v_s, self.rng.uniform(0.45, 0.85), self.rng.uniform(0.008, 0.017) * dist_vis, 2, drag=2.8, grav=5.5, floor_y=floor_est)
                    for _ in range(2):
                        off = np.array([self.rng.uniform(-0.02, 0.02), self.rng.uniform(-0.02, 0.02), 0.0], dtype=np.float32)
                        self._spawn(pos + off, vel * 0.08 + np.array([self.rng.uniform(-0.18, 0.18), self.rng.uniform(-0.06, 0.14), 0.0], dtype=np.float32),
                                    self.rng.uniform(0.24, 0.44), self.rng.uniform(0.032, 0.058) * dist_vis, 3, drag=5.6, grav=0.9, floor_y=floor_est)
                    for _ in range(5):
                        ang = self.rng.uniform(0.0, 6.28); r = self.rng.uniform(0.01, vis_rad * 1.25)
                        off = np.array([math.cos(ang) * r, math.sin(ang) * r, 0.0], dtype=np.float32)
                        v_c = vel * 0.10 + np.array([math.cos(ang) * self.rng.uniform(0.20, 0.65), math.sin(ang) * self.rng.uniform(0.1, 0.45), 0.0], dtype=np.float32)
                        self._spawn(pos + off, v_c, self.rng.uniform(0.42, 0.78), self.rng.uniform(0.005, 0.011) * dist_vis, 4, drag=3.4, grav=3.2, floor_y=floor_est)

        # 2. High-impact smash burst on character torso (EVT_SNOWBALL_HIT)!
        evt = int(round(sim_out[OUT_EVENT]))
        evt_slot = int(round(sim_out[OUT_EVENT_HAT]))
        if evt == EVT_SNOWBALL_HIT and 0 <= evt_slot < SNOWBALL_COUNT:
            sb = OUT_SNOWBALL_BASE + evt_slot * OUT_SNOWBALL_STRIDE
            t_idx = int(round(sim_out[sb + 1]))
            hp = np.array([sim_out[sb + 2], sim_out[sb + 3], sim_out[sb + 4]], dtype=np.float32)
            iv = np.array([sim_out[sb + 5], sim_out[sb + 6], sim_out[sb + 7]], dtype=np.float32)
            imp_spd = float(np.clip(np.linalg.norm(iv), 7.5, 16.0))
            power = float(np.clip(imp_spd / 10.0, 0.95, 1.75))

            depth = max(0.75, -float(hp[2]))
            # Keep distant shatter chunks true to 15cm snowball physical scale (never blowing up across the whole street!)
            dist_vis = max(1.0, min(1.22, depth / 4.2))
            vfov_half = math.atan(math.tan(math.radians(HFOV_DEG * 0.5)) * (720.0 / 1280.0))
            visible_bottom_y = EYE_Y - depth * math.tan(vfov_half)

            t_head = None
            t_scale = 0.95
            if 0 <= t_idx < len(targets_list) and targets_list[t_idx].get("valid"):
                t_head = np.array(targets_list[t_idx]["pos"], dtype=np.float32)
                t_scale = float(targets_list[t_idx].get("scale", 0.95))
            # Accurate ground plane at standing pedestrian's shoes/sidewalk (head_y - 1.56 m), clamped above bottom edge!
            person_ground_y = (float(t_head[1]) - 1.56 * t_scale) if t_head is not None else float(sim_out[13])
            floor_y = max(visible_bottom_y + 0.04, person_ground_y)

            # A) 22 wet-adhesion snow lobes sticking right onto the ~15cm chest splash, creeping briefly then dropping straight down!
            for k in range(22):
                ang = (k % 11) * 0.5712 + self.rng.uniform(-0.24, 0.24)
                rad = self.rng.uniform(0.006, 0.068) * dist_vis
                off = np.array([math.cos(ang) * rad, math.sin(ang) * rad, 0.03], dtype=np.float32)
                p0 = hp + off
                loc = (p0 - t_head) if t_head is not None else None
                vel = np.array([math.cos(ang) * self.rng.uniform(0.06, 0.24), self.rng.uniform(-0.14, 0.08), self.rng.uniform(0.06, 0.22)], dtype=np.float32)
                self._spawn(p0, vel, self.rng.uniform(1.6, 2.3), self.rng.uniform(0.015, 0.032) * dist_vis, 2,
                            drag=1.4, grav=9.81, stick_delay=self.rng.uniform(0.10, 0.36),
                            floor_y=floor_y, target_slot=t_idx, local_off=loc)

            # B) 42 localized fractured snow+ice clumps (15cm snowball splash ~0.35..0.50m wide -> falls straight past legs to ground!)
            for k in range(42):
                ang = 2.0 * math.pi * k / 42.0 + self.rng.uniform(-0.18, 0.18)
                spd = self.rng.uniform(0.38, 1.32) * min(power, 1.25)
                vel = np.array([
                    math.cos(ang) * spd,
                    math.sin(ang) * spd * 0.65 + self.rng.uniform(0.12, 0.52),
                    self.rng.uniform(0.15, 0.55),
                ], dtype=np.float32)
                off = np.array([math.cos(ang) * 0.025, math.sin(ang) * 0.025, 0.025], dtype=np.float32)
                self._spawn(hp + off, vel, self.rng.uniform(1.5, 2.2), self.rng.uniform(0.014, 0.034) * dist_vis, 1,
                            drag=1.35, grav=9.81, floor_y=floor_y)

            # C) 16 compact cold snow-powder mist puffs blooming right off the 15cm hit point!
            for k in range(16):
                ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.28, 0.88)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd * 0.65 + 0.14, self.rng.uniform(0.10, 0.38)], dtype=np.float32)
                self._spawn(hp + np.array([0.0, 0.0, 0.022], dtype=np.float32), vel,
                            self.rng.uniform(0.36, 0.68), self.rng.uniform(0.048, 0.102) * dist_vis, 3,
                            drag=5.4, grav=1.1, floor_y=floor_y)

            # D) 64 fine sunlit snow-crystal flecks spraying locally around the chest splash & falling!
            for _ in range(64):
                ang = self.rng.uniform(0.0, 6.28); spd = self.rng.uniform(0.40, 1.45)
                vel = np.array([math.cos(ang) * spd, math.sin(ang) * spd * 0.72 + 0.18, self.rng.uniform(0.12, 0.55)], dtype=np.float32)
                self._spawn(hp, vel, self.rng.uniform(0.85, 1.55), self.rng.uniform(0.006, 0.014) * dist_vis, 4,
                            drag=3.6, grav=5.5, floor_y=floor_y)

        # 3. Integrate chunks with wet adhesion creep, g=9.81 gravity, & smooth near-ground fade!
        alive = []
        for c in self.chunks:
            c["age"] += dt
            if c["age"] >= c["life"]:
                continue
            if c["age"] < c["stick_delay"]:
                # Wet-snow adhesion creep on the walking person's coat before detaching!
                if c["local_off"] is not None and 0 <= c["target_slot"] < len(targets_list) and targets_list[c["target_slot"]].get("valid"):
                    c["local_off"][1] -= 0.055 * dt
                    t_head = np.array(targets_list[c["target_slot"]]["pos"], dtype=np.float32)
                    c["p"] = t_head + c["local_off"]
                else:
                    c["p"][1] -= 0.055 * dt
            else:
                damp = max(0.35, 1.0 - c["drag"] * dt)
                c["v"][0] *= damp
                c["v"][2] *= damp
                c["v"][1] = c["v"][1] * damp - c["grav"] * dt
                c["p"] += c["v"] * dt
                c["spin"] += c["spinv"] * dt

            if c["p"][1] <= c["floor_y"] - 0.02:
                continue
            alive.append(c)
        self.chunks = alive[-900:]

    def _append_balls(self, tris: list, balls: list):
        # Render back-to-front by Z so farther snowballs never overdraw closer ones
        for pos, rad, spin, seed in sorted(balls, key=lambda b: float(b[0][2])):
            s = rad * 1.48  # bold tactile hand-packed snow presence!
            rx = np.array([s, 0.0, 0.0], dtype=np.float32)
            ry = np.array([0.0, s, 0.0], dtype=np.float32)
            pitch = spin * 0.85
            yaw = spin * 0.55 + seed * 6.28
            q0 = (*(pos - rx - ry), -1.0, -1.0, seed, pitch, yaw, 1.0, 0.0)
            q1 = (*(pos + rx - ry),  1.0, -1.0, seed, pitch, yaw, 1.0, 0.0)
            q2 = (*(pos + rx + ry),  1.0,  1.0, seed, pitch, yaw, 1.0, 0.0)
            q3 = (*(pos - rx + ry), -1.0,  1.0, seed, pitch, yaw, 1.0, 0.0)
            tris.extend([q0, q1, q2, q0, q2, q3])

    def build_scene_vertex_data(self) -> np.ndarray:
        """Scene-layer flying snowballs & body-impact shatter chunks (ALWAYS rendered BEHIND foreground 3 hats + tray snowball!)."""
        tris = []
        # 1) Powder clouds behind, then clumps/crumbs/crystals, then intact flying snowballs
        ordered = sorted(self.chunks, key=lambda x: 0 if x["kind"] == 3.0 else (1 if x["kind"] == 4.0 else 2))
        for c in ordered:
            u = c["age"] / c["life"]
            h_ground = float(c["p"][1]) - float(c["floor_y"])
            g_fade = max(0.0, min(1.0, (h_ground - 0.02) / 0.34))
            g_fade = g_fade * g_fade * (3.0 - 2.0 * g_fade)
            if c["kind"] == 3.0:
                s = c["size"] * (0.60 + 0.85 * u)
                life_a = (u / 0.12 if u < 0.12 else max(0.0, 1.0 - (u - 0.12) / 0.88)) * 0.72
            else:
                s = c["size"] * (0.55 + 0.45 * g_fade)
                life_a = 1.0 if u < 0.72 else max(0.0, 1.0 - (u - 0.72) / 0.28)
            alpha = life_a * g_fade
            if alpha <= 0.01 or s <= 1e-4:
                continue
            cs, sn = math.cos(c["spin"]), math.sin(c["spin"])
            rx = np.array([cs * s, sn * s, 0.0], dtype=np.float32)
            ry = np.array([-sn * s, cs * s, 0.0], dtype=np.float32)
            pos = c["p"]
            sd = float(c["seed"])
            kd = float(c["kind"])
            # 100% realistic matte snow chunks (ZERO emissive glow!)
            q0 = (*(pos - rx - ry), -1.0, -1.0, sd, 0.0, 0.0, float(alpha), kd)
            q1 = (*(pos + rx - ry),  1.0, -1.0, sd, 0.0, 0.0, float(alpha), kd)
            q2 = (*(pos + rx + ry),  1.0,  1.0, sd, 0.0, 0.0, float(alpha), kd)
            q3 = (*(pos - rx + ry), -1.0,  1.0, sd, 0.0, 0.0, float(alpha), kd)
            tris.extend([q0, q1, q2, q0, q2, q3])

        self._append_balls(tris, self.scene_balls)
        if not tris:
            return np.zeros((0, 10), dtype=np.float32)
        return np.array(tris, dtype=np.float32)

    def build_tray_vertex_data(self) -> np.ndarray:
        """Foreground tray slot #4 & held snowballs (ALWAYS rendered IN FRONT OF flying snowballs & distant debris!)."""
        tris = []
        self._append_balls(tris, self.tray_balls)
        if not tris:
            return np.zeros((0, 10), dtype=np.float32)
        return np.array(tris, dtype=np.float32)


def load_gl_texture(ctx: moderngl.Context, path: Path, flip_y: bool = False) -> moderngl.Texture:
    bgr = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    if flip_y:
        rgb = np.ascontiguousarray(rgb[::-1, :, :])
    tex = ctx.texture((rgb.shape[1], rgb.shape[0]), 3, rgb.tobytes())
    tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    tex.build_mipmaps()
    return tex


def load_gl_texture_bytes(ctx: moderngl.Context, raw_bytes: bytes) -> moderngl.Texture:
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    tex = ctx.texture((rgb.shape[1], rgb.shape[0]), 3, rgb.tobytes())
    tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    tex.build_mipmaps()
    return tex


def make_flat_texture(ctx: moderngl.Context, rgb_tuple) -> moderngl.Texture:
    data = np.array([[rgb_tuple, rgb_tuple], [rgb_tuple, rgb_tuple]], dtype=np.uint8)
    tex = ctx.texture((2, 2), 3, data.tobytes())
    tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
    return tex


def build_star_beanie_halo_verts(sim_out: np.ndarray, hat_skin_cache: dict, hat_tips: list, clock: float, target_states: tuple) -> np.ndarray:
    """
    Custom real-time 3D Golden Starlight Wish Halo VFX for `hat_06_star_beanie.glb` (style 6):
    - Radiant 8-ray Golden North Star centerpiece floating above the cream cable-knit beanie peak
    - Delicate tilted golden braided starlight halo ring orbiting in 3D space (13 deg tilt)
    - 6 dainty dangling golden wish-star charms on hair-thin golden filaments swaying with head motion
    - Orbiting pinpoint champagne-gold fairy stardust glints!
    """
    tris = []
    cam_pos = np.array([0.0, EYE_Y, 0.0], dtype=np.float32)

    def add_billboard(pos, size, rgb, alpha, kind, spin=0.0):
        to_cam = cam_pos - pos
        n = float(np.linalg.norm(to_cam))
        fwd = (to_cam / n) if n > 1e-4 else np.array([0.0, 0.0, 1.0], dtype=np.float32)
        up_ref = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        right = np.cross(up_ref, fwd)
        rn = float(np.linalg.norm(right))
        right = (right / rn) if rn > 1e-4 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        up = np.cross(fwd, right)
        cs, sn = math.cos(spin), math.sin(spin)
        rx = (right * cs + up * sn) * size
        ry = (-right * sn + up * cs) * size
        r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
        a, kd = float(alpha), float(kind)
        q0 = (*(pos - rx - ry), -1.0, -1.0, r, g, b, a, kd)
        q1 = (*(pos + rx - ry),  1.0, -1.0, r, g, b, a, kd)
        q2 = (*(pos + rx + ry),  1.0,  1.0, r, g, b, a, kd)
        q3 = (*(pos - rx + ry), -1.0,  1.0, r, g, b, a, kd)
        tris.extend([q0, q1, q2, q0, q2, q3])

    def add_filament_seg(p0, p1, half_w, rgb, alpha, u0=0.45, u1=0.55):
        seg = p1 - p0
        mid = 0.5 * (p0 + p1)
        view_dir = cam_pos - mid
        side = np.cross(seg, view_dir)
        sn = float(np.linalg.norm(side))
        if sn < 1e-6:
            return
        side = (side / sn) * half_w
        r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
        a = float(alpha)
        q0 = (*(p0 - side), u0, -1.0, r, g, b, a, 8.0)
        q1 = (*(p0 + side), u0,  1.0, r, g, b, a, 8.0)
        q2 = (*(p1 + side), u1,  1.0, r, g, b, a, 8.0)
        q3 = (*(p1 - side), u1, -1.0, r, g, b, a, 8.0)
        tris.extend([q0, q1, q2, q0, q2, q3])

    for hi in range(HAT_COUNT):
        if hi not in hat_skin_cache:
            continue
        hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
        hst = int(round(sim_out[hb + 0]))
        if hst not in target_states:
            continue
        st_id = int(round(sim_out[OUT_HAT_STYLE_BASE + hi]))
        if st_id != 6:  # STYLE_STAR_BEANIE only!
            continue
        tip = hat_tips[hi]
        if tip is None:
            continue

        model_m = hat_skin_cache[hi][0]
        sc = float(sim_out[hb + 10])
        R = model_m[:3, :3] / max(sc, 1e-4)
        hat_right = R[:, 0]
        hat_up = R[:, 1]
        hat_fwd = R[:, 2]

        # Read subtle inertial lag from C++17 BONE_POM_POM (bone 11)
        b11 = hb + 12 + 11 * 7
        lag_x = float(sim_out[b11 + 3]) * 0.035 * sc
        lag_z = float(sim_out[b11 + 5]) * 0.035 * sc

        # 1) Tilted Golden Braided Starlight Halo Ring (2 intertwined glowing golden filigree arcs!)
        tilt_ang = math.radians(13.5)
        orbit = clock * 0.65 + hi * 1.3
        ring_center = tip - hat_up * (0.016 * sc)
        ring_rad = 0.098 * sc
        n_seg = 30
        ring_pts = []
        for k in range(n_seg + 1):
            ang = orbit + (2.0 * math.pi * k / n_seg)
            # Local tilted halo ellipse in 3D hat space + organic filigree wave
            ca, sa = math.cos(ang), math.sin(ang)
            local_v = (
                hat_right * (ca * ring_rad)
                + hat_fwd * (sa * ring_rad * math.cos(tilt_ang))
                + hat_up * (sa * ring_rad * math.sin(tilt_ang) + 0.004 * sc * math.sin(ang * 3.0 + clock * 2.5))
            )
            ring_pts.append(ring_center + local_v)

        for k in range(n_seg):
            shimmer = 0.76 + 0.24 * math.sin(clock * 6.0 + k * 0.7)
            # Warm molten-gold backing filament + incandescent champagne core (reads crisply even against bright daylight sky!)
            add_filament_seg(ring_pts[k], ring_pts[k + 1], 0.0082 * sc, (0.96, 0.66, 0.12), 0.96 * shimmer, 0.48, 0.52)
            wob0 = hat_up * (0.0065 * sc * math.sin(k * 1.1 + clock * 2.0))
            wob1 = hat_up * (0.0065 * sc * math.sin((k + 1) * 1.1 + clock * 2.0))
            add_filament_seg(ring_pts[k] + wob0, ring_pts[k + 1] + wob1, 0.0046 * sc, (1.00, 0.86, 0.34), 0.82 * shimmer, 0.48, 0.52)

        # 2) Radiant 8-Ray Golden North Star Centerpiece perched at front-top of halo!
        north_pos = tip + hat_up * (0.016 * sc) + hat_fwd * (0.022 * sc)
        pulse = 0.92 + 0.14 * math.sin(clock * 4.5 + hi)
        add_filament_seg(tip - hat_up * (0.048 * sc), north_pos, 0.0056 * sc, (0.98, 0.72, 0.16), 0.96)
        add_billboard(north_pos, 0.082 * sc * pulse, (0.98, 0.70, 0.14), 1.00, 0.0, spin=0.06 * math.sin(clock * 1.8))
        add_billboard(north_pos, 0.046 * sc * (1.12 - 0.12 * pulse), (1.00, 0.96, 0.74), 0.98, 0.0, spin=math.pi * 0.25)

        # 3) 6 Dangling Golden Wish-Star Charms suspended below the halo ring on gossamer gold threads!
        charm_drops = (0.038, 0.062, 0.032, 0.068, 0.046, 0.056)
        for c in range(6):
            idx_r = int(round((c / 6.0) * n_seg)) % n_seg
            anchor_p = ring_pts[idx_r]
            drop = charm_drops[c] * sc
            sway_r = (0.009 * sc * math.sin(clock * 3.0 + c * 1.6) + lag_z) * hat_right
            sway_f = (0.009 * sc * math.cos(clock * 2.6 + c * 1.2) + lag_x) * hat_fwd
            charm_p = anchor_p - hat_up * drop + sway_r + sway_f
            add_filament_seg(anchor_p, charm_p, 0.0028 * sc, (0.96, 0.70, 0.16), 0.85)
            tw = 0.70 + 0.38 * (0.5 + 0.5 * math.sin(clock * 7.8 + c * 2.1 + hi))
            c_rgb = (0.98, 0.72, 0.16) if (c % 2 == 0) else (1.00, 0.88, 0.36)
            add_billboard(charm_p, (0.025 + 0.006 * (c % 2)) * sc * tw, c_rgb, 1.00 * tw, 0.0, spin=clock * 0.4 + c)

        # 4) 10 Orbiting Pinpoint Golden Stardust Micro-Glints dancing around the halo!
        for g in range(10):
            ga = -clock * 1.4 + g * (2.0 * math.pi / 10.0) + hi
            gr = ring_rad * (0.88 + 0.22 * math.sin(clock * 2.2 + g * 1.9))
            gy = 0.018 * sc * math.sin(clock * 3.1 + g * 2.3)
            gp = ring_center + hat_right * (math.cos(ga) * gr) + hat_fwd * (math.sin(ga) * gr) + hat_up * gy
            gtw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(clock * 11.0 + g * 3.1))
            add_billboard(gp, 0.012 * sc * gtw, (1.00, 0.90, 0.46), 0.92 * gtw, 1.0)

    if not tris:
        return np.zeros((0, 10), dtype=np.float32)
    return np.array(tris, dtype=np.float32)


_CN_FONT_CACHE = {}
_TOAST_CARD_CACHE = {}


def _get_cn_font(size: int):
    f = _CN_FONT_CACHE.get(size)
    if f is None:
        if CN_FONT_PATH.exists():
            f = ImageFont.truetype(str(CN_FONT_PATH), size)
        else:
            f = ImageFont.load_default()
        _CN_FONT_CACHE[size] = f
    return f


def _get_cached_toast_card(title_zh: str, sub_zh: str):
    key = (title_zh, sub_zh)
    cached = _TOAST_CARD_CACHE.get(key)
    if cached is not None:
        return cached
    f_title = _get_cn_font(17)
    f_sub = _get_cn_font(13)
    tmp_dr = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw1 = tmp_dr.textlength(title_zh, font=f_title)
    tw2 = tmp_dr.textlength(sub_zh, font=f_sub) if sub_zh else 0
    pw = min(370, int(max(tw1, tw2)) + 54)
    ph = 50 if sub_zh else 36
    card = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    dr = ImageDraw.Draw(card)
    dr.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=16, fill=(14, 20, 34, 192), outline=(95, 215, 255, 220), width=1)
    cx_b, cy_b = 20, ph // 2
    dr.ellipse((cx_b - 9, cy_b - 9, cx_b + 9, cy_b + 9), fill=(52, 196, 255, 255))
    dr.ellipse((cx_b - 5, cy_b - 5, cx_b + 5, cy_b + 5), fill=(215, 248, 255, 255))
    dr.text((38, 6 if sub_zh else 8), title_zh, font=f_title, fill=(248, 252, 255, 255))
    if sub_zh:
        dr.text((38, 28), sub_zh, font=f_sub, fill=(145, 235, 255, 255))
    rgba = np.asarray(card, dtype=np.uint8)
    bgr_card = rgba[:, :, [2, 1, 0]].astype(np.float32)
    alpha = (rgba[:, :, 3:4].astype(np.float32) / 255.0)
    res = (bgr_card, alpha, pw, ph)
    _TOAST_CARD_CACHE[key] = res
    return res


def _get_cached_label_card(label: str):
    key = ("__lbl__", label)
    cached = _TOAST_CARD_CACHE.get(key)
    if cached is not None:
        return cached
    f_sm = _get_cn_font(15)
    tmp_dr = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    pw = int(tmp_dr.textlength(label, font=f_sm)) + 20
    ph = 24
    card = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    dr = ImageDraw.Draw(card)
    dr.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=12, fill=(14, 24, 42, 185), outline=(95, 230, 255, 210), width=1)
    dr.text((10, 3), label, font=f_sm, fill=(210, 250, 255, 255))
    rgba = np.asarray(card, dtype=np.uint8)
    res = (rgba[:, :, [2, 1, 0]].astype(np.float32), rgba[:, :, 3:4].astype(np.float32) / 255.0, pw, ph)
    _TOAST_CARD_CACHE[key] = res
    return res


def draw_doubao_toast(frame_bgr: np.ndarray, title_zh: str, sub_zh: str = "", gaze_px=None, gaze_label: str = "", dock_right: bool = False):
    """Ultra-fast (<0.08ms!) ROI-cached corner toast pill + OpenCV eye-gaze reticle (zero full-frame Pillow round-trip!)."""
    h, w = frame_bgr.shape[:2]

    if gaze_px is not None:
        gx, gy = int(gaze_px[0]), int(gaze_px[1])
        if 30 <= gx < w - 30 and 30 <= gy < h - 30:
            r = 40
            cv2.circle(frame_bgr, (gx, gy), r, (255, 235, 90), 2, cv2.LINE_AA)
            cv2.circle(frame_bgr, (gx, gy), 4, (175, 245, 255), -1, cv2.LINE_AA)
            if gaze_label:
                lbgr, la, lpw, lph = _get_cached_label_card(gaze_label)
                bx0 = max(12, min(w - lpw - 12, gx - lpw // 2))
                by0 = max(12, gy + r + 8) if gy < 120 else max(12, gy - r - 32)
                roi = frame_bgr[by0 : by0 + lph, bx0 : bx0 + lpw]
                frame_bgr[by0 : by0 + lph, bx0 : bx0 + lpw] = (roi * (1.0 - la) + lbgr * la).astype(np.uint8)

    if title_zh:
        cbgr, ca, pw, ph = _get_cached_toast_card(title_zh, sub_zh)
        px0 = (w - pw - 14) if dock_right else 14
        py0 = 46
        if px0 >= 0 and py0 >= 0 and px0 + pw <= w and py0 + ph <= h:
            roi = frame_bgr[py0 : py0 + ph, px0 : px0 + pw]
            frame_bgr[py0 : py0 + ph, px0 : px0 + pw] = (roi * (1.0 - ca) + cbgr * ca).astype(np.uint8)


def draw_live_hud(frame_bgr: np.ndarray, hud_info: dict, pinch_px=None, interactive: bool = False, dock_right: bool = False):
    """Draw a compact corner PICO MR telemetry badge (never blocks center hats, faces, or VFX!)."""
    h, w = frame_bgr.shape[:2]

    # Subtle translucent two-finger pinch feedback ONLY while actively pinching (44x44 ROI blend — zero 2.76 MB full-frame copy!)
    if pinch_px is not None:
        px, py = int(pinch_px[0]), int(pinch_px[1])
        x1, y1 = max(0, px - 22), max(0, py - 22)
        x2, y2 = min(w, px + 22), min(h, py + 22)
        if x2 > x1 and y2 > y1:
            roi_p = frame_bgr[y1:y2, x1:x2]
            ov_p = roi_p.copy()
            lx, ly = px - x1, py - y1
            cv2.circle(ov_p, (lx - 9, ly), 7, (255, 240, 190), 2, cv2.LINE_AA)
            cv2.circle(ov_p, (lx + 9, ly), 7, (255, 240, 190), 2, cv2.LINE_AA)
            cv2.circle(ov_p, (lx, ly), 4, (130, 245, 255), -1, cv2.LINE_AA)
            cv2.addWeighted(ov_p, 0.72, roi_p, 0.28, 0.0, roi_p)

    # Ultra-compact corner telemetry pill (fits strictly in far left or right margin!)
    txt = f"LIVE MR | {hud_info['fps']:.0f} FPS | C++ {hud_info['sim_ms']:.2f}ms | GPU {hud_info['gpu_ms']:.1f}ms | Worn:{hud_info['worn']}"
    (tw, _th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 0.44, 1)
    pill_w = min(w - 28, tw + 36)
    pill_h = 28
    x0 = (w - pill_w - 14) if dock_right else 14
    y0 = 12
    roi = frame_bgr[y0 : y0 + pill_h, x0 : x0 + pill_w]
    bg_pill = np.full_like(roi, (16, 20, 30))
    cv2.addWeighted(bg_pill, 0.65, roi, 0.35, 0.0, roi)
    cv2.rectangle(frame_bgr, (x0, y0), (x0 + pill_w, y0 + pill_h), (110, 205, 255), 1, cv2.LINE_AA)
    cv2.circle(frame_bgr, (x0 + 13, y0 + 14), 4, (70, 235, 110), -1, cv2.LINE_AA)
    cv2.putText(frame_bgr, txt, (x0 + 25, y0 + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (240, 248, 255), 1, cv2.LINE_AA)

    if interactive:
        hint = "LDrag: Hat | H: Hat Style | RClick/B: Snowball | W: Swipe-All | D: Recolor | S/R: Recall | 0-3: VFX | ESC: Quit"
        cv2.putText(frame_bgr, hint, (18, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (235, 245, 255), 1, cv2.LINE_AA)


def run_live_mr(args):
    W, H = 1280, 720
    # Open live video source (street video clip or webcam)
    is_webcam = str(args.source).isdigit()
    if is_webcam:
        cap = cv2.VideoCapture(int(args.source))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
        src_fps = 30.0
        total_frames = 10**9
    else:
        src_path = Path(args.source)
        cap = cv2.VideoCapture(str(src_path))
        src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if args.start > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(args.start * src_fps)))
        total_frames = int(round(args.duration * src_fps)) if args.duration > 0 else int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Initialize real OpenGL 3.3 Core context on RTX 4070 Ti SUPER!
    assert glfw.init(), "GLFW failed to initialize"
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.VISIBLE, glfw.TRUE if not args.headless else glfw.FALSE)
    glfw.window_hint(glfw.RESIZABLE, glfw.FALSE)
    win = glfw.create_window(W, H, "XmasSpace PICO MR Live Real-Time Player", None, None)
    assert win is not None, "Failed to create OpenGL window"
    glfw.make_context_current(win)
    glfw.swap_interval(0 if args.record else 1)

    ctx = moderngl.create_context()
    print(f"[GPU] {ctx.info['GL_RENDERER']} | OpenGL {ctx.info['GL_VERSION']}")

    # 2x MSAA offscreen FBO + resolve FBO (cuts fragment shader cost in half while preserving silky-smooth edges!)
    msaa_col = ctx.renderbuffer((W, H), samples=2)
    msaa_dep = ctx.depth_renderbuffer((W, H), samples=2)
    msaa_fbo = ctx.framebuffer(color_attachments=[msaa_col], depth_attachment=msaa_dep)
    res_tex = ctx.texture((W, H), 3)
    res_fbo = ctx.framebuffer(color_attachments=[res_tex])
    readback_buf = bytearray(W * H * 3)

    # Load shaders
    prog_bg = ctx.program(vertex_shader=BACKDROP_VS, fragment_shader=BACKDROP_FS)
    prog_depth = ctx.program(vertex_shader=DEPTH_ONLY_VS, fragment_shader=DEPTH_ONLY_FS)
    prog_hat = ctx.program(vertex_shader=SKINNED_HAT_VS, fragment_shader=SKINNED_HAT_FS)
    prog_star = ctx.program(vertex_shader=STAR_VS, fragment_shader=STAR_FS)
    prog_snow = ctx.program(vertex_shader=SNOW_VS, fragment_shader=SNOW_FS)

    # Fullscreen backdrop quad
    quad = np.array([
        -1.0, -1.0, 0.0, 1.0,
         1.0, -1.0, 1.0, 1.0,
         1.0,  1.0, 1.0, 0.0,
        -1.0, -1.0, 0.0, 1.0,
         1.0,  1.0, 1.0, 0.0,
        -1.0,  1.0, 0.0, 0.0,
    ], dtype=np.float32)
    vao_bg = ctx.vertex_array(prog_bg, [(ctx.buffer(quad.tobytes()), "2f 2f", "in_pos", "in_uv")])
    bg_tex = ctx.texture((W, H), 3)
    bg_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)

    # Depth-only oval cranium holdout sphere
    sph_v, sph_i = build_uv_sphere(16, 24)
    vao_sphere = ctx.vertex_array(
        prog_depth,
        [(ctx.buffer(sph_v.tobytes()), "3f", "in_pos")],
        index_buffer=ctx.buffer(sph_i.tobytes()),
    )

    # Load ALL 9 production rigged hats (0=Santa + 1..8 Tripo3D Blessing Hats with embedded 2K calibrated PBR textures!)
    color_texs = [load_gl_texture(ctx, ASSETS_DIR / f"hat_color_{c}.png") for c in range(COLOR_COUNT)]
    santa_rm_tex = load_gl_texture(ctx, TEX_2K_DIR / "T_SantaHat_RM_2k.png")
    santa_norm_tex = load_gl_texture(ctx, TEX_2K_DIR / "T_SantaHat_Normal_2k.png")
    flat_white_tex = make_flat_texture(ctx, (230, 230, 230))
    flat_rm_tex = make_flat_texture(ctx, (255, 195, 0))
    flat_norm_tex = make_flat_texture(ctx, (128, 128, 255))

    hat_assets = {}
    for st_id, glb_p in enumerate(STYLE_GLB_PATHS):
        if not glb_p.exists():
            continue
        mesh_obj = SkinnedGlbMesh(glb_p)
        vbo_s = ctx.buffer(mesh_obj.interleaved.tobytes())
        ibo_s = ctx.buffer(mesh_obj.indices.tobytes())
        vao_s = ctx.vertex_array(
            prog_hat,
            [(vbo_s, "3f 3f 2f 4f 4f", "in_pos", "in_norm", "in_uv", "in_joints", "in_weights")],
            index_buffer=ibo_s,
        )
        if st_id == 0:
            base_t, rm_t, norm_t = color_texs[0], santa_rm_tex, santa_norm_tex
        else:
            emb = mesh_obj.embedded_textures
            base_t = load_gl_texture_bytes(ctx, emb["base"]) if "base" in emb else flat_white_tex
            rm_t = load_gl_texture_bytes(ctx, emb["rm"]) if "rm" in emb else flat_rm_tex
            norm_t = load_gl_texture_bytes(ctx, emb["normal"]) if "normal" in emb else flat_norm_tex
        hat_assets[st_id] = (mesh_obj, vao_s, base_t, rm_t, norm_t)
    print(f"[ASSETS] Preloaded {len(hat_assets)}/9 rigged Blessing Hats (Santa + 8 Tripo3D 2K PBR hats)")

    prog_hat["u_base_tex"].value = 0
    prog_hat["u_rm_tex"].value = 1
    prog_hat["u_norm_tex"].value = 2
    prog_hat["u_cam_pos"].value = (0.0, EYE_Y, 0.0)
    prog_hat["u_ambient_boost"].value = 1.0
    prog_hat["u_cull_hollow"].value = 1.0

    # Dynamic VBOs for 3-style Magic VFX & Procedural Snowballs/Shatter!
    star_vbo = ctx.buffer(reserve=256 * 1024)
    vao_star = ctx.vertex_array(prog_star, [(star_vbo, "3f 2f 4f 1f", "in_pos", "in_uv", "in_col", "in_kind")])
    snow_vbo = ctx.buffer(reserve=256 * 1024)
    vao_snow = ctx.vertex_array(prog_snow, [(snow_vbo, "3f 2f 4f 1f", "in_pos", "in_uv", "in_col", "in_kind")])

    # Camera matrices
    proj_m = make_perspective(HFOV_DEG, W / float(H), 0.05, 50.0)
    view_m = make_view(EYE_Y)
    vp_m = proj_m @ view_m
    vp_gl = vp_m.T.astype(np.float32).tobytes()
    prog_hat["u_view_proj"].write(vp_gl)
    prog_star["u_view_proj"].write(vp_gl)
    prog_snow["u_view_proj"].write(vp_gl)

    # Native C++17 480 Hz physics engine DLL + streaming multi-face MediaPipe tracker + Magic & Snowball VFX
    sim = NativeSimWorld(TOOLS_DIR / "xmas_sim.dll")
    sim_head_y = EYE_Y + 0.01
    sim_head_z = -0.42
    sim.seed(0.0, sim_head_y, sim_head_z, 0.0, 0.0, -1.0)
    tracker = RealTimeHeadTracker(W, H, HFOV_DEG)
    vfx = RealTimeDisneyVfx(style=args.vfx_style)
    blessing_vfx = RealTimeBlessingTextVfx(
        ctx, ASSETS_DIR, vp_gl, hat_count=HAT_COUNT, max_slots=MAX_TARGETS,
        eye_y=EYE_Y, hfov_deg=HFOV_DEG, aspect=(W / float(H)),
    )
    vfx_host = PCBlessingVfxHost(mode=args.vfx_mode, plugin_path=(args.vfx_plugin or None))
    vfx_host.attach(ctx, (W, H))
    snow_vfx = RealTimeSnowballVfx()

    # Interactive controls + toast state
    init_style_arg = -1
    if args.hat_style == "blessings":
        init_style_arg = -2
    elif args.hat_style.isdigit():
        init_style_arg = max(0, min(STYLE_COUNT - 1, int(args.hat_style)))
    mouse_state = {
        "x": W * 0.5, "y": H * 0.72, "down": False,
        "cmd": (CMD_SET_STYLE if init_style_arg != -1 else 0),
        "cmd_arg": init_style_arg,
        "style_cursor": init_style_arg,
        "paused": False,
        "toast_title": "", "toast_sub": "", "toast_until": -1.0,
    }

    def show_toast(title: str, sub: str, dur: float = 2.0):
        mouse_state["toast_title"] = title
        mouse_state["toast_sub"] = sub
        mouse_state["toast_until"] = vfx.clock + dur

    def on_cursor(_win, xpos, ypos):
        mouse_state["x"] = float(xpos)
        mouse_state["y"] = float(ypos)

    def on_button(_win, button, action, _mods):
        if button == glfw.MOUSE_BUTTON_LEFT:
            mouse_state["down"] = (action == glfw.PRESS)
        elif button == glfw.MOUSE_BUTTON_RIGHT and action == glfw.PRESS:
            mouse_state["cmd"] = CMD_THROW_SNOWBALL
            mouse_state["cmd_arg"] = -1
            show_toast("扔出互动雪球！", "AirHoops 抛物线手感 + 写实雪屑散落", 1.4)

    def on_key(_win, key, _sc, action, _mods):
        if action == glfw.PRESS:
            if key == glfw.KEY_ESCAPE:
                glfw.set_window_should_close(win, True)
            elif key in (glfw.KEY_R, glfw.KEY_S):
                mouse_state["cmd"] = CMD_RECALL_ALL
                show_toast("对豆包说：「收！」", "豆包：全部圣诞帽已收回 ★", 1.8)
            elif key in (glfw.KEY_D, glfw.KEY_C):
                mouse_state["cmd"] = CMD_RECOLOR_HAT
                mouse_state["cmd_arg"] = -1
                show_toast("对豆包说：「帮我改个颜色」", "豆包：正在为注视的圣诞帽随机换色 ★", 1.8)
            elif key == glfw.KEY_W:
                mouse_state["cmd"] = CMD_SWIPE_DRESS_ALL
                show_toast("右手左下→右上魔杖挥手！★", "视野内全部人物戴上随机颜色圣诞帽", 2.0)
            elif key == glfw.KEY_B:
                mouse_state["cmd"] = CMD_THROW_SNOWBALL
                mouse_state["cmd_arg"] = -1
                show_toast("扔出互动雪球！", "AirHoops 抛物线手感 + 写实雪屑散落", 1.4)
            elif key == glfw.KEY_H:
                nxt = mouse_state["style_cursor"] + 1
                if nxt >= STYLE_COUNT:
                    nxt = -1
                mouse_state["style_cursor"] = nxt
                mouse_state["cmd"] = CMD_SET_STYLE
                mouse_state["cmd_arg"] = nxt
                lbl = STYLE_NAMES_ZH[nxt] if 0 <= nxt < STYLE_COUNT else "全9款祝福帽随机"
                show_toast(f"切换祝福帽：{lbl}", "材质预测物理反馈 + 2K 校准 PBR", 1.8)
            elif key == glfw.KEY_SPACE:
                mouse_state["paused"] = not mouse_state["paused"]
            elif key == glfw.KEY_0:
                vfx.set_style("fusion")
                show_toast("切换特效：1+2 极光星光融合 ★", "迪士尼8色星芒 + MJ-A2 青蓝紫金丝带叠加", 1.5)
            elif key == glfw.KEY_1:
                vfx.set_style("classic")
                show_toast("切换特效：1 · 迪士尼经典星光", "8色微雕星芒 + 雪花冰晶", 1.5)
            elif key == glfw.KEY_2:
                vfx.set_style("helix")
                show_toast("切换特效：2 · 极光流彩丝带 (MJ A2)", "青蓝/紫粉/鎏金双螺旋轻纱 + 繁星尘", 1.5)
            elif key == glfw.KEY_3:
                vfx.set_style("nebula")
                show_toast("切换特效：3 · 星云鎏金彗尾 (MJ C4)", "铜金流星丝 + 宇宙蓝星云 + 柔焦光斑", 1.5)

    glfw.set_cursor_pos_callback(win, on_cursor)
    glfw.set_mouse_button_callback(win, on_button)
    glfw.set_key_callback(win, on_key)

    # Optional real-time FFmpeg pipe recorder (direct GPU framebuffer -> H.264 MP4 with ZERO disk frame dump!)
    ffmpeg_proc = None
    record_path = Path(args.record) if args.record else None
    if record_path:
        record_path.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_proc = subprocess.Popen(
            [
                str(FFMPEG), "-y",
                "-f", "rawvideo", "-pix_fmt", "bgr24",
                "-s", f"{W}x{H}", "-r", f"{src_fps:.4f}",
                "-i", "-",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(record_path),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    # Mode-specific scripted live gameplay schedules
    if args.mode == "exit":
        autoplay_throws = [(1, 0.40, 1.25)]
    elif args.mode == "showcase":
        # Full showcase: 1) Hat throw (0.6..1.8s), 2) Doubao gaze-recolor worn hat (3.1s),
        # 3) Doubao gaze-recolor floating tray hat (4.6s), 4) Two punchy snowballs (5.8s & 7.1s),
        # 5) Doubao "收！" recall (8.8s)!
        autoplay_throws = [(1, 0.65, 1.75)]
    elif args.mode == "crowd":
        # Crowd wand-swipe showcase: right-hand bottom-left->top-right swipe (1.0..1.5s) dresses ALL people in FOV,
        # then Doubao gaze recolor (3.6s), punchy snowballs (5.2s & 6.4s), then Doubao "收！" (8.3s)!
        autoplay_throws = []
    elif args.mode == "distant":
        # Distant full-body plaza showcase: 3 Hats + 1 Snowball layout!
        autoplay_throws = [(1, 2.55, 3.35)]
    elif args.mode == "blessings":
        # 8-Blessing-Hat Crowd Showcase (all 8 new Tripo3D hats with material-predicted physics + 3D Star Halo VFX!):
        # Wave 1 (0.4..1.4s): Dress all 3 walkers in Caishen (8), Tiger (3), Star Beanie (6 + custom 3D Star Halo)!
        # Wave 2 (4.2s): Swap all 3 walkers to Cowboy (4), Koi (5), Persimmon (7)!
        # Wave 3 (7.2s): Swap all 3 walkers to Fushen (1), Goblin (2), Caishen (8)!
        autoplay_throws = []
    elif args.mode == "caishen_star":
        # Close-up Single-Person Material Physics Showcase:
        # 1) Pinch & toss Caishen Hat (twin rigid 24K gold coins bobbing + crimson silk tassels!)
        # 2) Pinch & toss Star Beanie (cozy chunky knit + our custom real-time 3D Golden Starlight Halo VFX!)
        autoplay_throws = [
            (0, 0.55, 1.55),  # Slot 0 = Caishen Hat (twin pure-gold coins!)
            (2, 5.10, 6.10),  # Slot 2 = Star Beanie + Custom 3D Starlight Halo!
        ]
    else:
        autoplay_throws = [
            (1, 0.85, 2.05),
            (0, 4.70, 5.85),
        ]

    # Helper to compute foreground 4-item tray positions: 3 Santa Hats (0..2) + 1 Snowball (slot 3)!
    tray_side = [-0.315, -0.105, 0.105]
    tray_depth = [0.045, 0.0, 0.0]
    def tray_crown_pos(slot: int) -> np.ndarray:
        return np.array([
            tray_side[slot],
            sim_head_y - 0.25 + 0.14,
            sim_head_z - (0.58 + tray_depth[slot]),
        ], dtype=np.float64)

    def tray_snowball_pos() -> np.ndarray:
        return np.array([
            0.315,
            sim_head_y - 0.175,
            sim_head_z - 0.615,
        ], dtype=np.float64)

    fx = (W * 0.5) / math.tan(math.radians(HFOV_DEG * 0.5))
    fy = fx
    cx, cy = W * 0.5, H * 0.5

    dt_fixed = 1.0 / src_fps
    frame_idx = 0
    throws_done = 0
    t_wall_start = time.perf_counter()
    fps_ema = src_fps
    track_ms_ema = 10.0
    sim_ms_ema = 0.1
    gpu_ms_ema = 1.0
    last_bgr = None
    sheet_tiles = []
    fired_events = set()
    last_sim_out = np.zeros(OUTPUT_SIZE, dtype=np.float32)

    if record_path:
        if args.mode == "coffee":
            sheet_frames = {10, 46, 66, 72, 78, 86, 130, 178, 184, 192, 238, 294}
        elif args.mode == "showcase":
            # 12 frames covering: float, pinch, magic flight, worn, Doubao gaze worn recolor, Doubao tray recolor,
            # snowball flight (magic+snow), snowball smash burst, snow falling/fading near bottom, 2nd smash, Doubao "收!", recalled!
            sheet_frames = {15, 42, 60, 76, 94, 102, 140, 178, 186, 198, 224, 268}
        elif args.mode == "crowd":
            # 12 frames covering: crowd walking, right-hand diagonal wand-swipe arc, 3 hats flying, ALL 3 people wearing distinct hats,
            # Doubao recolor, snowball flight + impact + falling fade, Doubao "收!"!
            sheet_frames = {10, 32, 40, 48, 62, 86, 114, 160, 168, 180, 212, 255}
        elif args.mode == "distant":
            sheet_frames = {8, 28, 36, 42, 49, 58, 76, 86, 96, 108, 124, 136}
        elif args.mode == "blessings":
            sheet_frames = {18, 42, 60, 82, 102, 120, 140, 162, 182, 202, 220, 236}
        elif args.mode == "caishen_star":
            sheet_frames = {12, 34, 48, 62, 82, 114, 142, 168, 188, 212, 244, 280}
        else:
            sheet_frames = {6, 22, 34, 38, 44, 52, 68, 88, 108, 126, 144, 158}
    else:
        sheet_frames = set()

    print(f"[LIVE MR] Running {'REAL-TIME AUTOPLAY + RECORD' if args.autoplay else 'INTERACTIVE REAL-TIME PLAY'} (mode={args.mode}, vfx={args.vfx_style}, {W}x{H} @ {src_fps:.1f}fps)...")

    while not glfw.window_should_close(win):
        t_frame0 = time.perf_counter()
        glfw.poll_events()

        if not mouse_state["paused"] or last_bgr is None:
            ok, bgr = cap.read()
            if not ok or frame_idx >= total_frames:
                if args.loop and not is_webcam and not record_path:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(args.start * src_fps)))
                    tracker.reset_stream()
                    continue
                break
            if bgr.shape[1] != W or bgr.shape[0] != H:
                bgr = cv2.resize(bgr, (W, H), interpolation=cv2.INTER_AREA)
            last_bgr = bgr
        else:
            bgr = last_bgr

        t_sim_sec = frame_idx * dt_fixed

        # Convert video frame BGR -> RGB ONCE per frame (shared by MediaPipe tracker & OpenGL backdrop!)
        rgb_bg = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

        # --- [1] REAL-TIME STREAMING MULTI-FACE 3D HEAD TRACKING ---
        t_tr0 = time.perf_counter()
        targets_list = tracker.track_frame(rgb_bg, int(round(dt_fixed * 1000.0)))
        track_ms = (time.perf_counter() - t_tr0) * 1000.0
        track_ms_ema = track_ms_ema * 0.85 + track_ms * 0.15

        # --- [2] PACK REAL-TIME HAND + GAZE + MULTI-TARGET INPUTS FOR C++17 xmas_sim.dll ---
        in_b = sim.in_buf
        in_b.fill(0.0)
        in_b[72] = 0.0; in_b[73] = sim_head_y; in_b[74] = sim_head_z
        in_b[75] = 0.0; in_b[76] = -1.0
        in_b[78] = 80.0
        in_b[80] = 0.0

        primary_in_frame = None
        for t_idx, st in enumerate(targets_list[:MAX_TARGETS]):
            if st.get("valid"):
                base = 88 + t_idx * 11
                in_b[base + 0] = 1.0
                in_b[base + 1] = 1.0 if st.get("in_frame") else 0.0
                in_b[base + 2 : base + 5] = st["pos"]
                in_b[base + 5 : base + 9] = st["quat"]
                in_b[base + 9] = st["scale"]
                in_b[base + 10] = st["confidence"]
                if st.get("in_frame") and primary_in_frame is None:
                    primary_in_frame = st

        # Default eye-gaze: in interactive mode use cursor ray (so gazing at ANY hat + pressing D recolors THAT exact hat!),
        # in autoplay aim at primary person or scripted gazed hat!
        gaze_px = None
        gaze_label = ""
        eye_origin = np.array([0.0, sim_head_y, sim_head_z], dtype=np.float64)
        gaze_aim_pt = None

        if not args.autoplay:
            # Map cursor to 3D gaze ray so hovering over ANY worn/floating hat or person focuses it naturally!
            gx_ray = (mouse_state["x"] - cx) / fx
            gy_ray = -(mouse_state["y"] - cy) / fy
            gdir = np.array([gx_ray, gy_ray, -1.0], dtype=np.float64)
            gdir /= max(float(np.linalg.norm(gdir)), 1e-5)
            in_b[81:84] = eye_origin
            in_b[84:87] = gdir
            in_b[87] = 1.0
        elif primary_in_frame is not None:
            gaze_aim_pt = np.array(primary_in_frame["pos"], dtype=np.float64)

        # Scripted Doubao & Snowball & Right-Hand Wand-Swipe timeline for showcase / crowd demos!
        if args.autoplay and args.mode == "showcase":
            # Phase A (2.75..3.95s): Gaze straight at worn hat on walking man -> Doubao "帮我改个颜色"!
            if 2.75 <= t_sim_sec <= 4.05:
                for hi in range(HAT_COUNT):
                    hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
                    if int(round(last_sim_out[hb + 0])) == 3 and last_sim_out[hb + 1] > 0.5:
                        hp = np.array(last_sim_out[hb + 3 : hb + 6], dtype=np.float64) + np.array([0.0, 0.11, 0.0])
                        gaze_aim_pt = hp
                        gaze_px = project_stage_to_px(hp, W, H, fx, fy, cx, cy)
                        gaze_label = "眼球注视中 · 佩戴圣诞帽"
                        break
                if t_sim_sec >= 3.10 and "doubao_recolor_worn" not in fired_events:
                    fired_events.add("doubao_recolor_worn")
                    mouse_state["cmd"] = CMD_RECOLOR_HAT
                    mouse_state["cmd_arg"] = -1
                    show_toast("对豆包说：「帮我改个颜色」", "豆包：已为眼球注视的圣诞帽随机换色 ★", 1.35)

            # Phase B (4.30..5.45s): Gaze at floating left tray hat -> Doubao "帮我改个颜色"!
            elif 4.30 <= t_sim_sec <= 5.45:
                tp_l = tray_crown_pos(0)
                gaze_aim_pt = tp_l
                gaze_px = project_stage_to_px(tp_l, W, H, fx, fy, cx, cy)
                gaze_label = "眼球注视中 · 悬浮圣诞帽"
                if t_sim_sec >= 4.60 and "doubao_recolor_tray" not in fired_events:
                    fired_events.add("doubao_recolor_tray")
                    mouse_state["cmd"] = CMD_RECOLOR_HAT
                    mouse_state["cmd_arg"] = -1
                    show_toast("对豆包说：「帮我改个颜色」", "豆包：已为悬浮圣诞帽换色 ★", 1.25)

            # Phase C (5.75s & 7.05s): Two punchy AirHoops-feel snowball throws with magic+snow trail & body shatter!
            if t_sim_sec >= 5.75 and "snowball_1" not in fired_events:
                fired_events.add("snowball_1")
                mouse_state["cmd"] = CMD_THROW_SNOWBALL
                mouse_state["cmd_arg"] = 0
                show_toast("互动雪球发射！", "15cm 写实雪球抛物线 + 雪屑滑落渐隐", 1.45)
            if t_sim_sec >= 7.05 and "snowball_2" not in fired_events:
                fired_events.add("snowball_2")
                mouse_state["cmd"] = CMD_THROW_SNOWBALL
                mouse_state["cmd_arg"] = 0
                show_toast("连发雪球命中！★", "雪块在身上砸开滑落 → 接近地面渐变消失", 1.45)

            # Phase D (8.70s): Doubao "收!" / "帽子收回" recalls all hats!
            if t_sim_sec >= 8.70 and "doubao_recall" not in fired_events:
                fired_events.add("doubao_recall")
                mouse_state["cmd"] = CMD_RECALL_ALL
                show_toast("对豆包说：「收！」（帽子收回）", "豆包：全部圣诞帽已收回 ★", 1.6)

        elif args.autoplay and args.mode == "crowd":
            # Phase A (0.95..1.42s): REAL right-hand bottom-left -> top-right wand-swipe gesture fed straight into C++17!
            if 3.45 <= t_sim_sec <= 4.65:
                for hi in range(HAT_COUNT):
                    hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
                    if int(round(last_sim_out[hb + 0])) == 3 and last_sim_out[hb + 1] > 0.5:
                        hp = np.array(last_sim_out[hb + 3 : hb + 6], dtype=np.float64) + np.array([0.0, 0.11, 0.0])
                        gaze_aim_pt = hp
                        gaze_px = project_stage_to_px(hp, W, H, fx, fy, cx, cy)
                        gaze_label = "眼球注视中 · 佩戴圣诞帽"
                        break
                if t_sim_sec >= 3.70 and "crowd_recolor" not in fired_events:
                    fired_events.add("crowd_recolor")
                    mouse_state["cmd"] = CMD_RECOLOR_HAT
                    mouse_state["cmd_arg"] = -1
                    show_toast("对豆包说：「帮我改个颜色」", "豆包：已为注视的圣诞帽随机换色 ★", 1.35)
            if t_sim_sec >= 5.15 and "crowd_snow_1" not in fired_events:
                fired_events.add("crowd_snow_1")
                mouse_state["cmd"] = CMD_THROW_SNOWBALL
                mouse_state["cmd_arg"] = 0
                show_toast("互动雪球砸开！", "15cm 真实雪块飞溅 → 落至地面渐变消失", 1.50)
            if t_sim_sec >= 6.45 and "crowd_snow_2" not in fired_events:
                fired_events.add("crowd_snow_2")
                mouse_state["cmd"] = CMD_THROW_SNOWBALL
                mouse_state["cmd_arg"] = 1 if (len(targets_list) > 1 and targets_list[1].get("in_frame")) else 0
                show_toast("连发雪球命中！★", "雪球砸在角色身上碎裂滑落 → 接近地面渐变消失", 1.45)
            if t_sim_sec >= 8.25 and "crowd_recall" not in fired_events:
                fired_events.add("crowd_recall")
                mouse_state["cmd"] = CMD_RECALL_ALL
                show_toast("对豆包说：「收！」", "豆包：全部圣诞帽已收回 ★", 1.6)

        elif args.autoplay and args.mode == "distant":
            # Keep compact corner hints concise & tucked away in top-left corner (zero overlap on person/hat/VFX!)
            if t_sim_sec >= 0.72 and "dist_snow_hint1" not in fired_events:
                fired_events.add("dist_snow_hint1")
                show_toast("3帽 + 1雪球 · 远距投掷 ★", "15cm雪球抛物线击中 → 落地渐隐", 1.8)
            if t_sim_sec >= 3.25 and "dist_hat_hint" not in fired_events:
                fired_events.add("dist_hat_hint")
                show_toast("1+2 融合特效 + 帽尖飘雪 ★", "迪士尼星芒 × 极光丝带", 1.5)
            if t_sim_sec >= 4.45 and "dist_snow_hint2" not in fired_events:
                fired_events.add("dist_snow_hint2")
                show_toast("雪球自动补充 · 再次命中", "15cm 真实雪花飞溅 + 碎雪滑落渐隐", 1.5)

        elif args.autoplay and args.mode == "blessings":
            # Showcase ALL 8 new Tripo3D Blessing Hats across 3 walking people in 3 crisp waves!
            # Wave 1 (0.55..1.25s): Caishen (8), Tiger (3), Star Beanie (6 + custom 3D Star Halo!)
            # Wave 2 (3.70..4.40s): Cowboy (4), Koi (5), Persimmon (7)
            # Wave 3 (6.80..7.50s): Fushen (1), Goblin (2), Caishen (8)
            wave_plan = [
                (0.45, "b_w1_s0", 8, 0, "祝福帽波次 1：财神 × 虎头 × 星愿", "24K纯金铜钱弹性抖动 + 稳贴毛线帽&3D星光环"),
                (0.70, "b_w1_t0", -99, 0, "", ""),
                (0.85, "b_w1_s1", 3, 1, "", ""),
                (1.05, "b_w1_t1", -99, 1, "", ""),
                (1.20, "b_w1_s2", 6, 2, "", ""),
                (1.40, "b_w1_t2", -99, 2, "", ""),
                (3.65, "b_w2_s0", 4, 0, "祝福帽波次 2：牛仔 × 锦鲤 × 柿柿如意", "硬挺鞍革+羽毛微颤 / 锦鲤游动鳍 / 沉重翡翠摆"),
                (3.85, "b_w2_t0", -99, 0, "", ""),
                (4.00, "b_w2_s1", 5, 1, "", ""),
                (4.20, "b_w2_t1", -99, 1, "", ""),
                (4.35, "b_w2_s2", 7, 2, "", ""),
                (4.55, "b_w2_t2", -99, 2, "", ""),
                (6.75, "b_w3_s0", 1, 0, "祝福帽波次 3：福神 × 地精 × 财神", "长丝带空气飘扬 / 卷尖丝绒垂坠 / 双24K金铜钱"),
                (6.95, "b_w3_t0", -99, 0, "", ""),
                (7.10, "b_w3_s1", 2, 1, "", ""),
                (7.30, "b_w3_t1", -99, 1, "", ""),
                (7.45, "b_w3_s2", 8, 2, "", ""),
                (7.65, "b_w3_t2", -99, 2, "", ""),
            ]
            for ev_t, ev_key, st_or_throw, tgt_i, t_title, t_sub in wave_plan:
                if t_sim_sec >= ev_t and ev_key not in fired_events:
                    fired_events.add(ev_key)
                    if st_or_throw >= 0:
                        mouse_state["cmd"] = CMD_SET_STYLE
                        mouse_state["cmd_arg"] = st_or_throw
                        if t_title:
                            show_toast(t_title, t_sub, 2.5)
                    else:
                        if tgt_i < len(targets_list) and targets_list[tgt_i].get("in_frame"):
                            gaze_aim_pt = np.array(targets_list[tgt_i]["pos"], dtype=np.float64)
                        mouse_state["cmd"] = CMD_THROW_HAT
                        mouse_state["cmd_arg"] = -1
                    break
            # Keep gaze aimed at upcoming throw target right before throw trigger
            for ev_t, ev_key, st_or_throw, tgt_i, _, _ in wave_plan:
                if st_or_throw == -99 and ev_key not in fired_events and (ev_t - 0.18) <= t_sim_sec <= (ev_t + 0.05):
                    if tgt_i < len(targets_list) and targets_list[tgt_i].get("in_frame"):
                        gaze_aim_pt = np.array(targets_list[tgt_i]["pos"], dtype=np.float64)
                    break

        elif args.autoplay and args.mode == "caishen_star":
            if t_sim_sec >= 0.50 and "cs_h1" not in fired_events:
                fired_events.add("cs_h1")
                show_toast("中式财神帽 · 双纯金方孔铜钱 ★", "100%刚性24K金铜钱弹性抖动 · 贴合无穿帮", 3.6)
            if t_sim_sec >= 5.05 and "cs_h2" not in fired_events:
                fired_events.add("cs_h2")
                show_toast("心想事成星愿帽 · 实时3D星光光环 ★", "粗棒毛线帽稳贴不抖 + 悬浮金星光环与垂坠星饰", 4.0)

        if args.autoplay and gaze_aim_pt is not None:
            gdir = gaze_aim_pt - eye_origin
            gdir /= max(float(np.linalg.norm(gdir)), 1e-5)
            in_b[81:84] = eye_origin
            in_b[84:87] = gdir
            in_b[87] = 1.0

        if mouse_state["cmd"] != 0:
            in_b[77] = float(mouse_state["cmd"])
            in_b[121] = float(mouse_state["cmd_arg"])
            mouse_state["cmd"] = 0
            mouse_state["cmd_arg"] = -1

        pinch_px = None
        rh = 36
        if args.autoplay:
            # In distant mode, perform REAL physical MR hand pickup & AirHoops whip-throw of the 4th-slot floating snowball!
            distant_snow_throws = [(0.75, 1.32), (4.42, 4.90)] if args.mode == "distant" else []
            did_snow_hand = False
            for sp_start, sp_rel in distant_snow_throws:
                approach = max(0.05, sp_start - 0.22)
                if approach <= t_sim_sec <= sp_rel + 0.22:
                    sb_c = tray_snowball_pos()
                    in_b[rh + 0] = 1.0
                    if t_sim_sec < sp_start:
                        u = (t_sim_sec - approach) / max(0.05, sp_start - approach)
                        pos = sb_c + np.array([0.09 * (1.0 - u), -0.04 * (1.0 - u), 0.04 * (1.0 - u)])
                        gap = 0.085 - 0.032 * u
                    elif t_sim_sec < sp_rel:
                        u = (t_sim_sec - sp_start) / max(0.05, sp_rel - sp_start)
                        # Wind back smoothly (0..0.65), then brisk AirHoops forward whip-throw (0.65..1.0)!
                        if u < 0.65:
                            w_u = u / 0.65
                            pos = sb_c + np.array([-0.04 * w_u, 0.08 * w_u, 0.14 * w_u])
                        else:
                            f_u = (u - 0.65) / 0.35
                            pos = sb_c + np.array([-0.04 - 0.06 * f_u, 0.08 + 0.10 * f_u, 0.14 - 0.34 * f_u])
                        gap = 0.015
                        pinch_px = project_stage_to_px(pos, W, H, fx, fy, cx, cy)
                    else:
                        pos = sb_c + np.array([-0.10, 0.19, -0.24])
                        gap = 0.095
                    in_b[rh + 1 : rh + 4] = [pos[0] - gap * 0.5, pos[1], pos[2]]
                    in_b[rh + 4 : rh + 7] = [pos[0] + gap * 0.5, pos[1], pos[2]]
                    in_b[rh + 13] = 1.0
                    in_b[rh + 14 : rh + 17] = [pos[0], pos[1] - 0.03, pos[2] + 0.02]
                    in_b[rh + 17] = 1.0
                    did_snow_hand = True
                    break

            if did_snow_hand:
                pass
            elif args.mode == "crowd" and 0.90 <= t_sim_sec <= 1.38:
                # Feed ACTUAL open right-hand bottom-left -> top-right sweep coordinates directly to C++17 swipe detector!
                u = (t_sim_sec - 0.90) / 0.42
                u_clamped = max(0.0, min(1.0, u))
                sx = -0.34 + 0.68 * u_clamped
                sy = sim_head_y - 0.28 + 0.48 * u_clamped
                sz = sim_head_z - 0.56
                in_b[rh + 0] = 1.0
                in_b[rh + 1 : rh + 4] = [sx - 0.055, sy, sz]  # open hand (>6.8cm gap)
                in_b[rh + 4 : rh + 7] = [sx + 0.055, sy, sz]
                in_b[rh + 13] = 1.0
                in_b[rh + 14 : rh + 17] = [sx, sy - 0.03, sz + 0.02]
                in_b[rh + 17] = 1.0
                vfx.emit_wand_point((sx, sy, sz))
                pinch_px = project_stage_to_px((sx, sy, sz), W, H, fx, fy, cx, cy)
            else:
                for slot_idx, p_start, p_rel in autoplay_throws:
                    approach = max(0.05, p_start - 0.25)
                    if approach <= t_sim_sec <= p_rel + 0.30:
                        center = tray_crown_pos(slot_idx)
                        in_b[rh + 0] = 1.0
                        if t_sim_sec < p_start:
                            u = (t_sim_sec - approach) / max(0.05, p_start - approach)
                            pos = center + np.array([0.12 * (1.0 - u), -0.05 * (1.0 - u), 0.04 * (1.0 - u)])
                            gap = 0.085 - 0.032 * u
                        elif t_sim_sec < p_rel:
                            u = (t_sim_sec - p_start) / max(0.05, p_rel - p_start)
                            pull_in = -center[0] * 0.45 * math.sin(u * math.pi)
                            sway_x = pull_in + 0.135 * math.sin(u * math.pi * 2.2)
                            lift_y = 0.105 * math.sin(u * math.pi)
                            pos = center + np.array([sway_x, lift_y, 0.03 * math.sin(u * math.pi)])
                            gap = 0.015
                            pinch_px = project_stage_to_px(pos, W, H, fx, fy, cx, cy)
                        else:
                            pos = center + np.array([0.04, 0.08, -0.03])
                            gap = 0.095
                        in_b[rh + 1 : rh + 4] = [pos[0] - gap * 0.5, pos[1], pos[2]]
                        in_b[rh + 4 : rh + 7] = [pos[0] + gap * 0.5, pos[1], pos[2]]
                        roll = 0.22 * math.sin(max(0.0, t_sim_sec - p_start) * 5.0) if p_start <= t_sim_sec < p_rel else 0.0
                        in_b[rh + 10 : rh + 14] = [0.0, 0.0, math.sin(roll * 0.5), math.cos(roll * 0.5)]
                        in_b[rh + 14 : rh + 17] = [pos[0], pos[1] - 0.04, pos[2] + 0.03]
                        in_b[rh + 17] = 1.0
                        break
        else:
            # Interactive live mouse-to-3D MR hand mapping at tray depth (~1.00 m in front of camera)
            z_plane = 1.00
            mx = ((mouse_state["x"] - cx) / fx) * z_plane
            my = EYE_Y - ((mouse_state["y"] - cy) / fy) * z_plane
            mz = -z_plane
            gap = 0.015 if mouse_state["down"] else 0.090
            in_b[rh + 0] = 1.0
            in_b[rh + 1 : rh + 4] = [mx - gap * 0.5, my, mz]
            in_b[rh + 4 : rh + 7] = [mx + gap * 0.5, my, mz]
            in_b[rh + 13] = 1.0
            in_b[rh + 14 : rh + 17] = [mx, my - 0.04, mz + 0.03]
            in_b[rh + 17] = 1.0
            if mouse_state["down"]:
                pinch_px = (mouse_state["x"], mouse_state["y"])

        # --- [3] STEP REAL-TIME C++17 480 Hz PHYSICS DLL ---
        t_s0 = time.perf_counter()
        sim_out = sim.tick(dt_fixed)
        last_sim_out = sim_out.copy()
        sim_ms = (time.perf_counter() - t_s0) * 1000.0
        sim_ms_ema = sim_ms_ema * 0.85 + sim_ms * 0.15

        evt_code = int(round(sim_out[OUT_EVENT]))
        evt_hat_idx = int(round(sim_out[OUT_EVENT_HAT]))
        if evt_code == EVT_LAUNCHED:
            throws_done += 1
        elif evt_code == EVT_SWIPE_ALL:
            throws_done += 1
            show_toast("右手左下→右上挥手触发！★", "视野内全部人物戴上随机颜色圣诞帽", 2.0)
        elif evt_code == EVT_RECOLORED and 0 <= evt_hat_idx < HAT_COUNT:
            c_zh = COLOR_NAMES_ZH[max(0, min(COLOR_COUNT - 1, int(round(sim_out[OUT_HAT_COLOR_BASE + evt_hat_idx]))))]
            mouse_state["toast_sub"] = f"豆包：圣诞帽 #{evt_hat_idx + 1} 已变为「{c_zh}」★"

        # Precompute GPU skinning matrices + exact animated hat-tip (pom_pom) world positions for all visible hats (all 9 styles)!
        hat_skin_cache = {}
        hat_tips = [None] * HAT_COUNT
        for hi in range(HAT_COUNT):
            hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            if sim_out[hb + 1] <= 0.5:
                continue
            st_id = int(round(sim_out[OUT_HAT_STYLE_BASE + hi]))
            if st_id not in hat_assets:
                st_id = 0
            mesh_obj = hat_assets[st_id][0]
            hst = int(round(sim_out[hb + 0]))
            dy_fit, sc_fit = STYLE_WEAR_FIT.get(st_id, (0.0, 1.0)) if hst == 3 else (0.0, 1.0)
            s = float(sim_out[hb + 10]) * sc_fit
            pos_h = np.array(sim_out[hb + 3 : hb + 6], dtype=np.float32)
            quat_h = sim_out[hb + 6 : hb + 10]
            if dy_fit != 0.0:
                rot_h = quat_xyzw_to_mat4(quat_h)[:3, :3]
                pos_h = pos_h + rot_h @ np.array([0.0, dy_fit * s, 0.0], dtype=np.float32)
            model_m = trs_to_mat4(pos_h, quat_h, (s, s, s))
            skin_mats = mesh_obj.compute_skin_matrices(sim_out, hb)
            hat_skin_cache[hi] = (model_m, skin_mats, st_id)
            hat_tips[hi] = mesh_obj.tip_world_pos(model_m)

        if vfx_host.builtin_enabled:
            vfx.update(sim_out, dt_fixed, hat_tips=hat_tips)
        else:
            vfx.clock += dt_fixed
        vfx_host.step(sim_out, hat_skin_cache, hat_tips, dt_fixed)
        blessing_vfx.step(
            dt_fixed,
            sim_out,
            OUT_HEADER_SIZE,
            OUT_HAT_STRIDE,
            OUT_HAT_STYLE_BASE,
            OUT_EVENT,
            OUT_EVENT_HAT,
            EVT_LANDED,
        )
        snow_vfx.update(sim_out, targets_list, dt_fixed)

        # --- [4] REAL-TIME OPENGL 3.3 GPU RENDER ON RTX 4070 Ti SUPER ---
        t_g0 = time.perf_counter()
        msaa_fbo.use()
        ctx.viewport = (0, 0, W, H)
        ctx.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)

        # Pass 0: Live video passthrough backdrop (reusing already-converted rgb_bg!)
        bg_tex.write(rgb_bg)
        bg_tex.use(0)
        ctx.disable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        vao_bg.render(moderngl.TRIANGLES)

        # Pass 1: Hardware GPU depth-only anatomical oval skull holdout occluders for ALL active people!
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.depth_func = "<"
        occluder_poses = []
        covered_targets = set()
        for hi in range(HAT_COUNT):
            hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            if sim_out[hb + 1] > 0.5:
                hst = int(round(sim_out[hb + 0]))
                ti = int(round(sim_out[hb + 2]))
                if hst == 3:
                    b0 = hb + 12
                    st_id = int(round(sim_out[OUT_HAT_STYLE_BASE + hi]))
                    dy_f, sc_f = STYLE_WEAR_FIT.get(st_id, (0.0, 1.0))
                    hs = float(sim_out[hb + 10])
                    occluder_poses.append((
                        np.array(sim_out[hb + 3 : hb + 6], dtype=np.float32),
                        sim_out[hb + 6 : hb + 10],
                        hs,
                        np.array(sim_out[b0 : b0 + 3], dtype=np.float32) * hs,
                        st_id,
                        dy_f * hs * sc_f,
                        sc_f,
                    ))
                    if ti >= 0:
                        covered_targets.add(ti)

        if occluder_poses:
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = (moderngl.ZERO, moderngl.ONE)
            for h_pos, h_quat, hs, root_dp, st_id, dy_shift, sc_f in occluder_poses:
                rot_m = quat_xyzw_to_mat4(h_quat)[:3, :3]
                if st_id == 0:
                    # Santa hat anatomical skull & forehead depth holdout
                    local_off = np.array([0.0, -0.010 * hs, -0.034 * hs], dtype=np.float32) + root_dp
                    occ_pos = h_pos + rot_m @ local_off
                    occ_m = trs_to_mat4(occ_pos, h_quat, (0.072 * hs, 0.042 * hs, 0.064 * hs))
                    prog_depth["u_mvp"].write((vp_m @ occ_m).T.astype(np.float32).tobytes())
                    vao_sphere.render(moderngl.TRIANGLES)

                    face_off = np.array([0.0, -0.064 * hs, -0.008 * hs], dtype=np.float32) + root_dp
                    face_pos = h_pos + rot_m @ face_off
                    face_m = trs_to_mat4(face_pos, h_quat, (0.094 * hs, 0.074 * hs, 0.064 * hs))
                    prog_depth["u_mvp"].write((vp_m @ face_m).T.astype(np.float32).tobytes())
                    vao_sphere.render(moderngl.TRIANGLES)
                else:
                    # Tripo Blessing Hats (1..8) — Full-Height Anatomical Head Depth Holdout (matched to sc_f!):
                    hs_fit = hs * sc_f
                    # 1) Upper Cranium Core strictly inside the hat dome & forehead (front Z safely behind cuff inner wall!)
                    cr_rx = 0.076 if st_id == 7 else 0.090
                    cr_ry = 0.062 if st_id == 7 else 0.074
                    cr_rz = 0.056 if st_id == 7 else 0.072
                    cr_z  = -0.022 if st_id == 7 else -0.012
                    cr_y  = 0.024 if st_id == 7 else 0.018
                    cranium_off = np.array([0.0, dy_shift + cr_y * hs_fit, cr_z * hs_fit], dtype=np.float32) + root_dp
                    cranium_pos = h_pos + rot_m @ cranium_off
                    cranium_m = trs_to_mat4(cranium_pos, h_quat, (cr_rx * hs_fit, cr_ry * hs_fit, cr_rz * hs_fit))
                    prog_depth["u_mvp"].write((vp_m @ cranium_m).T.astype(np.float32).tobytes())
                    vao_sphere.render(moderngl.TRIANGLES)

                    # 2) Temple-to-Temple Rear-Rim Blocker strictly in the rear half (front Z <= +0.024, width +/-0.096*hs_fit)
                    #    -> completely hides left/right back-rim corners on 3/4 turned heads (Star Beanie / Caishen / Fushen) with zero front clip!
                    rr_rx = 0.082 if st_id == 7 else 0.096
                    rear_off = np.array([0.0, dy_shift - 0.008 * hs_fit, -0.034 * hs_fit if st_id == 7 else -0.030 * hs_fit], dtype=np.float32) + root_dp
                    rear_pos = h_pos + rot_m @ rear_off
                    rear_m = trs_to_mat4(rear_pos, h_quat, (rr_rx * hs_fit, 0.070 * hs_fit if st_id == 7 else 0.074 * hs_fit, 0.050 * hs_fit if st_id == 7 else 0.054 * hs_fit))
                    prog_depth["u_mvp"].write((vp_m @ rear_m).T.astype(np.float32).tobytes())
                    vao_sphere.render(moderngl.TRIANGLES)

                    # 3) Anatomical Lower-Face / Cheeks / Nose / Jaw Holdout seamlessly overlapping cranium (zero waist pinch!)
                    #    For Persimmon (st_id == 7), pull front Z slightly inward so it never notches the snug front velvet cuff lip!
                    face_z_off = -0.022 if st_id == 7 else 0.006
                    face_rz = 0.056 if st_id == 7 else 0.078
                    face_y_off = -0.106 if st_id == 7 else -0.092
                    face_off = np.array([0.0, dy_shift + face_y_off * hs_fit, face_z_off * hs_fit], dtype=np.float32) + root_dp
                    face_pos = h_pos + rot_m @ face_off
                    face_m = trs_to_mat4(face_pos, h_quat, (0.082 * hs_fit if st_id == 7 else 0.094 * hs_fit, 0.084 * hs_fit, face_rz * hs_fit))
                    prog_depth["u_mvp"].write((vp_m @ face_m).T.astype(np.float32).tobytes())
                    vao_sphere.render(moderngl.TRIANGLES)
            ctx.disable(moderngl.BLEND)

        # === LAYER A (WORLD / SCENE DEPTH): Worn & Flying Hats -> Flying Snowballs & Shatter -> Scene Magic & Star Halo VFX ===
        for hi in range(HAT_COUNT):
            if hi not in hat_skin_cache:
                continue
            hst = int(round(sim_out[OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE + 0]))
            if hst not in (2, 3):  # Scene layer: HAT_FLYING & HAT_WORN only
                continue
            model_m, skin_mats, st_id = hat_skin_cache[hi]
            _mesh_o, vao_s, base_t, rm_t, norm_t = hat_assets[st_id]
            if st_id == 0:
                cid = max(0, min(COLOR_COUNT - 1, int(round(sim_out[OUT_HAT_COLOR_BASE + hi]))))
                color_texs[cid].use(0)
            else:
                base_t.use(0)
            rm_t.use(1)
            norm_t.use(2)
            prog_hat["u_is_worn"].value = 1.0 if hst == 3 else 0.0
            prog_hat["u_cull_hollow"].value = 1.0 if st_id == 0 else 0.0
            prog_hat["u_model"].write(model_m.T.astype(np.float32).tobytes())
            prog_hat["u_bones"].write(skin_mats.tobytes())
            vao_s.render(moderngl.TRIANGLES)

        # Pass 3A: Scene Flying Snowballs & Impact Shatter Clumps/Powder (STRICTLY BEHIND front-row tray, never clipped by face holdout!)
        sdata = snow_vfx.build_scene_vertex_data()
        if len(sdata) > 0:
            raw_s = sdata.tobytes()
            if len(raw_s) > snow_vbo.size:
                snow_vbo.orphan(len(raw_s) * 2)
            snow_vbo.write(raw_s)
            if "u_time" in prog_snow:
                prog_snow["u_time"].value = float(snow_vfx.clock)
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
            msaa_fbo.depth_mask = False
            vao_snow.render(moderngl.TRIANGLES, vertices=len(sdata))
            msaa_fbo.depth_mask = True
            ctx.disable(moderngl.BLEND)
            ctx.enable(moderngl.DEPTH_TEST)

        # Pass 4A: Scene Magic VFX + Custom External VFX Plugin + Custom 3D Golden Starlight Halo VFX!
        vfx_chunks = []
        if vfx_host.builtin_enabled:
            vdata = vfx.build_vertex_data()
            if len(vdata) > 0:
                vfx_chunks.append(vdata)
        ext_vdata = vfx_host.collect_star_verts()
        if ext_vdata is not None and len(ext_vdata) > 0:
            vfx_chunks.append(ext_vdata)
        hdata_scene = build_star_beanie_halo_verts(sim_out, hat_skin_cache, hat_tips, vfx.clock, (2, 3))
        if len(hdata_scene) > 0:
            vfx_chunks.append(hdata_scene)
        vdata_a = vfx_chunks[0] if len(vfx_chunks) == 1 else (np.vstack(vfx_chunks) if vfx_chunks else np.zeros((0, 10), dtype=np.float32))
        if len(vdata_a) > 0:
            raw_v = vdata_a.tobytes()
            if len(raw_v) > star_vbo.size:
                star_vbo.orphan(len(raw_v) * 2)
            star_vbo.write(raw_v)
            prog_star["u_time"].value = float(vfx.clock)
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
            msaa_fbo.depth_mask = False
            vao_star.render(moderngl.TRIANGLES, vertices=len(vdata_a))
            msaa_fbo.depth_mask = True
            ctx.disable(moderngl.BLEND)
            ctx.enable(moderngl.DEPTH_TEST)

        # Pass 4A.5: Particle-Composed Q-Elastic Blessing Typography VFX (subtle halo -> Q-bounce cards -> 240 glossy candy/star particles!)
        blessing_vfx.render_all(msaa_fbo)

        # === LAYER B (FOREGROUND HAND/TRAY UI LAYER): Always IN FRONT OF flying snowballs & distant debris! ===
        for hi in range(HAT_COUNT):
            if hi not in hat_skin_cache:
                continue
            hst = int(round(sim_out[OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE + 0]))
            if hst not in (0, 1):  # Foreground tray layer: HAT_FLOATING & HAT_HELD
                continue
            model_m, skin_mats, st_id = hat_skin_cache[hi]
            _mesh_o, vao_s, base_t, rm_t, norm_t = hat_assets[st_id]
            if st_id == 0:
                cid = max(0, min(COLOR_COUNT - 1, int(round(sim_out[OUT_HAT_COLOR_BASE + hi]))))
                color_texs[cid].use(0)
            else:
                base_t.use(0)
            rm_t.use(1)
            norm_t.use(2)
            prog_hat["u_is_worn"].value = 0.0
            prog_hat["u_cull_hollow"].value = 0.0
            prog_hat["u_model"].write(model_m.T.astype(np.float32).tobytes())
            prog_hat["u_bones"].write(skin_mats.tobytes())
            vao_s.render(moderngl.TRIANGLES)

        # Pass 4B: Custom 3D Golden Starlight Halo VFX for Foreground Tray/Held Star Beanie!
        hdata_tray = build_star_beanie_halo_verts(sim_out, hat_skin_cache, hat_tips, vfx.clock, (0, 1))
        if len(hdata_tray) > 0:
            raw_ht = hdata_tray.tobytes()
            if len(raw_ht) > star_vbo.size:
                star_vbo.orphan(len(raw_ht) * 2)
            star_vbo.write(raw_ht)
            prog_star["u_time"].value = float(vfx.clock)
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
            msaa_fbo.depth_mask = False
            vao_star.render(moderngl.TRIANGLES, vertices=len(hdata_tray))
            msaa_fbo.depth_mask = True
            ctx.disable(moderngl.BLEND)
            ctx.enable(moderngl.DEPTH_TEST)

        # Pass 3B: Foreground Tray Snowball (Slot #4) & Held Snowball (clean pure hand-packed snow, always in front!)
        tdata = snow_vfx.build_tray_vertex_data()
        if len(tdata) > 0:
            raw_t = tdata.tobytes()
            if len(raw_t) > snow_vbo.size:
                snow_vbo.orphan(len(raw_t) * 2)
            snow_vbo.write(raw_t)
            if "u_time" in prog_snow:
                prog_snow["u_time"].value = float(snow_vfx.clock)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
            msaa_fbo.depth_mask = False
            vao_snow.render(moderngl.TRIANGLES, vertices=len(tdata))
            msaa_fbo.depth_mask = True
            ctx.disable(moderngl.BLEND)

        # Resolve MSAA -> RGB texture (zero-allocation pre-allocated readback buffer; skip screen blit in headless!)
        ctx.copy_framebuffer(res_fbo, msaa_fbo)
        if not args.headless:
            ctx.copy_framebuffer(ctx.screen, res_fbo)
        res_fbo.read_into(readback_buf, components=3)
        gpu_ms = (time.perf_counter() - t_g0) * 1000.0
        gpu_ms_ema = gpu_ms_ema * 0.85 + gpu_ms * 0.15

        frame_total_ms = max(0.5, (time.perf_counter() - t_frame0) * 1000.0)
        inst_fps = min(144.0, 1000.0 / frame_total_ms)
        fps_ema = fps_ema * 0.85 + inst_fps * 0.15

        # Flip OpenGL bottom-up framebuffer -> BGR for HUD / Doubao overlay + live recorder
        out_rgb = np.frombuffer(readback_buf, dtype=np.uint8).reshape((H, W, 3))[::-1, :, :]
        out_bgr = cv2.cvtColor(out_rgb, cv2.COLOR_RGB2BGR)

        # Auto-pick top-left vs top-right corner away from upper-frame heads/hats so HUD NEVER covers hats or VFX!
        left_busy = 0
        right_busy = 0
        for st_t in targets_list:
            uv = st_t.get("target_uv")
            if st_t.get("in_frame") and uv is not None and uv[1] < H * 0.48:
                if uv[0] < W * 0.38:
                    left_busy += 1
                elif uv[0] > W * 0.62:
                    right_busy += 1
        hud_dock_right = (left_busy > right_busy)

        if not args.no_hud:
            draw_live_hud(
                out_bgr,
                {
                    "vfx_label": RealTimeDisneyVfx.STYLE_LABELS.get(vfx.style, vfx.style),
                    "fps": fps_ema,
                    "track_ms": track_ms_ema,
                    "sim_ms": sim_ms_ema,
                    "gpu_ms": gpu_ms_ema,
                    "worn": int(round(sim_out[OUT_WORN_COUNT])),
                },
                pinch_px=pinch_px,
                interactive=(not args.autoplay),
                dock_right=hud_dock_right,
            )

        # Optional custom VFX 2D/UI blessing overlay (e.g. hat counts & blessing phrases)
        vfx_host.render_overlay_bgr(out_bgr)

        # Render compact corner Doubao voice / gesture toast pill whenever active (zero overlap on center hats/VFX!)
        show_pill = vfx.clock <= mouse_state["toast_until"]
        if show_pill or gaze_px is not None:
            draw_doubao_toast(
                out_bgr,
                mouse_state["toast_title"] if show_pill else "",
                mouse_state["toast_sub"] if show_pill else "",
                gaze_px=gaze_px,
                gaze_label=gaze_label,
                dock_right=hud_dock_right,
            )

        # Blit final HUD-composited frame to live interactive window if visible
        if not args.headless:
            ctx.screen.use()
            ctx.viewport = (0, 0, W, H)
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.disable(moderngl.BLEND)
            bg_tex.write(cv2.cvtColor(out_bgr, cv2.COLOR_BGR2RGB).tobytes())
            bg_tex.use(0)
            vao_bg.render(moderngl.TRIANGLES)
            glfw.swap_buffers(win)

        if ffmpeg_proc is not None and ffmpeg_proc.stdin is not None:
            ffmpeg_proc.stdin.write(out_bgr.tobytes())

        if frame_idx in sheet_frames and len(sheet_tiles) < 12:
            small = cv2.resize(out_bgr, (480, 270), interpolation=cv2.INTER_AREA)
            sheet_tiles.append(small)

        # In interactive play mode (non-record), pace to real video FPS so playback feels natural
        if not args.record and not is_webcam:
            rem = dt_fixed - (time.perf_counter() - t_frame0)
            if rem > 0.001:
                time.sleep(rem)

        frame_idx += 1

    wall_elapsed = time.perf_counter() - t_wall_start
    real_fps = frame_idx / max(0.001, wall_elapsed)
    print(
        f"[LIVE MR DONE] {frame_idx} frames ({frame_idx / src_fps:.2f}s video) executed & rendered LIVE "
        f"in {wall_elapsed:.2f}s wall-clock ({real_fps:.1f} REAL FPS | "
        f"Track={track_ms_ema:.1f}ms, C++={sim_ms_ema:.2f}ms, GPU={gpu_ms_ema:.1f}ms)"
    )

    if ffmpeg_proc is not None:
        if ffmpeg_proc.stdin:
            ffmpeg_proc.stdin.close()
        ffmpeg_proc.wait()
        print(f"[RECORDED] {record_path} ({record_path.stat().st_size} bytes)")
        if len(sheet_tiles) >= 12:
            rows = [np.hstack(sheet_tiles[r * 4 : (r + 1) * 4]) for r in range(3)]
            sheet = np.vstack(rows)
            sp = record_path.with_name(record_path.stem + "_sheet.png")
            ok_e, buf_e = cv2.imencode(".png", sheet)
            if ok_e:
                buf_e.tofile(str(sp))
                print(f"[SHEET] {sp}")

    cap.release()
    vfx_host.close()
    tracker.close()
    sim.close()
    glfw.terminate()


def main():
    ap = argparse.ArgumentParser(description="XmasSpace Real-Time GPU MR Live Player & Recorder")
    ap.add_argument("--source", default=str(QA_DIR / "clip_coffee.mp4"), help="Video file path or webcam index (0)")
    ap.add_argument("--start", type=float, default=0.6, help="Start offset in seconds")
    ap.add_argument("--duration", type=float, default=10.0, help="Duration in seconds (0 = full video)")
    ap.add_argument("--mode", choices=["coffee", "exit", "showcase", "crowd", "distant", "blessings", "caishen_star"], default="coffee")
    ap.add_argument("--hat-style", default="mix", help="Hat style: mix (all 9), blessings (8 new Tripo hats), or 0..8")
    ap.add_argument("--vfx-style", choices=["fusion", "classic", "helix", "nebula"], default="fusion", help="Magical star VFX style (default: fusion = 1+2 combined)")
    ap.add_argument("--vfx-mode", choices=["builtin", "hybrid", "custom"], default="builtin", help="VFX pipeline mode: builtin, hybrid (builtin+plugin), or custom (plugin only)")
    ap.add_argument("--vfx-plugin", default="", help="Optional path to custom Python VFX/blessing plugin module")
    ap.add_argument("--autoplay", action="store_true", help="Run automated live gameplay")
    ap.add_argument("--record", default="", help="Output MP4 path for real-time live GPU recording")
    ap.add_argument("--headless", action="store_true", help="Run hidden OpenGL window while recording")
    ap.add_argument("--no-hud", action="store_true", help="Hide real-time FPS telemetry pill")
    ap.add_argument("--loop", action="store_true", help="Loop video continuously in interactive mode")
    args = ap.parse_args()
    run_live_mr(args)


if __name__ == "__main__":
    main()
