"""
AI + Blender 5.2.2 LTS: Painterly Winter Ink-Wash -> Full Color Beat-Synced 3D Animation (v2 Visual Polish)
Five Viral Pillars:
  1. Code-driven frame-exact timeline (reads beats.json)
  2. True 3D Winter Valley: dramatic layered ink-painting snow peaks + misty valley depth + reflective frozen glacial lake
     with natural hairline ice cracks + lone curved winter boat & glowing lantern + cozy timber cabin (facing lake with
     mullioned glowing windows, porch lantern & rising chimney smoke) + organic irregular snow-dusted pines + 3,000+ non-wrapping
     3D fluttering snowflakes + shimmering emerald-cyan aurora ribbons across the starry sky!
  3. Custom Procedural Shader: Radial Ink-Brush Color Bloom from Boat & Cabin origins + Algorithmic Brushstrokes via ShaderToRGB
     + Xuan-Paper Ink-Wash Opening (high-contrast white snow & sumi-ink ridges)
  4. Music-synced beat map (beats.json drives shockwaves, camera acceleration, lantern/cabin surge & blizzard gusts)
  5. Real Multi-Step Motion Blur (8 sub-frames per frame) + Bloom Glare + Depth of Field
"""
import json
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, noise

PROJECT_DIR = r"D:\WXQ77\Blender_Winter_Ink"
BEATS_PATH = os.path.join(PROJECT_DIR, "audio", "beats.json")
BLEND_OUT = os.path.join(PROJECT_DIR, "winter_ink_scene.blend")
PREVIEW_DIR = os.path.join(PROJECT_DIR, "previews")
VIDEO_OUT = os.path.join(PROJECT_DIR, "output", "winter_ink_1080p.mp4")

os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(os.path.dirname(VIDEO_OUT), exist_ok=True)

with open(BEATS_PATH, "r", encoding="utf-8") as f:
    BEATS = json.load(f)

FPS = int(BEATS.get("fps", 30))
TOTAL_FRAMES = int(BEATS.get("total_frames", 450))
FRAME_ENERGY = BEATS.get("frame_energy", [0.0] * TOTAL_FRAMES)
AUDIO_PATH = BEATS.get("audio_path", os.path.join(PROJECT_DIR, "audio", "winter_theme.wav"))

def get_event_frame(label, default_f):
    for ev in BEATS.get("events", []):
        if ev.get("label") == label:
            return int(ev["frame"])
    return default_f

F_WAVE1 = get_event_frame("wave1_boat_bloom", 90)      # 3.0s: Boat lantern ink bloom
F_WAVE2 = get_event_frame("wave2_cabin_warmth", 150)   # 5.0s: Cabin warm amber wave
F_WHIP  = get_event_frame("forest_whip_hit", 210)      # 7.0s: Pine forest whip
F_WAVE3 = get_event_frame("wave3_aurora_climax", 285)  # 9.5s: Aurora + blizzard climax

BOAT_ORIGIN = Vector((0.0, 0.8, 1.35))
CABIN_ORIGIN = Vector((12.5, 9.5, 2.6))

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def set_smooth(obj):
    if obj.type == "MESH" and obj.data:
        mesh = obj.data
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()

def mix_color(nt, fac_sock_or_val, a_sock_or_val, b_sock_or_val, blend_type="MIX", clamp_factor=True):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend_type
    n.clamp_factor = clamp_factor
    if isinstance(fac_sock_or_val, (int, float)):
        n.inputs[0].default_value = float(fac_sock_or_val)
    else:
        nt.links.new(fac_sock_or_val, n.inputs[0])
    if isinstance(a_sock_or_val, (tuple, list)):
        n.inputs[6].default_value = tuple(a_sock_or_val)
    else:
        nt.links.new(a_sock_or_val, n.inputs[6])
    if isinstance(b_sock_or_val, (tuple, list)):
        n.inputs[7].default_value = tuple(b_sock_or_val)
    else:
        nt.links.new(b_sock_or_val, n.inputs[7])
    return n.outputs[2], n

def mix_vector(nt, fac_val, a_sock, b_sock):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "VECTOR"
    n.inputs[0].default_value = float(fac_val)
    nt.links.new(a_sock, n.inputs[4])
    nt.links.new(b_sock, n.inputs[5])
    return n.outputs[1], n

def math_node(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs[0], n

def vec_math(nt, op, a, b=None, scale=None):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    if isinstance(a, (tuple, list)):
        n.inputs[0].default_value = tuple(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (tuple, list)):
            n.inputs[1].default_value = tuple(b)
        else:
            nt.links.new(b, n.inputs[1])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs[3].default_value = float(scale)
        else:
            nt.links.new(scale, n.inputs[3])
    out_idx = 1 if op in ("DISTANCE", "DOT_PRODUCT", "LENGTH") else 0
    return n.outputs[out_idx], n

def map_range(nt, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, interp="SMOOTHSTEP"):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    n.interpolation_type = interp
    if isinstance(val, (int, float)):
        n.inputs[0].default_value = float(val)
    else:
        nt.links.new(val, n.inputs[0])
    n.inputs[1].default_value = float(fmin)
    n.inputs[2].default_value = float(fmax)
    n.inputs[3].default_value = float(tmin)
    n.inputs[4].default_value = float(tmax)
    return n.outputs[0], n

def key_value_curve(node_out, keyframes, interp="BEZIER"):
    for frame, val in keyframes:
        node_out.default_value = float(val)
        node_out.keyframe_insert(data_path="default_value", frame=frame)

# ---------------------------------------------------------------------------
# Sculpted Alpine / Ink-Painting Valley Terrain Function
# ---------------------------------------------------------------------------
def terrain_height(x, y):
    # Organic wandering shoreline shape for the glacial lake (centered around (0, 2))
    ang = math.atan2(y - 2.0, x)
    shore_jitter = 2.4 * math.sin(ang * 3.0 + 0.5) + 1.4 * math.cos(ang * 5.0 - 0.8)
    lake_r = math.hypot(x * 0.92, (y - 2.0) * 0.82) + shore_jitter

    if lake_r < 14.5:
        basin = -1.4 * (1.0 - (lake_r / 14.5) ** 2)
    else:
        t_shore = min(1.0, (lake_r - 14.5) / 16.0)
        basin = 2.0 * (t_shore ** 1.45)

    # Gentle cabin terrace at (12.5, 9.5)
    d_cabin = math.hypot(x - 12.5, y - 9.5)
    cabin_flat = math.exp(-(d_cabin / 5.2) ** 2)

    # Sculpted Alpine / Shan-Shui skyline peaks (peaking 24..36m at y=60..95m, leaving upper 45% sky OPEN for Aurora!)
    p1 = Vector((x * 0.042 + 2.7, y * 0.042 - 1.4, 0.6))
    p2 = Vector((x * 0.11  - 4.9, y * 0.11  + 3.1, 1.5))
    n1 = 1.0 - abs(noise.noise(p1))
    n2 = 1.0 - abs(noise.noise(p2))
    facet = 0.62 + 0.48 * (n1 ** 1.35) + 0.18 * (n2 ** 1.4)

    # Crisp layered mountain ranges (left, center-far, right, flanking)
    peaks = (
        28.0 * math.exp(-(((x + 42.0) / 22.0) ** 2 + ((y - 62.0) / 18.0) ** 2))
        + 34.0 * math.exp(-(((x + 14.0) / 20.0) ** 2 + ((y - 84.0) / 18.0) ** 2))
        + 31.0 * math.exp(-(((x - 24.0) / 22.0) ** 2 + ((y - 78.0) / 19.0) ** 2))
        + 27.0 * math.exp(-(((x - 54.0) / 21.0) ** 2 + ((y - 58.0) / 18.0) ** 2))
        + 24.0 * math.exp(-(((x + 68.0) / 22.0) ** 2 + ((y - 40.0) / 22.0) ** 2))
        + 22.0 * math.exp(-(((x - 70.0) / 22.0) ** 2 + ((y - 36.0) / 22.0) ** 2))
    ) * facet

    # Rolling snowy foothills behind the pines (gentle 2..8m rise around y=25..55)
    hill_env = math.exp(-((y - 38.0) / 26.0) ** 2) * min(1.0, max(0.0, (lake_r - 15.0) / 12.0))
    foothills = hill_env * (3.5 + 4.5 * (n1 ** 1.2) + 1.8 * n2)

    h = basin + foothills + peaks
    h = h * (1.0 - cabin_flat * 0.86) + 1.15 * (cabin_flat * 0.86)
    return h

# ---------------------------------------------------------------------------
# Master Global Radial Bloom Controller Node Group
# ---------------------------------------------------------------------------
def create_bloom_controller_group():
    ng = bpy.data.node_groups.new("WinterBloomController", "ShaderNodeTree")
    ng.interface.new_socket(name="ColorMask", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="WaveGlow", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="WarmMask", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="BrushTex", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="EdgeInk", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="PaperGrain", in_out="OUTPUT", socket_type="NodeSocketFloat")

    out_n = ng.nodes.new("NodeGroupOutput")
    geom = ng.nodes.new("ShaderNodeNewGeometry")

    # Wave 1: Boat Lantern Ink-Bloom Shockwave (Frame 90)
    v_w1 = ng.nodes.new("ShaderNodeValue")
    v_w1.label = "Wave1Radius"
    key_value_curve(v_w1.outputs[0], [
        (1, 0.0),
        (42, 0.0),
        (45, 2.4),
        (58, 1.4),
        (F_WAVE1 - 2, 1.8),
        (F_WAVE1, 4.8),
        (F_WAVE1 + 22, 26.0),
        (F_WAVE1 + 58, 62.0),
        (F_WAVE3, 115.0),
        (TOTAL_FRAMES, 190.0),
    ])

    # Wave 2: Cabin Warm Amber Wave (Frame 150)
    v_w2 = ng.nodes.new("ShaderNodeValue")
    v_w2.label = "Wave2CabinRadius"
    key_value_curve(v_w2.outputs[0], [
        (1, 0.0),
        (F_WAVE2 - 2, 0.0),
        (F_WAVE2, 4.2),
        (F_WAVE2 + 28, 30.0),
        (F_WAVE3, 72.0),
        (TOTAL_FRAMES, 130.0),
    ])

    # Wave 3: Aurora Climax Sweep across towering peaks (Frame 285)
    v_w3 = ng.nodes.new("ShaderNodeValue")
    v_w3.label = "Wave3ClimaxRadius"
    key_value_curve(v_w3.outputs[0], [
        (1, 0.0),
        (F_WAVE3 - 2, 0.0),
        (F_WAVE3, 8.0),
        (F_WAVE3 + 35, 95.0),
        (TOTAL_FRAMES, 195.0),
    ])

    # Organic ink-bleed distortion on wave fronts
    n_distort = ng.nodes.new("ShaderNodeTexNoise")
    n_distort.inputs["Scale"].default_value = 0.20
    n_distort.inputs["Detail"].default_value = 6.0
    n_distort.inputs["Roughness"].default_value = 0.68
    n_distort.inputs["Distortion"].default_value = 0.95
    ng.links.new(geom.outputs["Position"], n_distort.inputs["Vector"])

    distort_c, _ = map_range(ng, n_distort.outputs["Fac"], 0.2, 0.8, -4.2, 4.2, clamp=False, interp="LINEAR")

    # Wave 1
    d1_raw, _ = vec_math(ng, "DISTANCE", geom.outputs["Position"], tuple(BOAT_ORIGIN))
    d1, _ = math_node(ng, "ADD", d1_raw, distort_c)
    diff1, _ = math_node(ng, "SUBTRACT", v_w1.outputs[0], d1)
    mask1, _ = map_range(ng, diff1, -1.8, 3.0, 0.0, 1.0, clamp=True)
    abs1, _ = math_node(ng, "ABSOLUTE", diff1)
    ring1_raw, _ = map_range(ng, abs1, 0.0, 2.4, 1.0, 0.0, clamp=True)
    w1_act, _ = map_range(ng, v_w1.outputs[0], 2.0, 4.2, 0.0, 1.0, clamp=True)
    ring1, _ = math_node(ng, "MULTIPLY", ring1_raw, w1_act)

    # Wave 2
    d2_raw, _ = vec_math(ng, "DISTANCE", geom.outputs["Position"], tuple(CABIN_ORIGIN))
    d2, _ = math_node(ng, "ADD", d2_raw, distort_c)
    diff2, _ = math_node(ng, "SUBTRACT", v_w2.outputs[0], d2)
    mask2, _ = map_range(ng, diff2, -1.6, 3.2, 0.0, 1.0, clamp=True)
    abs2, _ = math_node(ng, "ABSOLUTE", diff2)
    ring2_raw, _ = map_range(ng, abs2, 0.0, 2.8, 1.0, 0.0, clamp=True)
    w2_act, _ = map_range(ng, v_w2.outputs[0], 0.5, 3.8, 0.0, 1.0, clamp=True)
    ring2, _ = math_node(ng, "MULTIPLY", ring2_raw, w2_act)

    # Wave 3
    diff3, _ = math_node(ng, "SUBTRACT", v_w3.outputs[0], d1)
    abs3, _ = math_node(ng, "ABSOLUTE", diff3)
    ring3_raw, _ = map_range(ng, abs3, 0.0, 4.2, 1.0, 0.0, clamp=True)
    w3_act, _ = map_range(ng, v_w3.outputs[0], 0.5, 6.0, 0.0, 1.0, clamp=True)
    ring3, _ = math_node(ng, "MULTIPLY", ring3_raw, w3_act)

    color_mask, _ = math_node(ng, "MAXIMUM", mask1, mask2, clamp=True)
    glow_12, _ = math_node(ng, "MAXIMUM", ring1, ring2, clamp=True)
    wave_glow, _ = math_node(ng, "MAXIMUM", glow_12, ring3, clamp=True)

    # Algorithmic impasto brushstroke texture
    mapping = ng.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 0.42, 2.4)
    mapping.inputs["Rotation"].default_value = (0.32, 0.25, 0.55)
    ng.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    n_brush = ng.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = 2.1
    n_brush.inputs["Detail"].default_value = 8.0
    n_brush.inputs["Roughness"].default_value = 0.72
    n_brush.inputs["Distortion"].default_value = 1.45
    ng.links.new(mapping.outputs["Vector"], n_brush.inputs["Vector"])

    n_paper = ng.nodes.new("ShaderNodeTexNoise")
    n_paper.inputs["Scale"].default_value = 16.0
    n_paper.inputs["Detail"].default_value = 10.0
    n_paper.inputs["Roughness"].default_value = 0.82
    ng.links.new(geom.outputs["Position"], n_paper.inputs["Vector"])

    lw = ng.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    edge_ink, _ = map_range(ng, lw.outputs["Facing"], 0.44, 0.80, 0.0, 1.0, clamp=True)

    ng.links.new(color_mask, out_n.inputs["ColorMask"])
    ng.links.new(wave_glow, out_n.inputs["WaveGlow"])
    ng.links.new(mask2, out_n.inputs["WarmMask"])
    ng.links.new(n_brush.outputs["Fac"], out_n.inputs["BrushTex"])
    ng.links.new(edge_ink, out_n.inputs["EdgeInk"])
    ng.links.new(n_paper.outputs["Fac"], out_n.inputs["PaperGrain"])
    return ng

# ---------------------------------------------------------------------------
# Painterly Ink-Wash -> Full Color Material Builder
# ---------------------------------------------------------------------------
def build_painterly_material(
    name,
    ctrl_group,
    lit_color,
    mid_color,
    shadow_color,
    ink_paper=(0.94, 0.93, 0.89, 1.0),
    ink_mid=(0.48, 0.50, 0.54, 1.0),
    ink_dark=(0.05, 0.06, 0.09, 1.0),
    wave_glow_color=(0.30, 0.88, 1.0, 1.0),
    warm_tint=(1.0, 0.62, 0.25, 1.0),
    roughness=0.72,
    ink_edge_strength=0.80,
    brush_strength=0.22,
    warm_tint_amount=0.24,
    mode="STANDARD",  # "TERRAIN_SLOPE" | "PINE_SNOW" | "STANDARD"
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Capture real 3D directional & point lighting via ShaderToRGB
    diff_bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff_bsdf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff_bsdf.inputs["Roughness"].default_value = roughness

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff_bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])

    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2rgb.outputs["Color"], rgb2bw.inputs["Color"])

    brush_offset, _ = map_range(nt, ctrl.outputs["BrushTex"], 0.2, 0.8, -brush_strength, brush_strength, clamp=False, interp="LINEAR")
    lit_lum, _ = math_node(nt, "ADD", rgb2bw.outputs["Val"], brush_offset, clamp=True)

    # Full-Color Painterly Ramp
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.interpolation = "B_SPLINE"
    ramp_col.color_ramp.elements[0].position = 0.06
    ramp_col.color_ramp.elements[0].color = shadow_color
    ramp_col.color_ramp.elements[1].position = 0.70
    ramp_col.color_ramp.elements[1].color = lit_color
    em_c = ramp_col.color_ramp.elements.new(0.35)
    em_c.color = mid_color
    nt.links.new(lit_lum, ramp_col.inputs["Fac"])
    painted_col = ramp_col.outputs["Color"]

    # Monochrome Xuan-Paper Ink-Wash Ramp (crisp white paper snow + deep charcoal sumi-ink!)
    ramp_ink = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ink.color_ramp.elements[0].position = 0.05
    ramp_ink.color_ramp.elements[0].color = ink_dark
    ramp_ink.color_ramp.elements[1].position = 0.50
    ramp_ink.color_ramp.elements[1].color = ink_paper
    ei = ramp_ink.color_ramp.elements.new(0.24)
    ei.color = ink_mid
    nt.links.new(lit_lum, ramp_ink.inputs["Fac"])
    ink_base = ramp_ink.outputs["Color"]

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    if mode == "TERRAIN_SLOPE":
        # Steep alpine cliffs -> deep Sumi-ink in mono & ultramarine slate rock in color; gentle slopes -> thick snow!
        slope_noisy, _ = math_node(nt, "ADD", sep_n.outputs["Z"], brush_offset, clamp=True)
        snow_mask, _ = map_range(nt, slope_noisy, 0.62, 0.82, 0.0, 1.0, clamp=True)

        # Colored slate cliff
        rock_col_r = nt.nodes.new("ShaderNodeValToRGB")
        rock_col_r.color_ramp.elements[0].position = 0.08
        rock_col_r.color_ramp.elements[0].color = (0.03, 0.07, 0.17, 1.0)
        rock_col_r.color_ramp.elements[1].position = 0.72
        rock_col_r.color_ramp.elements[1].color = (0.14, 0.25, 0.44, 1.0)
        nt.links.new(lit_lum, rock_col_r.inputs["Fac"])
        painted_col, _ = mix_color(nt, snow_mask, rock_col_r.outputs["Color"], painted_col)

        # Ink-wash dark cliff ridges (gives unmistakable Chinese Shan-Shui snow-mountain strokes!)
        rock_ink_r = nt.nodes.new("ShaderNodeValToRGB")
        rock_ink_r.color_ramp.elements[0].position = 0.08
        rock_ink_r.color_ramp.elements[0].color = (0.04, 0.05, 0.07, 1.0)
        rock_ink_r.color_ramp.elements[1].position = 0.68
        rock_ink_r.color_ramp.elements[1].color = (0.34, 0.36, 0.40, 1.0)
        nt.links.new(lit_lum, rock_ink_r.inputs["Fac"])
        ink_base, _ = mix_color(nt, snow_mask, rock_ink_r.outputs["Color"], ink_base)

    elif mode == "PINE_SNOW":
        # Organic procedural snow dusting on top surfaces of irregular pine boughs (NOT rigid stripes!)
        n_dust = nt.nodes.new("ShaderNodeTexNoise")
        n_dust.inputs["Scale"].default_value = 1.65
        n_dust.inputs["Detail"].default_value = 6.0
        n_dust.inputs["Roughness"].default_value = 0.7
        nt.links.new(geom.outputs["Position"], n_dust.inputs["Vector"])
        dust_off, _ = map_range(nt, n_dust.outputs["Fac"], 0.2, 0.8, -0.32, 0.32, clamp=False, interp="LINEAR")
        top_noisy, _ = math_node(nt, "ADD", sep_n.outputs["Z"], dust_off, clamp=True)
        pine_snow_m, _ = map_range(nt, top_noisy, 0.28, 0.56, 0.0, 1.0, clamp=True)

        # Colored snow dusting
        snow_c, _ = mix_color(nt, lit_lum, (0.38, 0.56, 0.78, 1.0), (0.94, 0.97, 1.0, 1.0))
        painted_col, _ = mix_color(nt, pine_snow_m, painted_col, snow_c)

        # Ink-wash snow dusting (deep charcoal pine boughs topped with bright Xuan-paper white snow!)
        ink_base, _ = mix_color(nt, pine_snow_m, ink_base, (0.92, 0.91, 0.87, 1.0))

    # Warm cabin tint + real colored light response (lantern & cabin windows cast warm glow on snow & pines!)
    warm_fac, _ = math_node(nt, "MULTIPLY", ctrl.outputs["WarmMask"], warm_tint_amount)
    painted_warm, _ = mix_color(nt, warm_fac, painted_col, warm_tint, blend_type="SOFT_LIGHT")
    light_boost, _ = mix_color(nt, 0.38, painted_warm, s2rgb.outputs["Color"], blend_type="ADD")

    # Paper fiber & ink edge contour in monochrome state
    paper_dark = (ink_paper[0] * 0.91, ink_paper[1] * 0.90, ink_paper[2] * 0.86, 1.0)
    ink_textured, _ = mix_color(nt, ctrl.outputs["PaperGrain"], paper_dark, ink_base)
    edge_fac, _ = math_node(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], ink_edge_strength)
    ink_final, _ = mix_color(nt, edge_fac, ink_textured, ink_dark)

    # Radial Ink -> Painted Color Transition!
    final_base, _ = mix_color(nt, ctrl.outputs["ColorMask"], ink_final, light_boost)
    subtle_out, _ = math_node(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], 0.16)
    final_outlined, _ = mix_color(nt, subtle_out, final_base, (0.03, 0.06, 0.13, 1.0))

    # Glowing painterly wavefront band
    glow_mix, _ = mix_color(nt, ctrl.outputs["WarmMask"], wave_glow_color, (1.0, 0.74, 0.28, 1.0))
    glow_s, _ = math_node(nt, "MULTIPLY", ctrl.outputs["WaveGlow"], 3.4)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(final_outlined, em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0

    em_w = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(glow_mix, em_w.inputs["Color"])
    nt.links.new(glow_s, em_w.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em.outputs["Emission"], add_sh.inputs[0])
    nt.links.new(em_w.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

def build_frozen_lake_material(ctrl_group):
    """Natural reflective frozen glacial lake with organic hairline frost fissures & snowy shore blend!"""
    mat = bpy.data.materials.new("Mat_FrozenLake")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Heavily warp Voronoi coordinates with noise so ice cracks look organic & natural (NOT regular hexagons!)
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 0.35
    n_warp.inputs["Detail"].default_value = 6.0
    n_warp.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

    warped_pos, _ = mix_vector(nt, 0.28, geom.outputs["Position"], n_warp.outputs["Color"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.28
    nt.links.new(warped_pos, vor.inputs["Vector"])
    # Ultra-fine natural hairline cracks!
    cracks_thin, _ = map_range(nt, vor.outputs["Distance"], 0.0, 0.011, 1.0, 0.0, clamp=True)

    # Frost drift patches on ice surface
    n_frost = nt.nodes.new("ShaderNodeTexNoise")
    n_frost.inputs["Scale"].default_value = 0.16
    n_frost.inputs["Detail"].default_value = 8.0
    n_frost.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_frost.inputs["Vector"])
    frost_mask, _ = map_range(nt, n_frost.outputs["Fac"], 0.48, 0.76, 0.0, 1.0, clamp=True)

    # Mask cracks so they appear naturally in patches, not uniform everywhere
    cracks_nat, _ = math_node(nt, "MULTIPLY", cracks_thin, 0.65)

    # Monochrome ink mirror (soft silver-grey glacial sheen, NOT pitch black!) vs Deep Glacial Blue-Teal ice!
    ink_water, _ = mix_color(nt, frost_mask, (0.52, 0.56, 0.60, 1.0), (0.86, 0.87, 0.86, 1.0))
    ink_ice, _ = mix_color(nt, cracks_nat, ink_water, (0.28, 0.30, 0.34, 1.0))

    color_water, _ = mix_color(nt, frost_mask, (0.04, 0.16, 0.32, 1.0), (0.42, 0.62, 0.80, 1.0))
    color_ice, _ = mix_color(nt, cracks_nat, color_water, (0.68, 0.92, 1.0, 1.0))
    base_col, _ = mix_color(nt, ctrl.outputs["ColorMask"], ink_ice, color_ice)

    # Glossy ice where clear, frosty matte where snow drifted!
    rough_val, _ = map_range(nt, frost_mask, 0.0, 1.0, 0.04, 0.42, clamp=True)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(rough_val, bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.31
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.90
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    # Subtle glowing frost veins + vibrant radial shockwave ring on the ice!
    crack_glow, _ = math_node(nt, "MULTIPLY", cracks_nat, ctrl.outputs["ColorMask"])
    crack_glow_s, _ = math_node(nt, "MULTIPLY", crack_glow, 0.35)
    wave_s, _ = math_node(nt, "MULTIPLY", ctrl.outputs["WaveGlow"], 4.8)
    tot_em, _ = math_node(nt, "ADD", crack_glow_s, wave_s)

    glow_col, _ = mix_color(nt, ctrl.outputs["WarmMask"], (0.35, 0.88, 1.0, 1.0), (1.0, 0.75, 0.35, 1.0))
    nt.links.new(glow_col, bsdf.inputs["Emission Color"])
    nt.links.new(tot_em, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def build_emissive_material(name, color, keyframes):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    v = nt.nodes.new("ShaderNodeValue")
    key_value_curve(v.outputs[0], keyframes)
    nt.links.new(v.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat

def build_aurora_material():
    """Lush undulating emerald-cyan-violet northern lights ribbons above the snow peaks!"""
    mat = bpy.data.materials.new("Mat_Aurora")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["UV"], sep.inputs["Vector"])

    # Soft bottom & top vertical envelope
    v_low, _ = map_range(nt, sep.outputs["Y"], 0.0, 0.16, 0.0, 1.0, clamp=True)
    v_high, _ = map_range(nt, sep.outputs["Y"], 0.22, 0.96, 1.0, 0.0, clamp=True)
    v_fade, _ = math_node(nt, "MULTIPLY", v_low, v_high)

    h_l, _ = map_range(nt, sep.outputs["X"], 0.0, 0.14, 0.0, 1.0, clamp=True)
    h_r, _ = map_range(nt, sep.outputs["X"], 0.86, 1.0, 1.0, 0.0, clamp=True)
    h_fade, _ = math_node(nt, "MULTIPLY", h_l, h_r)

    v_time = nt.nodes.new("ShaderNodeValue")
    key_value_curve(v_time.outputs[0], [(1, 0.0), (TOTAL_FRAMES, 2.8)], interp="LINEAR")

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    x_sc, _ = math_node(nt, "MULTIPLY", sep.outputs["X"], 9.0)
    x_sh, _ = math_node(nt, "ADD", x_sc, v_time.outputs[0])
    nt.links.new(x_sh, comb.inputs["X"])
    y_sc, _ = math_node(nt, "MULTIPLY", sep.outputs["Y"], 0.55)
    nt.links.new(y_sc, comb.inputs["Y"])

    n_curt = nt.nodes.new("ShaderNodeTexNoise")
    n_curt.inputs["Scale"].default_value = 2.6
    n_curt.inputs["Detail"].default_value = 5.0
    n_curt.inputs["Distortion"].default_value = 0.55
    nt.links.new(comb.outputs["Vector"], n_curt.inputs["Vector"])

    streaks, _ = map_range(nt, n_curt.outputs["Fac"], 0.26, 0.76, 0.0, 1.0, clamp=True)
    a0, _ = math_node(nt, "MULTIPLY", v_fade, h_fade)
    a1, _ = math_node(nt, "MULTIPLY", a0, streaks)

    # Ignites at Frame 285 Climax (plus subtle hint building from 265)
    v_vis = nt.nodes.new("ShaderNodeValue")
    key_value_curve(v_vis.outputs[0], [
        (1, 0.0),
        (F_WAVE3 - 15, 0.0),
        (F_WAVE3 + 5, 0.92),
        (F_WAVE3 + 35, 1.0),
        (TOTAL_FRAMES, 0.90),
    ])
    final_a, _ = math_node(nt, "MULTIPLY", a1, v_vis.outputs[0], clamp=True)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = (0.10, 1.0, 0.66, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.42, 0.24, 1.0, 1.0)
    em_m = ramp.color_ramp.elements.new(0.42)
    em_m.color = (0.06, 0.78, 1.0, 1.0)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 6.5

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(final_a, mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat

# ---------------------------------------------------------------------------
# 3D Geometry Builders
# ---------------------------------------------------------------------------
def build_terrain(col, mat_terrain):
    mesh = bpy.data.meshes.new("WinterValleyMesh")
    obj = bpy.data.objects.new("WinterValley", mesh)
    link_obj(obj, col)

    bm = bmesh.new()
    grid_n = 170
    size = 240.0
    half = size * 0.5
    verts = []
    for iy in range(grid_n + 1):
        row = []
        y = -half + (iy / grid_n) * size + 18.0  # shift north for expansive mountain range!
        for ix in range(grid_n + 1):
            x = -half + (ix / grid_n) * size
            z = terrain_height(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(grid_n):
        for ix in range(grid_n):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))

    bm.to_mesh(mesh)
    bm.free()
    set_smooth(obj)
    obj.data.materials.append(mat_terrain)
    return obj

def build_frozen_lake(col, mat_lake):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=56, y_subdivisions=56, size=56.0, location=(0.0, 2.0, 0.0))
    lake = bpy.context.active_object
    lake.name = "FrozenLake"
    link_obj(lake, col)
    set_smooth(lake)
    lake.data.materials.append(mat_lake)
    return lake

def build_hero_boat(col, mat_wood, mat_snow, mat_lantern):
    parent = bpy.data.objects.new("HeroBoat_Root", None)
    parent.location = (0.0, 0.5, 0.05)
    link_obj(parent, col)

    mesh = bpy.data.meshes.new("BoatHullMesh")
    hull = bpy.data.objects.new("BoatHull", mesh)
    link_obj(hull, col)
    hull.parent = parent

    bm = bmesh.new()
    sections = 18
    length = 4.8
    rings = []
    for i in range(sections + 1):
        u = i / sections
        y = (u - 0.5) * length
        wp = math.sin(u * math.pi) ** 0.70
        w = 0.90 * wp + 0.04
        rocker = 0.48 * ((u - 0.48) * 2.0) ** 2
        depth = 0.44 * (0.45 + 0.55 * wp)
        pts = [
            (-w, y, rocker + depth),
            (-w * 0.78, y, rocker + depth * 0.25),
            (-w * 0.42, y, rocker),
            (w * 0.42, y, rocker),
            (w * 0.78, y, rocker + depth * 0.25),
            (w, y, rocker + depth),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for i in range(sections):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(len(r0) - 1):
            bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
    bm.to_mesh(mesh)
    bm.free()
    hull.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.08
    set_smooth(hull)
    hull.data.materials.append(mat_wood)

    # Arched wooden bamboo canopy topped with snow
    bm_c = bmesh.new()
    c_mesh = bpy.data.meshes.new("BoatCanopyMesh")
    canopy = bpy.data.objects.new("BoatCanopy", c_mesh)
    link_obj(canopy, col)
    canopy.parent = parent
    c_rings = []
    for iy in range(9):
        y = -1.15 + (iy / 8.0) * 1.95
        ring = []
        for ia in range(11):
            ang = math.pi * (ia / 10.0)
            x = -0.82 * math.cos(ang)
            z = 0.42 + 0.80 * math.sin(ang)
            ring.append(bm_c.verts.new((x, y, z)))
        c_rings.append(ring)
    for iy in range(8):
        for ia in range(10):
            bm_c.faces.new((c_rings[iy][ia], c_rings[iy + 1][ia], c_rings[iy + 1][ia + 1], c_rings[iy][ia + 1]))
    bm_c.to_mesh(c_mesh)
    bm_c.free()
    canopy.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.07
    set_smooth(canopy)
    canopy.data.materials.append(mat_snow)

    # Curved bow lantern pole
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.032, depth=1.65, location=(0.0, 1.65, 0.96))
    pole = bpy.context.active_object
    pole.rotation_euler = (0.36, 0.0, 0.0)
    pole.name = "LanternPole"
    link_obj(pole, col)
    pole.parent = parent
    pole.data.materials.append(mat_wood)

    # Glowing paper lantern (Wave 1 origin!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.23, location=(0.0, 1.98, 1.38))
    lantern = bpy.context.active_object
    lantern.scale = (0.86, 0.86, 1.25)
    lantern.name = "BoatLantern"
    link_obj(lantern, col)
    lantern.parent = parent
    set_smooth(lantern)
    lantern.data.materials.append(mat_lantern)

    lt_data = bpy.data.lights.new("LanternLight", type="POINT")
    lt_data.color = (1.0, 0.65, 0.24)
    lt_data.shadow_soft_size = 0.45
    lt_obj = bpy.data.objects.new("LanternLight", lt_data)
    lt_obj.location = (0.0, 1.98, 1.38)
    link_obj(lt_obj, col)
    lt_obj.parent = parent
    for f, pwr in [(1, 90), (45, 240), (60, 120), (F_WAVE1 - 2, 140), (F_WAVE1, 1600), (F_WAVE1 + 25, 720), (F_WAVE3, 1050), (TOTAL_FRAMES, 780)]:
        lt_data.energy = pwr
        lt_data.keyframe_insert(data_path="energy", frame=f)

    for f in range(1, TOTAL_FRAMES + 1, 15):
        t_sec = f / FPS
        parent.rotation_euler = (
            math.sin(t_sec * 1.1) * 0.016,
            math.cos(t_sec * 0.85) * 0.020,
            0.55 + math.sin(t_sec * 0.4) * 0.02,
        )
        parent.keyframe_insert(data_path="rotation_euler", frame=f)
    return parent

def build_snow_cabin_and_pier(col, mat_wood, mat_snow, mat_window, mat_stone, mat_lantern):
    """Cozy detailed snow cabin facing the lake & pier, with glowing mullioned windows, porch & rising chimney smoke!"""
    cx, cy = 12.5, 9.5
    cz = terrain_height(cx, cy) - 0.15
    root = bpy.data.objects.new("SnowCabin_Root", None)
    root.location = (cx, cy, cz)
    # Local +Y is cabin front! Point +Y directly toward boat/lake (-12.5, -9.0) -> atan2(-9,-12.5) - pi/2 = -2.51 - 1.57 = +2.20 rad!
    facing_vec = Vector((0.0 - cx, 0.5 - cy, 0.0)).normalized()
    yaw = math.atan2(facing_vec.y, facing_vec.x) - math.pi * 0.5
    root.rotation_euler = (0.0, 0.0, yaw)
    link_obj(root, col)

    # Timber cabin body
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 1.45))
    body = bpy.context.active_object
    body.scale = (4.8, 3.8, 2.9)
    body.name = "CabinBody"
    link_obj(body, col)
    body.parent = root
    body.data.materials.append(mat_wood)

    # Corner vertical timber beams + horizontal trim for architectural charm
    for bx in (-2.42, 2.42):
        for by in (-1.92, 1.92):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, 1.45))
            beam = bpy.context.active_object
            beam.scale = (0.22, 0.22, 2.95)
            beam.name = f"CabinBeam_{bx}_{by}"
            link_obj(beam, col)
            beam.parent = root
            beam.data.materials.append(mat_stone)

    # Pitched snow-blanket roof with wide overhang
    bm = bmesh.new()
    rmesh = bpy.data.meshes.new("CabinRoofMesh")
    roof = bpy.data.objects.new("CabinRoof", rmesh)
    link_obj(roof, col)
    roof.parent = root
    w, l, z0, z1 = 3.15, 2.65, 2.72, 4.85
    v = [
        bm.verts.new((-w, -l, z0)), bm.verts.new((w, -l, z0)), bm.verts.new((0, -l, z1)),
        bm.verts.new((-w,  l, z0)), bm.verts.new((w,  l, z0)), bm.verts.new((0,  l, z1)),
    ]
    bm.faces.new((v[0], v[2], v[5], v[3]))
    bm.faces.new((v[2], v[1], v[4], v[5]))
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[4], v[3], v[5]))
    bm.to_mesh(rmesh)
    bm.free()
    roof.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.30
    roof.modifiers.new("Bevel", "BEVEL").width = 0.12
    set_smooth(roof)
    roof.data.materials.append(mat_snow)

    # Stone chimney
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.4, -0.5, 4.15))
    chim = bpy.context.active_object
    chim.scale = (0.78, 0.78, 2.3)
    chim.name = "CabinChimney"
    link_obj(chim, col)
    chim.parent = root
    chim.data.materials.append(mat_stone)

    # Glowing front windows (facing +Y toward lake & camera!) + gable attic window + wooden mullions!
    def add_window_with_mullions(wname, loc, sx, sy, sz, on_front=True):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        win = bpy.context.active_object
        win.scale = (sx, sy, sz)
        win.name = wname
        link_obj(win, col)
        win.parent = root
        win.data.materials.append(mat_window)
        # Cross mullions
        if on_front:
            for (msx, msy, msz) in [(0.07, sy + 0.04, sz + 0.05), (sx + 0.05, sy + 0.04, 0.07)]:
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
                m = bpy.context.active_object
                m.scale = (msx, msy, msz)
                m.name = wname + "_mullion"
                link_obj(m, col)
                m.parent = root
                m.data.materials.append(mat_wood)

    add_window_with_mullions("CabinWin_FrontL", (-1.35, 1.94, 1.55), 1.05, 0.08, 1.05, True)
    add_window_with_mullions("CabinWin_FrontR", ( 1.35, 1.94, 1.55), 1.05, 0.08, 1.05, True)
    add_window_with_mullions("CabinWin_Attic",  ( 0.00, 1.94, 3.50), 0.85, 0.08, 0.78, True)
    add_window_with_mullions("CabinWin_SideL",  (-2.44, 0.00, 1.55), 0.08, 1.25, 1.05, False)

    # Cozy front wooden door + warm porch hanging lantern
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.94, 1.05))
    door = bpy.context.active_object
    door.scale = (0.95, 0.10, 1.95)
    door.name = "CabinDoor"
    link_obj(door, col)
    door.parent = root
    door.data.materials.append(mat_wood)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.14, location=(0.68, 2.15, 2.05))
    porch_l = bpy.context.active_object
    porch_l.name = "PorchLantern"
    link_obj(porch_l, col)
    porch_l.parent = root
    porch_l.data.materials.append(mat_lantern)

    # Warm hearth light pouring out the front windows onto the snowbank & pier (balanced so cedar timber stays rich!)
    cl_data = bpy.data.lights.new("CabinWarmLight", type="POINT")
    cl_data.color = (1.0, 0.50, 0.14)
    cl_data.shadow_soft_size = 1.1
    cl_obj = bpy.data.objects.new("CabinWarmLight", cl_data)
    cl_obj.location = (0.0, 3.8, 1.45)
    link_obj(cl_obj, col)
    cl_obj.parent = root
    for f, pwr in [(1, 15), (F_WAVE1, 60), (F_WAVE2 - 2, 90), (F_WAVE2, 620), (F_WAVE2 + 30, 380), (F_WAVE3, 520), (TOTAL_FRAMES, 420)]:
        cl_data.energy = pwr
        cl_data.keyframe_insert(data_path="energy", frame=f)

    # Wooden Pier aligned with facing_vec from cabin into frozen lake
    pier_start = Vector((cx, cy, 0.30)) + facing_vec * 3.4
    for i in range(13):
        pos = pier_start + facing_vec * (i * 0.42)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(pos.x, pos.y, 0.25))
        plank = bpy.context.active_object
        plank.scale = (1.65, 0.30, 0.08)
        plank.rotation_euler = (0.0, 0.0, yaw)
        plank.name = f"PierPlank_{i}"
        link_obj(plank, col)
        plank.data.materials.append(mat_wood)
        if i in (0, 6, 12):
            perp = Vector((-facing_vec.y, facing_vec.x, 0.0))
            for side in (-0.75, 0.75):
                p = pos + perp * side
                bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.0, location=(p.x, p.y, 0.24))
                post = bpy.context.active_object
                post.name = f"PierPost_{i}_{int(side>0)}"
                link_obj(post, col)
                post.data.materials.append(mat_wood)
    return root

def build_organic_pine_prototype(mat_trunk, mat_pine_snow):
    """Organic irregular evergreen pine silhouette (snow dusted procedurally via Normal.Z+Noise, NOT rigid white stripes!)"""
    bm = bmesh.new()
    mesh = bpy.data.meshes.new("OrganicSnowPineProto")
    rng = random.Random(99)

    # Trunk (material 0)
    res_t = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.20, radius2=0.04, depth=4.4
    )
    for v in res_t["verts"]:
        v.co.z += 2.2
    for f in bm.faces:
        f.material_index = 0

    # 8 irregular drooping bough clusters (material 1 = unified pine + procedural top snow!)
    tiers = [
        (1.20, 1.85, 1.35, 11),
        (1.85, 1.62, 1.25, 11),
        (2.48, 1.40, 1.18, 10),
        (3.10, 1.18, 1.08, 10),
        (3.68, 0.96, 0.98, 9),
        (4.22, 0.74, 0.88, 9),
        (4.72, 0.52, 0.78, 8),
        (5.15, 0.30, 0.68, 7),
    ]
    for idx, (z_base, rad, h, segs) in enumerate(tiers):
        existing_f = set(bm.faces)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad * 0.06, depth=h
        )
        rot_off = idx * 0.72
        for v in res["verts"]:
            if v.co.z < 0:
                ang = math.atan2(v.co.y, v.co.x) + rot_off
                # Alternating jagged branch tufts + organic droop!
                tuft = 0.78 + 0.34 * abs(math.sin(ang * 2.5)) + rng.uniform(-0.10, 0.14)
                v.co.x *= tuft
                v.co.y *= tuft
                v.co.z -= rng.uniform(0.05, 0.28)
            else:
                v.co.x += rng.uniform(-0.04, 0.04)
                v.co.y += rng.uniform(-0.04, 0.04)
            v.co.z += z_base + h * 0.5
        for f in set(bm.faces) - existing_f:
            f.material_index = 1

    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_pine_snow)
    return mesh

def scatter_pine_forest(col, pine_mesh):
    rng = random.Random(20261227)
    count = 0
    attempts = 0

    # Framing hero pines along east/west shores (leaving a clean sightline from south camera to boat & peaks!)
    hero_pines = [
        (11.5, -6.5, 1.25), (15.5, -2.0, 1.40), (18.2, 3.0, 1.48),
        (19.0, 12.5, 1.55), (15.5, 16.5, 1.45), (7.5, 18.5, 1.35),
        (-13.8, 12.0, 1.50), (-16.8, 3.5, 1.40), (-15.5, -4.5, 1.35), (-14.0, -11.5, 1.20),
    ]
    for x, y, s in hero_pines:
        z = terrain_height(x, y)
        if z > 0.15:
            o = bpy.data.objects.new(f"HeroPine_{count}", pine_mesh)
            o.location = (x, y, z - 0.18)
            o.scale = (s, s, s * rng.uniform(0.95, 1.25))
            o.rotation_euler = (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(0, math.tau))
            link_obj(o, col)
            count += 1

    while count < 110 and attempts < 1100:
        attempts += 1
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(15.5, 52.0)
        x = math.cos(ang) * rad
        y = math.sin(ang) * rad + 2.0
        # Keep clear of cabin + pier + southern camera sightline to the boat!
        if math.hypot(x - 12.5, y - 9.5) < 5.8:
            continue
        if -11.0 < x < 7.0 and -36.0 < y < -8.0:
            continue
        z = terrain_height(x, y)
        if z < 0.25 or z > 12.5:
            continue
        o = bpy.data.objects.new(f"Pine_{count}", pine_mesh)
        s = rng.uniform(0.80, 1.68)
        o.location = (x, y, z - 0.22)
        o.scale = (s, s, s * rng.uniform(0.88, 1.32))
        o.rotation_euler = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, math.tau))
        link_obj(o, col)
        count += 1
    print(f"Scattered {count} organic snow-dusted 3D pines.")

def build_aurora_ribbons(col, mat_aurora):
    """Sweeping 3D aurora ribbons positioned cleanly in the open sky above the 32m snow peaks!"""
    for idx, (y_off, z_base, height, amp) in enumerate([
        (96.0, 28.0, 24.0, 9.0),
        (114.0, 35.0, 28.0, 12.0),
    ]):
        mesh = bpy.data.meshes.new(f"AuroraRibbonMesh_{idx}")
        obj = bpy.data.objects.new(f"AuroraRibbon_{idx}", mesh)
        link_obj(obj, col)

        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        segs_x, segs_y = 64, 8
        verts = []
        for iy in range(segs_y + 1):
            v_ratio = iy / segs_y
            row = []
            for ix in range(segs_x + 1):
                u_ratio = ix / segs_x
                x = (u_ratio - 0.5) * 185.0
                y = y_off + math.sin(u_ratio * math.pi * 2.2 + idx * 1.4) * amp + math.cos(u_ratio * math.pi * 3.8) * 4.0
                z = z_base + v_ratio * height + math.sin(u_ratio * math.pi * 1.6) * 5.0
                row.append(bm.verts.new((x, y, z)))
            verts.append(row)

        for iy in range(segs_y):
            for ix in range(segs_x):
                f = bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
                uvs = [
                    (ix / segs_x, iy / segs_y),
                    ((ix + 1) / segs_x, iy / segs_y),
                    ((ix + 1) / segs_x, (iy + 1) / segs_y),
                    (ix / segs_x, (iy + 1) / segs_y),
                ]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

        bm.to_mesh(mesh)
        bm.free()
        set_smooth(obj)
        obj.data.materials.append(mat_aurora)
        obj.visible_shadow = False
        # Completely hide Aurora mesh before Frame 268 so zero ghost artifact in opening ink sky!
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=1)
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=F_WAVE3 - 18)
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_render", frame=F_WAVE3 - 16)

def build_3d_snowfall(col, ctrl_group):
    """
    3,000+ crisp 3D snowflakes falling CONTINUOUSLY (NO Z-wrap teleports -> ZERO vertical motion-blur streak bugs!)
    """
    mat_flake = bpy.data.materials.new("Mat_Snowflake")
    nt = mat_flake.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group

    # Subtle sumi-ash flakes against white ink sky -> bright luminous snow crystals against twilight night!
    col_flake, _ = mix_color(nt, ctrl.outputs["ColorMask"], (0.58, 0.60, 0.64, 1.0), (0.94, 0.98, 1.0, 1.0))
    col_warm, _ = mix_color(nt, ctrl.outputs["WarmMask"], col_flake, (1.0, 0.92, 0.76, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_warm, em.inputs["Color"])
    em_s, _ = map_range(nt, ctrl.outputs["ColorMask"], 0.0, 1.0, 0.9, 2.2, clamp=True)
    nt.links.new(em_s, em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(2026)
    num_layers = 12
    flakes_per_layer = 260
    # Tall continuous Z column (-2m to +72m) so snow falls smoothly for the entire 15s without EVER wrapping!
    box_x, box_y, z_min, z_max = 78.0, 96.0, -2.0, 74.0

    for layer_idx in range(num_layers):
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"SnowLayerMesh_{layer_idx}")
        obj = bpy.data.objects.new(f"SnowLayer_{layer_idx}", mesh)
        link_obj(obj, col)

        for _ in range(flakes_per_layer):
            fx = rng.uniform(-box_x * 0.5, box_x * 0.5)
            fy = rng.uniform(-box_y * 0.52, box_y * 0.48)
            fz = rng.uniform(z_min, z_max)
            r = rng.uniform(0.028, 0.072)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            for v in res["verts"]:
                v.co.x += fx
                v.co.y += fy
                v.co.z += fz

        bm.to_mesh(mesh)
        bm.free()
        obj.data.materials.append(mat_flake)

        fall_speed = rng.uniform(0.042, 0.082)
        wind_x = rng.uniform(0.022, 0.058) * (1 if layer_idx % 2 == 0 else -0.5)
        phase = rng.uniform(0.0, math.tau)
        z_acc = 0.0
        x_acc = 0.0
        for f in range(1, TOTAL_FRAMES + 1, 5):
            e = FRAME_ENERGY[min(f - 1, len(FRAME_ENERGY) - 1)]
            climax_mult = 1.65 if f >= F_WAVE3 else (1.25 if f >= F_WAVE1 else 0.55)
            step = 5.0 * climax_mult * (0.85 + 0.45 * e)
            z_acc -= fall_speed * step
            x_acc += wind_x * step
            x_swirl = x_acc + math.sin(f * 0.04 + phase) * 1.1
            y_swirl = math.cos(f * 0.035 + phase) * 0.9
            obj.location = (x_swirl, y_swirl, z_acc)
            obj.keyframe_insert(data_path="location", frame=f)

# ---------------------------------------------------------------------------
# World Shader: Bright Xuan-Paper Ink Sky -> Deep Starry Twilight + Depth Mist
# ---------------------------------------------------------------------------
def setup_world_and_lighting(col):
    world = bpy.data.worlds.new("WinterInkWorld")
    bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])

    v_sky = nt.nodes.new("ShaderNodeValue")
    key_value_curve(v_sky.outputs[0], [
        (1, 0.0),
        (F_WAVE1 - 2, 0.0),
        (F_WAVE1 + 35, 0.78),
        (F_WAVE3, 1.0),
        (TOTAL_FRAMES, 1.0),
    ])

    # Luminous Xuan-paper sky in opening (true ink-wash negative space!)
    ink_sky, _ = mix_color(nt, sep.outputs["Z"], (0.96, 0.95, 0.91, 1.0), (0.78, 0.81, 0.85, 1.0))

    # Rich cinematic Arctic twilight sky (deep midnight zenith so Aurora & snowflakes pop dramatically!)
    sky_grad = nt.nodes.new("ShaderNodeValToRGB")
    sky_grad.color_ramp.elements[0].position = 0.0
    sky_grad.color_ramp.elements[0].color = (0.06, 0.14, 0.26, 1.0)
    sky_grad.color_ramp.elements[1].position = 0.45
    sky_grad.color_ramp.elements[1].color = (0.005, 0.012, 0.036, 1.0)
    e_h = sky_grad.color_ramp.elements.new(0.12)
    e_h.color = (0.02, 0.05, 0.13, 1.0)
    nt.links.new(sep.outputs["Z"], sky_grad.inputs["Fac"])

    vor_star = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_star.inputs["Scale"].default_value = 110.0
    nt.links.new(tex_coord.outputs["Generated"], vor_star.inputs["Vector"])
    stars_m, _ = map_range(nt, vor_star.outputs["Distance"], 0.0, 0.048, 1.0, 0.0, clamp=True)
    stars_hi, _ = map_range(nt, sep.outputs["Z"], 0.10, 0.28, 0.0, 1.0, clamp=True)
    stars_f, _ = math_node(nt, "MULTIPLY", stars_m, stars_hi)
    stars_on, _ = math_node(nt, "MULTIPLY", stars_f, v_sky.outputs[0])
    twilight_starred, _ = mix_color(nt, stars_on, sky_grad.outputs["Color"], (0.92, 0.97, 1.0, 1.0), blend_type="ADD")

    sky_col, _ = mix_color(nt, v_sky.outputs[0], ink_sky, twilight_starred)

    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(sky_col, bg.inputs["Color"])
    bg_str, _ = map_range(nt, v_sky.outputs[0], 0.0, 1.0, 1.05, 0.88, clamp=True)
    nt.links.new(bg_str, bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Raking directional sunlight/moonlight for crisp Alpine relief
    sun_data = bpy.data.lights.new("WinterSun", type="SUN")
    sun_data.angle = math.radians(2.5)
    sun_obj = bpy.data.objects.new("WinterSun", sun_data)
    sun_obj.rotation_euler = (math.radians(68), math.radians(-16), math.radians(-42))
    link_obj(sun_obj, col)

    for f, e, col_rgb in [
        (1, 3.0, (0.96, 0.97, 1.0)),
        (F_WAVE1, 3.4, (0.72, 0.88, 1.0)),
        (F_WAVE2, 3.5, (0.86, 0.88, 1.0)),
        (F_WAVE3, 4.0, (0.62, 0.96, 1.0)),
        (TOTAL_FRAMES, 3.2, (0.70, 0.90, 1.0)),
    ]:
        sun_data.energy = e
        sun_data.color = col_rgb
        sun_data.keyframe_insert(data_path="energy", frame=f)
        sun_data.keyframe_insert(data_path="color", frame=f)

    rim_data = bpy.data.lights.new("MountainRim", type="SUN")
    rim_data.energy = 0.90
    rim_data.color = (0.48, 0.76, 1.0)
    rim_obj = bpy.data.objects.new("MountainRim", rim_data)
    rim_obj.rotation_euler = (math.radians(55), math.radians(18), math.radians(142))
    link_obj(rim_obj, col)

# ---------------------------------------------------------------------------
# Cinematic Low-to-Grand Fly-Through Camera (Frames Sky + Peaks + Aurora!)
# ---------------------------------------------------------------------------
def catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )

def eval_spline(waypoints, frame):
    if frame <= waypoints[0][0]:
        return waypoints[0][1].copy()
    if frame >= waypoints[-1][0]:
        return waypoints[-1][1].copy()
    for i in range(len(waypoints) - 1):
        f1, p1 = waypoints[i]
        f2, p2 = waypoints[i + 1]
        if f1 <= frame <= f2:
            t = (frame - f1) / max(1.0, (f2 - f1))
            p0 = waypoints[max(0, i - 1)][1]
            p3 = waypoints[min(len(waypoints) - 1, i + 2)][1]
            return catmull_rom(p0, p1, p2, p3, t)
    return waypoints[-1][1].copy()

def build_camera(col):
    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = 26.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 600.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.5

    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    link_obj(cam_obj, col)
    bpy.context.scene.camera = cam_obj

    target = bpy.data.objects.new("CamTarget", None)
    link_obj(target, col)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    cam_data.dof.focus_object = target

    # Carefully framed low-to-cinematic camera path so the towering snow peaks & aurora ALWAYS grace the upper frame!
    cam_wps = [
        (1,   Vector((-9.5,  -25.0,  6.2))),   # Opening: classic ink-painting composition (boat + cabin + towering peaks + white sky!)
        (50,  Vector((-6.5,  -19.0,  4.8))),   # Slow hypnotic glide forward
        (88,  Vector((-4.2,  -13.5,  3.2))),   # Poised low right before Wave 1 drop!
        (112, Vector((-1.8,   -7.5,  2.1))),   # EXHILARATING DIVE skim over mirror ice past boat lantern!
        (150, Vector(( 3.2,   -2.5,  2.2))),   # Sweeps right toward glowing front-facing snow cabin (Wave 2!)
        (195, Vector(( 7.2,    2.2,  2.8))),   # Intimate pass by wooden pier & warm glowing cabin windows
        (235, Vector((12.8,   -4.8,  4.6))),   # Dynamic whip back through snow-laden pine corridor!
        (285, Vector(( 3.0,  -16.5,  6.2))),   # Climactic pull-back & tilt UP as Aurora erupts overhead (Wave 3!)
        (355, Vector((-4.5,  -23.5,  7.2))),   # Epic wide twilight vista: aurora + peaks + cabin + boat + lake!
        (450, Vector((-8.5,  -27.5,  8.0))),   # Serene panoramic finale
    ]

    target_wps = [
        (1,   Vector(( 1.5,   16.0,  7.5))),   # Frames boat, cabin, sharp ink peaks & open Xuan-paper sky!
        (88,  Vector(( 1.2,    8.0,  4.5))),   # Focus tightens on boat + shoreline
        (125, Vector(( 4.5,    6.5,  3.6))),   # Smooth pan across frozen lake to cabin
        (165, Vector((11.8,    9.2,  3.0))),   # Hero close-up on warm front-facing cabin & pier!
        (220, Vector(( 9.5,   14.0,  5.5))),   # Lift gaze past pines toward snowy slopes
        (285, Vector(( 1.5,   28.0, 12.0))),   # Tilt UP to capture full Aurora + sharp snow peaks + valley below!
        (360, Vector(( 1.5,   26.0, 11.2))),   # Balanced grand panorama (boat + cabin + snow peaks + aurora!)
        (450, Vector(( 1.5,   24.0, 10.8))),   # Poetic final composition showing full glowing aurora!
    ]

    impact_frames = [ev["frame"] for ev in BEATS.get("events", []) if ev.get("type") in ("impact", "climax")]
    for f in range(1, TOTAL_FRAMES + 1):
        pos = eval_spline(cam_wps, f)
        tgt = eval_spline(target_wps, f)

        shake = Vector((0.0, 0.0, 0.0))
        for imp_f in impact_frames:
            dt = f - imp_f
            if 0 <= dt <= 10:
                amp = 0.20 * math.exp(-dt * 0.40)
                shake.x += math.sin(dt * 3.7) * amp
                shake.z += math.cos(dt * 4.3) * amp

        cam_obj.location = pos + shake
        target.location = tgt
        cam_obj.keyframe_insert(data_path="location", frame=f)
        target.keyframe_insert(data_path="location", frame=f)

        if f < F_WAVE1:
            lens = 28.0 - 3.0 * (f / F_WAVE1)
        elif f < F_WAVE3:
            lens = 24.0 + 2.5 * math.sin((f - F_WAVE1) / 30.0)
        else:
            lens = 22.0 + 3.0 * min(1.0, (f - F_WAVE3) / 110.0)  # wide 22-25mm captures full valley + aurora!
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=f)

    return cam_obj

# ---------------------------------------------------------------------------
# Blender 5.2 Compositor + Render & Audio Setup
# ---------------------------------------------------------------------------
def setup_compositor(scene):
    ng = bpy.data.node_groups.new("WinterComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    glare = ng.nodes.new("CompositorNodeGlare")
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Bloom"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 0.88
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.55
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.74
    if "Quality" in glare.inputs:
        glare.inputs["Quality"].default_value = "High"

    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], out.inputs["Image"])

def setup_render_and_audio(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES

    scene.eevee.taa_render_samples = 48
    scene.eevee.use_raytracing = True
    scene.eevee.volumetric_tile_size = "4"
    scene.eevee.volumetric_samples = 64
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.50
    scene.eevee.motion_blur_steps = 8

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    scene.view_settings.exposure = 0.08

    scene.render.filepath = VIDEO_OUT
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.audio_codec = "AAC"
    scene.render.ffmpeg.audio_bitrate = 192

    if os.path.exists(AUDIO_PATH):
        scene.sequence_editor_create()
        strips = scene.sequence_editor.strips if hasattr(scene.sequence_editor, "strips") else scene.sequence_editor.sequences
        strips.new_sound(name="WinterSoundtrack", filepath=AUDIO_PATH, channel=1, frame_start=1)
        print("Attached audio strip:", AUDIO_PATH)

def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    render_previews = "--previews" in argv
    render_video = "--render-video" in argv

    clear_scene()
    scene = bpy.context.scene

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroSubjects")
    col_forest = ensure_collection("03_SnowForest")
    col_fx = ensure_collection("04_SnowAndAurora")
    col_cam = ensure_collection("05_CameraAndLights")

    ctrl_group = create_bloom_controller_group()

    mat_terrain = build_painterly_material(
        "Mat_SnowMountains", ctrl_group,
        lit_color=(0.92, 0.96, 1.0, 1.0),
        mid_color=(0.46, 0.66, 0.88, 1.0),
        shadow_color=(0.09, 0.19, 0.42, 1.0),
        roughness=0.76, ink_edge_strength=0.72, brush_strength=0.22,
        warm_tint_amount=0.24, mode="TERRAIN_SLOPE",
    )
    mat_lake = build_frozen_lake_material(ctrl_group)
    mat_wood = build_painterly_material(
        "Mat_Timber", ctrl_group,
        lit_color=(0.45, 0.25, 0.14, 1.0),
        mid_color=(0.26, 0.14, 0.08, 1.0),
        shadow_color=(0.08, 0.05, 0.06, 1.0),
        ink_paper=(0.46, 0.45, 0.44, 1.0),
        ink_mid=(0.22, 0.23, 0.25, 1.0),
        ink_dark=(0.03, 0.04, 0.06, 1.0),
        roughness=0.82, ink_edge_strength=0.85, brush_strength=0.24,
        warm_tint_amount=0.38,
    )
    mat_snow_roof = build_painterly_material(
        "Mat_ThickSnow", ctrl_group,
        lit_color=(0.96, 0.98, 1.0, 1.0),
        mid_color=(0.62, 0.78, 0.94, 1.0),
        shadow_color=(0.18, 0.30, 0.52, 1.0),
        roughness=0.68, ink_edge_strength=0.75, brush_strength=0.20,
        warm_tint_amount=0.38,
    )
    mat_pine_snow = build_painterly_material(
        "Mat_OrganicSnowPine", ctrl_group,
        lit_color=(0.16, 0.42, 0.38, 1.0),
        mid_color=(0.06, 0.22, 0.26, 1.0),
        shadow_color=(0.02, 0.08, 0.15, 1.0),
        ink_paper=(0.30, 0.32, 0.36, 1.0),
        ink_mid=(0.14, 0.16, 0.20, 1.0),
        ink_dark=(0.02, 0.03, 0.05, 1.0),
        roughness=0.84, ink_edge_strength=0.88, brush_strength=0.24,
        warm_tint_amount=0.30, mode="PINE_SNOW",
    )
    mat_stone = build_painterly_material(
        "Mat_Stone", ctrl_group,
        lit_color=(0.44, 0.48, 0.55, 1.0),
        mid_color=(0.22, 0.26, 0.34, 1.0),
        shadow_color=(0.08, 0.10, 0.16, 1.0),
        roughness=0.90, ink_edge_strength=0.82,
    )
    mat_lantern = build_emissive_material(
        "Mat_BoatLantern", (1.0, 0.68, 0.24, 1.0),
        [(1, 3.8), (45, 9.5), (60, 4.8), (F_WAVE1 - 2, 5.8), (F_WAVE1, 24.0), (F_WAVE1 + 25, 15.0), (TOTAL_FRAMES, 13.0)]
    )
    mat_window = build_emissive_material(
        "Mat_CabinWindow", (1.0, 0.62, 0.20, 1.0),
        [(1, 0.5), (F_WAVE1, 2.5), (F_WAVE2 - 2, 3.5), (F_WAVE2, 24.0), (F_WAVE2 + 30, 15.0), (TOTAL_FRAMES, 15.0)]
    )
    mat_aurora = build_aurora_material()

    build_terrain(col_env, mat_terrain)
    build_frozen_lake(col_env, mat_lake)
    build_hero_boat(col_hero, mat_wood, mat_snow_roof, mat_lantern)
    build_snow_cabin_and_pier(col_hero, mat_wood, mat_snow_roof, mat_window, mat_stone, mat_lantern)
    pine_mesh = build_organic_pine_prototype(mat_wood, mat_pine_snow)
    scatter_pine_forest(col_forest, pine_mesh)
    build_aurora_ribbons(col_fx, mat_aurora)
    build_3d_snowfall(col_fx, ctrl_group)
    setup_world_and_lighting(col_cam)
    build_camera(col_cam)
    setup_compositor(scene)
    setup_render_and_audio(scene)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("Saved Blender project:", BLEND_OUT)

    if render_previews:
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        for pf in [20, 102, 165, 298, 415]:
            scene.frame_set(pf)
            out_png = os.path.join(PREVIEW_DIR, f"frame_{pf:03d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print("Rendered preview:", out_png)

    if render_video:
        scene.render.resolution_x = 1920
        scene.render.resolution_y = 1080
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.filepath = VIDEO_OUT
        bpy.ops.render.render(animation=True)
        print("Rendered final video:", VIDEO_OUT)

if __name__ == "__main__":
    main()
