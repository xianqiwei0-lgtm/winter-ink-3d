"""
AI + Blender 5.2.2 LTS — HIGH-IMPACT FPV WINTER INK-BLOOM & DESK SCROLL REVEAL
Faithfully implements every artistic & engineering rule of the viral prompt:
  - 15s, 16:9 (1920x1080), 30fps (450 frames), 100% deterministic procedural code (fixed seeds)
  - High-energy 134 BPM rhythmic drum soundtrack (epic_beats.json)
  - 240m Winding Winter Canyon Waterway + True 3D Multi-Peak Layered Mountains (Near/Mid/Far)
  - Snow-topped Stone Arch Bridge (FPV flies right through it!), Traditional Boats,
    High-Contrast Winter Trees (Crimson Plum 朱砂红梅 / Golden Ginkgo 鎏金银杏 / Peach-Pink Blossom 绯霞桃粉)
  - 7 Independent Shader Burst Points (each bursts fast in 0.6s then oozes slowly outward):
      inside = high-saturation mineral pigment (青绿/宝蓝/朱砂红/鎏金/桃粉),
      outside = crisp high-contrast Xuan-paper black-and-white ink wash,
      ragged noise border + WET MOLTEN GOLD RIM + algorithmic dry-brush Flying-White (飞白) strokes!
  - True FPV Drone Camera: 1.5-3.5m above river, swooping height, banking roll into curves,
    drum-synced impact shake, blasting straight through the Snow Stone Arch, diving into the blazing Sun,
    then pulling out to reveal it's a living 3D scroll painting on an artist's walnut desk (brushes, inkstone, pigment dishes)!
  - True 20-step sub-frame Motion Blur (shutter = 0.42 frames)
"""
import json
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

PROJECT_DIR = r"D:\WXQ77\Blender_Winter_Ink"
BEATS_PATH = os.path.join(PROJECT_DIR, "audio", "epic_beats.json")
BLEND_OUT = os.path.join(PROJECT_DIR, "winter_epic_v2.blend")
PREVIEW_DIR = os.path.join(PROJECT_DIR, "previews_v2")
VIDEO_OUT = os.path.join(PROJECT_DIR, "output", "winter_epic_1080p.mp4")

os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(os.path.dirname(VIDEO_OUT), exist_ok=True)

with open(BEATS_PATH, "r", encoding="utf-8") as f:
    BEATS = json.load(f)

FPS = int(BEATS.get("fps", 30))
TOTAL_FRAMES = int(BEATS.get("total_frames", 450))
FRAME_ENERGY = BEATS.get("frame_energy", [0.0] * TOTAL_FRAMES)
AUDIO_PATH = BEATS.get("audio_path", os.path.join(PROJECT_DIR, "audio", "epic_winter_beats.wav"))

def ev_frame(label, default_f):
    for ev in BEATS.get("events", []):
        if ev.get("label") == label:
            return int(ev["frame"])
    return default_f

F_SPLASH = ev_frame("burst0_ink_splash", 34)
F_B1     = ev_frame("burst1_crimson_plum", 74)
F_B2     = ev_frame("burst2_teal_peak", 107)
F_ARCH   = ev_frame("burst3_stone_arch", 141)
F_B4     = ev_frame("burst4_gold_ginkgo", 175)
F_B5     = ev_frame("burst5_pink_blossom", 208)
F_CLIMAX = ev_frame("burst6_valley_climax", 249)
F_SUN_CUT = ev_frame("sun_to_desk_reveal", 349)

# ---------------------------------------------------------------------------
# Parametric Winding Canyon River Curve (y in [-15 .. 260])
# ---------------------------------------------------------------------------
def river_x(y):
    return 14.0 * math.sin(y * 0.032) + 5.5 * math.sin(y * 0.068 - 0.55)

def river_dx_dy(y):
    return 14.0 * 0.032 * math.cos(y * 0.032) + 5.5 * 0.068 * math.cos(y * 0.068 - 0.55)

def river_d2x_dy2(y):
    return -14.0 * (0.032 ** 2) * math.sin(y * 0.032) - 5.5 * (0.068 ** 2) * math.sin(y * 0.068 - 0.55)

def river_tangent(y):
    return Vector((river_dx_dy(y), 1.0, 0.0)).normalized()

def river_normal_right(y):
    t = river_tangent(y)
    return Vector((t.y, -t.x, 0.0)).normalized()

# Landmark Y coordinates along the 240m canyon
Y_SPLASH = 22.0
Y_PLUM1  = 54.0
Y_PEAK2  = 86.0
Y_ARCH   = 118.0
Y_GINKGO = 148.0
Y_PINK   = 178.0
Y_CLIMAX = 205.0
Y_SUN    = 268.0

# 7 Exact World Burst Locations (matching the landmarks!)
BURSTS = [
    # (pos, start_frame, fast_radius_at_0.6s, slow_max_radius)
    (Vector((river_x(Y_SPLASH), Y_SPLASH, 0.2)),                 F_SPLASH, 24.0,  58.0),  # 0: Ink drop splashes ice!
    (Vector((river_x(Y_PLUM1) - 11.5, Y_PLUM1, 3.2)),            F_B1,     26.0,  62.0),  # 1: Left crimson plum grove!
    (Vector((river_x(Y_PEAK2) + 21.0, Y_PEAK2, 12.0)),           F_B2,     34.0,  78.0),  # 2: Right towering teal peak!
    (Vector((river_x(Y_ARCH), Y_ARCH, 5.5)),                     F_ARCH,   34.0,  86.0),  # 3: Stone Arch Bridge burst!
    (Vector((river_x(Y_GINKGO) - 12.0, Y_GINKGO, 4.0)),          F_B4,     32.0,  84.0),  # 4: Left golden ginkgo + boat!
    (Vector((river_x(Y_PINK) + 15.0, Y_PINK, 6.0)),              F_B5,     38.0,  96.0),  # 5: Right peach-pink blossoms & peak!
    (Vector((river_x(Y_CLIMAX), Y_CLIMAX, 14.0)),                F_CLIMAX, 95.0, 290.0),  # 6: FULL VALLEY CLIMAX EXPLOSION!
]

# Desk Studio Zone B Center (completely isolated at y = -320m)
DESK_ORIGIN = Vector((0.0, -320.0, 0.0))

# ---------------------------------------------------------------------------
# Blender Helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def ensure_col(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def set_smooth(obj):
    if obj.type == "MESH" and obj.data:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()

def mix_color(nt, fac, a, b, blend_type="MIX", clamp_factor=True):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend_type
    n.clamp_factor = clamp_factor
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    if isinstance(a, (tuple, list)):
        n.inputs[6].default_value = tuple(a)
    else:
        nt.links.new(a, n.inputs[6])
    if isinstance(b, (tuple, list)):
        n.inputs[7].default_value = tuple(b)
    else:
        nt.links.new(b, n.inputs[7])
    return n.outputs[2], n

def mix_vector(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "VECTOR"
    n.inputs[0].default_value = float(fac)
    nt.links.new(a, n.inputs[4])
    nt.links.new(b, n.inputs[5])
    return n.outputs[1], n

def math_op(nt, op, a, b=None, clamp=False):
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

def vec_op(nt, op, a, b=None):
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
    out_i = 1 if op in ("DISTANCE", "DOT_PRODUCT", "LENGTH") else 0
    return n.outputs[out_i], n

def map_r(nt, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, interp="SMOOTHSTEP"):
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

def key_val(sock, keyframes):
    for f, v in keyframes:
        sock.default_value = float(v)
        sock.keyframe_insert(data_path="default_value", frame=int(f))

# ---------------------------------------------------------------------------
# Canyon Bank Base Terrain Height (carves smooth winding river channel!)
# ---------------------------------------------------------------------------
def canyon_ground_z(x, y):
    rx = river_x(y)
    dist = abs(x - rx)
    # River channel width ~12m (dist < 6.2m is underwater/ice at z <= 0)
    if dist < 6.2:
        return -1.2 * (1.0 - (dist / 6.2) ** 2)
    # Smooth rising snowy riverbank & canyon valley floor
    bank_t = min(1.0, (dist - 6.2) / 14.0)
    bank_h = 3.2 * (bank_t ** 1.45)
    # Rolling snowdrifts outside channel
    n1 = noise.noise(Vector((x * 0.055, y * 0.055, 1.3))) * 0.5 + 0.5
    n2 = noise.noise(Vector((x * 0.14,  y * 0.14,  3.7))) * 0.5 + 0.5
    drift = (n1 * 2.8 + n2 * 0.9) * min(1.0, (dist - 6.2) / 9.0)
    # Outer valley wall rise far from river
    outer = max(0.0, (dist - 24.0) / 36.0) ** 1.5 * 14.0
    return bank_h + drift + outer

# ---------------------------------------------------------------------------
# Master 7-Burst Radial Ink-Bloom + Molten-Gold Rim + Flying-White Brushstroke Controller
# ---------------------------------------------------------------------------
def create_7burst_controller():
    """
    Exact prompt shader specification:
      - 7 independent burst points (pos, start_frame, radius)
      - Each radius rockets open within 0.6s (18 frames) then oozes slowly outward!
      - Boundary perturbed with organic wet-ink noise (毛边)
      - Wet molten gold rim (湿润的金色亮边) right on every expanding wavefront!
      - Algorithmic painterly brushstrokes: thick center, thin feathered edges, Flying-White (飞白)!
    """
    ng = bpy.data.node_groups.new("Winter7BurstController", "ShaderNodeTree")
    for sname in ("ColorMask", "GoldRim", "BrushMask", "FlyingWhite", "EdgeInk", "PaperGrain"):
        ng.interface.new_socket(name=sname, in_out="OUTPUT", socket_type="NodeSocketFloat")

    out_n = ng.nodes.new("NodeGroupOutput")
    geom = ng.nodes.new("ShaderNodeNewGeometry")

    # Organic ragged ink-bleed distortion (multi-scale fractal noise)
    n_edge1 = ng.nodes.new("ShaderNodeTexNoise")
    n_edge1.inputs["Scale"].default_value = 0.24
    n_edge1.inputs["Detail"].default_value = 7.0
    n_edge1.inputs["Roughness"].default_value = 0.72
    n_edge1.inputs["Distortion"].default_value = 1.25
    ng.links.new(geom.outputs["Position"], n_edge1.inputs["Vector"])
    edge_jitter, _ = map_r(ng, n_edge1.outputs["Fac"], 0.18, 0.82, -4.6, 4.6, clamp=False, interp="LINEAR")

    color_mask_acc = None
    gold_rim_acc = None

    for idx, (pos, f_start, r_fast, r_slow) in enumerate(BURSTS):
        # Radius curve: 0 before f_start -> fast explosive 0.6s (18f) -> slow seepage!
        v_r = ng.nodes.new("ShaderNodeValue")
        v_r.label = f"Burst_{idx}_Radius"
        kfs = [
            (1, 0.0),
            (max(1, f_start - 1), 0.0),
            (f_start + 3, r_fast * 0.42),
            (f_start + 9, r_fast * 0.78),
            (f_start + 18, r_fast),         # 0.6s explosive burst complete!
            (f_start + 60, r_fast + (r_slow - r_fast) * 0.55),
            (TOTAL_FRAMES, r_slow),         # slow wet-ink seepage!
        ]
        # Keep frame ordering strictly increasing
        dedup = []
        last_f = -1
        for fk, vk in kfs:
            fk = min(TOTAL_FRAMES, max(1, fk))
            if fk > last_f:
                dedup.append((fk, vk))
                last_f = fk
        key_val(v_r.outputs[0], dedup)

        d_raw, _ = vec_op(ng, "DISTANCE", geom.outputs["Position"], tuple(pos))
        d_j, _ = math_op(ng, "ADD", d_raw, edge_jitter)
        # diff = radius - d_j (> 0 inside burst circle!)
        diff, _ = math_op(ng, "SUBTRACT", v_r.outputs[0], d_j)
        # Active gate so burst is 0 when radius == 0
        act, _ = map_r(ng, v_r.outputs[0], 0.1, 2.2, 0.0, 1.0, clamp=True)
        m_i_raw, _ = map_r(ng, diff, -1.2, 2.0, 0.0, 1.0, clamp=True)
        m_i, _ = math_op(ng, "MULTIPLY", m_i_raw, act)

        # Wet molten-gold rim right along the ragged expanding boundary!
        abs_d, _ = math_op(ng, "ABSOLUTE", diff)
        rim_width = 2.6 if idx == 6 else 1.75
        rim_raw, _ = map_r(ng, abs_d, 0.0, rim_width, 1.0, 0.0, clamp=True)
        # Sharpen gold edge & multiply by high-frequency noise for wet painterly sparkle!
        rim_sharp, _ = math_op(ng, "POWER", rim_raw, 1.65)
        rim_i, _ = math_op(ng, "MULTIPLY", rim_sharp, act)

        if color_mask_acc is None:
            color_mask_acc = m_i
            gold_rim_acc = rim_i
        else:
            color_mask_acc, _ = math_op(ng, "MAXIMUM", color_mask_acc, m_i, clamp=True)
            gold_rim_acc, _ = math_op(ng, "MAXIMUM", gold_rim_acc, rim_i, clamp=True)

    # Algorithmic Brushstrokes: thick center, thin feathered edges, Flying-White (飞白)!
    # Combine anisotropic directional wave + distorted stroke noise!
    map_b = ng.nodes.new("ShaderNodeMapping")
    map_b.inputs["Scale"].default_value = (1.6, 0.32, 2.6)
    map_b.inputs["Rotation"].default_value = (0.38, 0.18, 0.45)
    ng.links.new(geom.outputs["Position"], map_b.inputs["Vector"])

    n_stroke = ng.nodes.new("ShaderNodeTexNoise")
    n_stroke.inputs["Scale"].default_value = 2.4
    n_stroke.inputs["Detail"].default_value = 9.0
    n_stroke.inputs["Roughness"].default_value = 0.76
    n_stroke.inputs["Distortion"].default_value = 1.65
    ng.links.new(map_b.outputs["Vector"], n_stroke.inputs["Vector"])

    # Bristle streaks (Organic high-distortion brush hairs & 飞白 dry-brush gaps — no mechanical lines!)
    w_bristle = ng.nodes.new("ShaderNodeTexWave")
    w_bristle.wave_type = "BANDS"
    w_bristle.bands_direction = "DIAGONAL"
    w_bristle.inputs["Scale"].default_value = 1.4
    w_bristle.inputs["Distortion"].default_value = 12.5
    w_bristle.inputs["Detail"].default_value = 7.0
    w_bristle.inputs["Detail Roughness"].default_value = 0.78
    ng.links.new(map_b.outputs["Vector"], w_bristle.inputs["Vector"])

    # BrushMask: thick center (high), thin edges -> bell-like modulation
    brush_mix, _ = math_op(ng, "MULTIPLY", n_stroke.outputs["Fac"], 0.65)
    bristle_part, _ = math_op(ng, "MULTIPLY", w_bristle.outputs["Fac"], 0.35)
    brush_comb, _ = math_op(ng, "ADD", brush_mix, bristle_part, clamp=True)

    # Flying-White (飞白): dry-brush white paper streaks appearing in high bristle peaks!
    flying_white, _ = map_r(ng, w_bristle.outputs["Fac"], 0.72, 0.94, 0.0, 1.0, clamp=True)

    # Fine Xuan-paper fiber texture
    n_paper = ng.nodes.new("ShaderNodeTexNoise")
    n_paper.inputs["Scale"].default_value = 18.0
    n_paper.inputs["Detail"].default_value = 10.0
    n_paper.inputs["Roughness"].default_value = 0.85
    ng.links.new(geom.outputs["Position"], n_paper.inputs["Vector"])

    # Grazing ink silhouette outline (Layer Weight)
    lw = ng.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    edge_ink, _ = map_r(ng, lw.outputs["Facing"], 0.42, 0.78, 0.0, 1.0, clamp=True)

    ng.links.new(color_mask_acc, out_n.inputs["ColorMask"])
    ng.links.new(gold_rim_acc, out_n.inputs["GoldRim"])
    ng.links.new(brush_comb, out_n.inputs["BrushMask"])
    ng.links.new(flying_white, out_n.inputs["FlyingWhite"])
    ng.links.new(edge_ink, out_n.inputs["EdgeInk"])
    ng.links.new(n_paper.outputs["Fac"], out_n.inputs["PaperGrain"])
    return ng

# ---------------------------------------------------------------------------
# High-Contrast Mineral Painterly + Flying-White Ink Material Builder
# ---------------------------------------------------------------------------
def build_mineral_ink_material(
    name,
    ctrl_group,
    lit_color,
    mid_color,
    shadow_color,
    ink_paper=(0.96, 0.95, 0.90, 1.0),
    ink_mid=(0.35, 0.37, 0.40, 1.0),
    ink_dark=(0.025, 0.03, 0.04, 1.0),
    mode="STANDARD",  # "MOUNTAIN_QINGLV" | "SNOW_GROUND" | "BLOSSOM_TREE" | "ARCH" | "STANDARD"
    gold_rim_strength=7.2,
    ink_edge_strength=0.88,
    always_colored=False,
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Capture real 3D lighting + shadows via ShaderToRGB
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.75
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    lum = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2rgb.outputs["Color"], lum.inputs["Color"])

    # Perturb light luminance with algorithmic thick-center/thin-edge brushstrokes!
    # Normalize raw EEVEE sunlight (0..2.2) cleanly into 0..1 so jewel colors NEVER wash out to white!
    lum_norm, _ = map_r(nt, lum.outputs["Val"], 0.02, 1.55, 0.0, 1.0, clamp=True, interp="LINEAR")
    b_off, _ = map_r(nt, ctrl.outputs["BrushMask"], 0.15, 0.85, -0.24, 0.24, clamp=False, interp="LINEAR")
    lit_brush, _ = math_op(nt, "ADD", lum_norm, b_off, clamp=True)

    # Rich high-saturation mineral pigment ramp (ZERO bleaching!)
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.interpolation = "B_SPLINE"
    ramp_c.color_ramp.elements[0].position = 0.06
    ramp_c.color_ramp.elements[0].color = shadow_color
    ramp_c.color_ramp.elements[1].position = 0.82
    ramp_c.color_ramp.elements[1].color = lit_color
    em_c = ramp_c.color_ramp.elements.new(0.42)
    em_c.color = mid_color
    nt.links.new(lit_brush, ramp_c.inputs["Fac"])
    painted = ramp_c.outputs["Color"]

    # High-contrast dramatic Song-Dynasty Sumi-ink wash (rich dark ink brushwork vs luminous Xuan paper!)
    ramp_i = nt.nodes.new("ShaderNodeValToRGB")
    ramp_i.color_ramp.elements[0].position = 0.08
    ramp_i.color_ramp.elements[0].color = ink_dark
    ramp_i.color_ramp.elements[1].position = 0.72
    ramp_i.color_ramp.elements[1].color = ink_paper
    em_i = ramp_i.color_ramp.elements.new(0.36)
    em_i.color = ink_mid
    nt.links.new(lit_brush, ramp_i.inputs["Fac"])
    ink_col = ramp_i.outputs["Color"]

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    if mode == "MOUNTAIN_QINGLV":
        # Authentic 《千里江山图》 Qinglv + Winter Snow Peaks:
        # Deep Royal Sapphire (宝蓝) base -> Vivid Malachite Teal (石青/青绿) flanks -> Crisp snow caps!
        slope_b, _ = math_op(nt, "ADD", sep_n.outputs["Z"], b_off, clamp=True)
        height_b, _ = map_r(nt, sep_p.outputs["Z"], 11.0, 32.0, 0.0, 1.0, clamp=True)
        snow_comb, _ = math_op(nt, "MULTIPLY", slope_b, 0.58)
        snow_h, _ = math_op(nt, "MULTIPLY", height_b, 0.52)
        snow_sum, _ = math_op(nt, "ADD", snow_comb, snow_h, clamp=True)
        snow_cap, _ = map_r(nt, snow_sum, 0.64, 0.84, 0.0, 1.0, clamp=True)

        # Blend Deep Sapphire lower cliffs -> Vivid Malachite 青绿 mid/upper slopes
        qh_fac, _ = map_r(nt, sep_p.outputs["Z"], 3.0, 19.0, 0.0, 1.0, clamp=True)
        malachite_lit, _ = mix_color(nt, lit_brush, (0.01, 0.16, 0.24, 1.0), (0.02, 0.58, 0.48, 1.0))
        teal_mix, _ = mix_color(nt, qh_fac, painted, malachite_lit, blend_type="MIX")

        # Crisp winter snow crests (capped <= 0.90 so snow never blooms out to fog!)
        snow_lit, _ = mix_color(nt, lit_brush, (0.28, 0.48, 0.74, 1.0), (0.88, 0.92, 0.96, 1.0))
        painted, _ = mix_color(nt, snow_cap, teal_mix, snow_lit)

        # Dramatic Sumi-ink mountain cliffs (rich charcoal-black axe-cut strokes + crisp paper snow peaks!)
        ink_cliff, _ = mix_color(nt, lit_brush, (0.02, 0.025, 0.035, 1.0), (0.26, 0.28, 0.32, 1.0))
        ink_col, _ = mix_color(nt, snow_cap, ink_cliff, ink_paper)

    elif mode == "BLOSSOM_TREE":
        # Saturated Crimson Plum / Gold Ginkgo / Pink Blossom with subtle winter snow on upper crowns!
        top_n, _ = math_op(nt, "ADD", sep_n.outputs["Z"], b_off, clamp=True)
        snow_dust, _ = map_r(nt, top_n, 0.58, 0.84, 0.0, 0.58, clamp=True)
        painted, _ = mix_color(nt, snow_dust, painted, (0.90, 0.92, 0.96, 1.0))
        ink_col, _ = mix_color(nt, snow_dust, ink_col, ink_paper)

    elif mode == "ARCH":
        top_n, _ = math_op(nt, "ADD", sep_n.outputs["Z"], b_off, clamp=True)
        snow_top, _ = map_r(nt, top_n, 0.62, 0.82, 0.0, 1.0, clamp=True)
        painted, _ = mix_color(nt, snow_top, painted, (0.86, 0.91, 0.96, 1.0))
        ink_col, _ = mix_color(nt, snow_top, ink_col, ink_paper)

    # Algorithmic Flying-White (飞白) dry-brush paper streaks
    fw_ink_fac, _ = math_op(nt, "MULTIPLY", ctrl.outputs["FlyingWhite"], 0.42)
    ink_fw, _ = mix_color(nt, fw_ink_fac, ink_col, ink_paper)
    paper_shade = (ink_paper[0] * 0.88, ink_paper[1] * 0.86, ink_paper[2] * 0.82, 1.0)
    ink_papered, _ = mix_color(nt, ctrl.outputs["PaperGrain"], paper_shade, ink_fw)
    edge_f, _ = math_op(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], ink_edge_strength)
    ink_final, _ = mix_color(nt, edge_f, ink_papered, ink_dark)

    # Painted side: crisp jewel saturation + subtle flying-white texture + calligraphic dark contour (NO raw sunlight ADD blowout!)
    fw_col_fac, _ = math_op(nt, "MULTIPLY", ctrl.outputs["FlyingWhite"], 0.10)
    painted_fw, _ = mix_color(nt, fw_col_fac, painted, (0.94, 0.93, 0.90, 1.0))
    col_outline, _ = math_op(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], 0.34)
    painted_final, _ = mix_color(nt, col_outline, painted_fw, (0.015, 0.03, 0.08, 1.0))

    if always_colored:
        base_final = painted_final
        gold_s = 0.0
    else:
        base_final, _ = mix_color(nt, ctrl.outputs["ColorMask"], ink_final, painted_final)
        gold_s, _ = math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], gold_rim_strength)

    em_base = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(base_final, em_base.inputs["Color"])
    em_base.inputs["Strength"].default_value = 0.95

    em_gold = nt.nodes.new("ShaderNodeEmission")
    em_gold.inputs["Color"].default_value = (1.0, 0.66, 0.08, 1.0)  # Rich Liquid Gold Edge!
    if isinstance(gold_s, (int, float)):
        em_gold.inputs["Strength"].default_value = float(gold_s)
    else:
        nt.links.new(gold_s, em_gold.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em_base.outputs["Emission"], add_s.inputs[0])
    nt.links.new(em_gold.outputs["Emission"], add_s.inputs[1])
    nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat

def build_canyon_ice_river_material(ctrl_group, always_colored=False):
    """Reflective crystal turquoise-sapphire frozen river with natural hairline fissures & molten gold burst rings!"""
    mat = bpy.data.materials.new("Mat_CanyonIceRiver" + ("_Mini" if always_colored else ""))
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Organic warped Voronoi hairline fissures
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 0.38
    n_warp.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])
    wpos, _ = mix_vector(nt, 0.28, geom.outputs["Position"], n_warp.outputs["Color"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.30
    nt.links.new(wpos, vor.inputs["Vector"])
    cracks, _ = map_r(nt, vor.outputs["Distance"], 0.0, 0.010, 1.0, 0.0, clamp=True)

    n_frost = nt.nodes.new("ShaderNodeTexNoise")
    n_frost.inputs["Scale"].default_value = 0.18
    n_frost.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], n_frost.inputs["Vector"])
    frost, _ = map_r(nt, n_frost.outputs["Fac"], 0.50, 0.78, 0.0, 1.0, clamp=True)

    # Ink mirror ice vs rich jewel sapphire-turquoise river!
    ink_ice, _ = mix_color(nt, frost, (0.76, 0.78, 0.80, 1.0), (0.94, 0.94, 0.91, 1.0))
    ink_ice, _ = mix_color(nt, cracks, ink_ice, (0.18, 0.20, 0.24, 1.0))

    col_ice, _ = mix_color(nt, frost, (0.02, 0.24, 0.48, 1.0), (0.28, 0.72, 0.88, 1.0))
    col_ice, _ = mix_color(nt, cracks, col_ice, (0.75, 0.96, 1.0, 1.0))

    if always_colored:
        base_col = col_ice
    else:
        base_col, _ = mix_color(nt, ctrl.outputs["ColorMask"], ink_ice, col_ice)

    rough, _ = map_r(nt, frost, 0.0, 1.0, 0.03, 0.28, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.33
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.95
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    if not always_colored:
        gold_s, _ = math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 8.5)
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.18, 1.0)
        nt.links.new(gold_s, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def build_emissive_mat(name, color, strength_or_kfs):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    if isinstance(strength_or_kfs, (int, float)):
        em.inputs["Strength"].default_value = float(strength_or_kfs)
    else:
        v = nt.nodes.new("ShaderNodeValue")
        key_val(v.outputs[0], strength_or_kfs)
        nt.links.new(v.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat

# ---------------------------------------------------------------------------
# 3D Canyon World Geometry Builders
# ---------------------------------------------------------------------------
def build_canyon_floor_and_river(col, mat_ground, mat_river):
    # Ground terrain following the 260m winding river
    mesh = bpy.data.meshes.new("CanyonFloorMesh")
    obj = bpy.data.objects.new("CanyonFloor", mesh)
    link_obj(obj, col)

    bm = bmesh.new()
    nx, ny = 84, 150
    y_min, y_max = -20.0, 275.0
    half_w = 72.0
    verts = []
    for iy in range(ny + 1):
        y = y_min + (iy / ny) * (y_max - y_min)
        cx = river_x(y)
        row = []
        for ix in range(nx + 1):
            u = (ix / nx) * 2.0 - 1.0  # -1..+1
            # Denser vertices near riverbank for crisp shoreline!
            x_off = math.copysign(abs(u) ** 1.35, u) * half_w
            x = cx + x_off
            z = canyon_ground_z(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(obj)
    obj.data.materials.append(mat_ground)

    # Winding ribbon frozen river mesh (z = 0.0)
    rmesh = bpy.data.meshes.new("WindingRiverMesh")
    robj = bpy.data.objects.new("WindingRiver", rmesh)
    link_obj(robj, col)
    bm_r = bmesh.new()
    r_rows = []
    for iy in range(130):
        y = y_min + (iy / 129.0) * (y_max - y_min)
        cx = river_x(y)
        r_rows.append([bm_r.verts.new((cx - 10.5 + ix * 3.5, y, 0.0)) for ix in range(7)])
    for iy in range(129):
        for ix in range(6):
            bm_r.faces.new((r_rows[iy][ix], r_rows[iy][ix + 1], r_rows[iy + 1][ix + 1], r_rows[iy + 1][ix]))
    bm_r.to_mesh(rmesh)
    bm_r.free()
    set_smooth(robj)
    robj.data.materials.append(mat_river)
    return obj, robj

def create_mountain_spire_mesh(name, height, base_r, seed, sub_peaks=3):
    """
    True 3D Shan-Shui Mountain Cluster: 1 soaring main jagged peak + 3-4 flanking side peaks!
    Sculpted with vertical axe-cut ridge flutes (斧劈皴) so every peak is unmistakably 3D, never flat cards!
    """
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_peak(ox, oy, h, r, s_id):
        segs = 18
        rings = 10
        ring_verts = []
        for ir in range(rings):
            t_h = ir / float(rings)  # 0 (base) -> 0.9 (near tip)
            z = t_h * h
            # Classic steep Chinese Shan-Shui mountain profile (flared foot, crisp tall spire!)
            rad_t = r * ((1.0 - t_h) ** 0.78)
            row = []
            for iseg in range(segs):
                ang = (iseg / segs) * math.tau
                # Dramatic jagged ridge fins (3-5 crisp vertical ridges per spire)
                ridge = 0.76 + 0.34 * abs(math.cos(ang * 2.5 + s_id)) + 0.16 * math.sin(ang * 5.0 - s_id)
                n_val = noise.noise(Vector((math.cos(ang) * 1.4 + s_id, math.sin(ang) * 1.4, t_h * 2.8)))
                rad = rad_t * ridge * (0.86 + 0.28 * n_val)
                vx = ox + math.cos(ang) * rad
                vy = oy + math.sin(ang) * rad
                row.append(bm.verts.new((vx, vy, z - 1.2)))
            ring_verts.append(row)
        apex = bm.verts.new((ox + rng.uniform(-0.8, 0.8), oy + rng.uniform(-0.8, 0.8), h))
        for ir in range(rings - 1):
            for iseg in range(segs):
                nseg = (iseg + 1) % segs
                bm.faces.new((ring_verts[ir][iseg], ring_verts[ir][nseg], ring_verts[ir + 1][nseg], ring_verts[ir + 1][iseg]))
        for iseg in range(segs):
            nseg = (iseg + 1) % segs
            bm.faces.new((ring_verts[-1][iseg], ring_verts[-1][nseg], apex))

    # Main peak
    add_peak(0.0, 0.0, height, base_r, seed * 0.37)
    # 3-4 flanking sub-peaks clustered organically around base
    for k in range(sub_peaks):
        ang = (k / sub_peaks) * math.tau + rng.uniform(-0.35, 0.35)
        dist = base_r * rng.uniform(0.45, 0.72)
        sh = height * rng.uniform(0.48, 0.74)
        sr = base_r * rng.uniform(0.52, 0.72)
        add_peak(math.cos(ang) * dist, math.sin(ang) * dist, sh, sr, seed * 0.37 + k * 2.1 + 1.3)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh

def build_layered_mountains(col, mat_mtn):
    """Build Near, Mid, and Far 3-layer multi-peak mountain ranges lining the entire 240m winding canyon!"""
    rng = random.Random(202609)
    specs = []
    # Layer 1: Near Canyon Cliffs (dramatic FPV fly-by parallax on both left & right banks!)
    for i, y in enumerate([26, 48, 72, 92, 128, 152, 178, 204]):
        for side in (-1, 1):
            # Alternate offsets so canyon opens/narrows rhythmically without blocking the river!
            lat = (20.5 + rng.uniform(0.0, 5.5)) * side
            x = river_x(y) + lat
            h = rng.uniform(19.0, 30.0)
            r = rng.uniform(10.0, 14.5)
            specs.append((f"Mtn_Near_{i}_{int(side>0)}", x, y, h, r, 3))

    # Layer 2: Mid Soaring Multi-Peak Ranges
    for i, y in enumerate([35, 68, 102, 138, 172, 208, 232]):
        for side in (-1, 1):
            lat = (38.0 + rng.uniform(0.0, 11.0)) * side
            x = river_x(y) + lat
            h = rng.uniform(34.0, 50.0)
            r = rng.uniform(16.0, 22.0)
            specs.append((f"Mtn_Mid_{i}_{int(side>0)}", x, y, h, r, 4))

    # Layer 3: Far Majestic Horizon Peaks framing the V-pass around the Winter Sun at Y_SUN!
    far_peaks = [
        ("Mtn_Far_L2", river_x(240) - 72.0, 245.0, 62.0, 28.0, 4),
        ("Mtn_Far_L1", river_x(250) - 34.0, 255.0, 54.0, 24.0, 4),
        ("Mtn_Far_R1", river_x(250) + 34.0, 252.0, 56.0, 24.0, 4),
        ("Mtn_Far_R2", river_x(240) + 74.0, 242.0, 64.0, 28.0, 4),
    ]
    specs.extend(far_peaks)

    objs = []
    for idx, (mname, x, y, h, r, sp) in enumerate(specs):
        mesh = create_mountain_spire_mesh(mname + "Mesh", h, r, seed=100 + idx * 17, sub_peaks=sp)
        obj = bpy.data.objects.new(mname, mesh)
        obj.location = (x, y, max(0.0, canyon_ground_z(x, y) - 2.0))
        obj.rotation_euler = (0.0, 0.0, rng.uniform(0, math.tau))
        link_obj(obj, col)
        set_smooth(obj)
        obj.data.materials.append(mat_mtn)
        objs.append(obj)
    print(f"Built {len(objs)} true 3D multi-peak mountains (Near/Mid/Far).")
    return objs

def build_snow_stone_arch(col, mat_arch, mat_lantern):
    """Grand curved Chinese Snow-Topped Stone Arch Bridge spanning directly across the canyon river at Y_ARCH!"""
    cx = river_x(Y_ARCH)
    tang = river_tangent(Y_ARCH)
    yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5  # bridge local X spans across river, local Y along river!

    root = bpy.data.objects.new("StoneArch_Root", None)
    root.location = (cx, Y_ARCH, 0.0)
    root.rotation_euler = (0.0, 0.0, yaw)
    link_obj(root, col)

    # Sculpted vaulted masonry arch (inner clear opening: 13m wide x 10.5m tall -> epic FPV fly-through!)
    bm = bmesh.new()
    mesh = bpy.data.meshes.new("StoneArchMesh")
    arch = bpy.data.objects.new("StoneArchBridge", mesh)
    link_obj(arch, col)
    arch.parent = root

    inner_rx = 7.2
    inner_rz = 9.2
    outer_rx = 11.4
    bridge_half_depth = 2.6
    segs = 28

    front_in, front_out, back_in, back_out = [], [], [], []
    for i in range(segs + 1):
        ang = math.pi * (i / segs)  # 0 (right bank) -> pi (left bank)
        ix = math.cos(ang) * inner_rx
        iz = max(-1.5, math.sin(ang) * inner_rz)
        ox = math.cos(ang) * outer_rx
        # Classic arched camelback Chinese bridge roadway deck on top!
        oz = 10.8 + 1.8 * math.sin(ang)
        if i == 0 or i == segs:
            oz = 6.0
        front_in.append(bm.verts.new((ix, -bridge_half_depth, iz)))
        front_out.append(bm.verts.new((ox, -bridge_half_depth, oz)))
        back_in.append(bm.verts.new((ix,  bridge_half_depth, iz)))
        back_out.append(bm.verts.new((ox,  bridge_half_depth, oz)))

    for i in range(segs):
        # Front spandrel wall
        bm.faces.new((front_in[i], front_out[i], front_out[i + 1], front_in[i + 1]))
        # Back spandrel wall
        bm.faces.new((back_in[i + 1], back_out[i + 1], back_out[i], back_in[i]))
        # Underside vaulted arch soffit
        bm.faces.new((front_in[i], front_in[i + 1], back_in[i + 1], back_in[i]))
        # Top snowy camelback roadway deck
        bm.faces.new((front_out[i], back_out[i], back_out[i + 1], front_out[i + 1]))

    # End abutments plunging cleanly into snowbanks
    for side in (-1, 1):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * 5.5 + side * 9.8
            v.co.y = v.co.y * (bridge_half_depth * 2.15)
            v.co.z = v.co.z * 9.5 + 3.0

    bm.to_mesh(mesh)
    bm.free()
    arch.modifiers.new("Bevel", "BEVEL").width = 0.08
    set_smooth(arch)
    arch.data.materials.append(mat_arch)

    # Hanging glowing red-gold lanterns under the arch portal + bridge parapet pillars!
    for side in (-5.0, 5.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.45, location=(side, -bridge_half_depth - 0.1, 6.4))
        lan = bpy.context.active_object
        lan.scale = (0.85, 0.85, 1.35)
        lan.name = f"ArchLantern_{int(side>0)}"
        link_obj(lan, col)
        lan.parent = root
        set_smooth(lan)
        lan.data.materials.append(mat_lantern)
    return root

def build_ink_droplet_and_splash(col, mat_drop, mat_ring):
    """
    Opening Hero Beat (Frames 1..55):
    A luminous multi-color ink-crystal droplet falls from the sky into the B&W frozen river,
    exploding at Frame F_SPLASH into 3D expanding golden splash rings!
    """
    bm = bmesh.new()
    mesh = bpy.data.meshes.new("InkDropMesh")
    drop = bpy.data.objects.new("HeroInkDroplet", mesh)
    link_obj(drop, col)

    # Classic sculptural teardrop profile!
    segs = 20
    rings = 14
    r_verts = []
    for ir in range(1, rings):
        u = ir / float(rings)  # 0 (bottom tip) -> 1 (top point)
        z = (u - 0.35) * 1.45
        rad = 0.42 * math.sin(u * math.pi) * ((1.0 - u) ** 0.45)
        r_verts.append([bm.verts.new((math.cos(a) * rad, math.sin(a) * rad, z)) for a in [j * math.tau / segs for j in range(segs)]])
    bot = bm.verts.new((0, 0, -0.52))
    top = bm.verts.new((0, 0, 1.05))
    for j in range(segs):
        nj = (j + 1) % segs
        bm.faces.new((bot, r_verts[0][nj], r_verts[0][j]))
        bm.faces.new((r_verts[-1][j], r_verts[-1][nj], top))
    for ir in range(len(r_verts) - 1):
        for j in range(segs):
            nj = (j + 1) % segs
            bm.faces.new((r_verts[ir][j], r_verts[ir][nj], r_verts[ir + 1][nj], r_verts[ir + 1][j]))
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(drop)
    drop.data.materials.append(mat_drop)

    sx = river_x(Y_SPLASH)
    # Gravity fall into exact splash point at Frame F_SPLASH!
    for f in range(1, F_SPLASH + 4):
        u = min(1.0, (f - 1) / max(1.0, (F_SPLASH - 1)))
        z = 11.5 * (1.0 - u * u) + 0.15
        stretch = 1.0 + 0.45 * u
        drop.location = (sx, Y_SPLASH, z)
        drop.scale = (1.0 / math.sqrt(stretch), 1.0 / math.sqrt(stretch), stretch)
        drop.keyframe_insert(data_path="location", frame=f)
        drop.keyframe_insert(data_path="scale", frame=f)
    # Disappear right after hitting the ice!
    drop.hide_render = False
    drop.keyframe_insert(data_path="hide_render", frame=1)
    drop.hide_render = False
    drop.keyframe_insert(data_path="hide_render", frame=F_SPLASH)
    drop.hide_render = True
    drop.keyframe_insert(data_path="hide_render", frame=F_SPLASH + 1)

    # Expanding 3D Molten-Gold Splash Shockwave Rings erupting on impact!
    for ri, delay in enumerate((0, 4, 9)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=12, major_radius=1.0, minor_radius=0.065,
            location=(sx, Y_SPLASH, 0.14 + ri * 0.04)
        )
        ring = bpy.context.active_object
        ring.name = f"SplashGoldRing_{ri}"
        link_obj(ring, col)
        set_smooth(ring)
        ring.data.materials.append(mat_ring)

        f0 = F_SPLASH + delay
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=1)
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=max(1, f0 - 1))
        ring.hide_render = False
        ring.keyframe_insert(data_path="hide_render", frame=f0)
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=f0 + 36)

        for df, sc, zs in [(0, 0.3, 2.0), (8, 6.5, 1.4), (18, 16.0, 0.8), (35, 28.0, 0.2)]:
            ring.scale = (sc, sc, zs)
            ring.keyframe_insert(data_path="scale", frame=f0 + df)

def build_blossom_tree_prototype(name, mat_trunk, mat_canopy, seed=1):
    """Sculpted winter blossom tree (gnarled ink-painted branching trunk + lush snow-dusted blossom cloud clusters!)"""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Tapered slightly curved main trunk (material 0)
    segs = 7
    levels = 6
    rings = []
    cx, cy = 0.0, 0.0
    for il in range(levels):
        t = il / (levels - 1)
        z = t * 3.8
        cx += rng.uniform(-0.18, 0.18) * t
        cy += rng.uniform(-0.18, 0.18) * t
        r = 0.24 * (1.0 - 0.72 * t)
        rings.append([bm.verts.new((cx + math.cos(a) * r, cy + math.sin(a) * r, z)) for a in [j * math.tau / segs for j in range(segs)]])
    for il in range(levels - 1):
        for j in range(segs):
            nj = (j + 1) % segs
            f = bm.faces.new((rings[il][j], rings[il][nj], rings[il + 1][nj], rings[il + 1][j]))
            f.material_index = 0

    # Organic clustered foliage/blossom canopy puffs (material 1)
    clusters = [
        (cx, cy, 4.4, 1.75),
        (cx + 1.15, cy + 0.55, 3.65, 1.35),
        (cx - 1.10, cy + 0.45, 3.85, 1.40),
        (cx + 0.45, cy - 1.15, 3.55, 1.30),
        (cx - 0.65, cy - 0.90, 4.10, 1.25),
        (cx + 0.20, cy + 0.30, 5.15, 1.20),
    ]
    for ox, oy, oz, rad in clusters:
        prev = set(bm.faces)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in res["verts"]:
            # Organic painterly irregular silhouette
            nv = noise.noise(Vector((v.co.x * 0.9 + ox, v.co.y * 0.9 + oy, v.co.z * 0.9 + seed)))
            v.co.x = v.co.x * (1.05 + 0.28 * nv) + ox
            v.co.y = v.co.y * (1.05 + 0.28 * nv) + oy
            v.co.z = v.co.z * (0.72 + 0.22 * nv) + oz
        for f in set(bm.faces) - prev:
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_canopy)
    return mesh

def scatter_vibrant_winter_trees(col, mesh_plum, mesh_ginkgo, mesh_pink):
    """Line both canyon riverbanks with Crimson Plum, Golden Ginkgo, and Peach-Pink Snow Trees (clear of center channel!)"""
    rng = random.Random(8888)
    count = 0

    # Hero dense groves placed RIGHT at the drum-beat burst zones for maximum visual punch!
    groves = [
        # (y_center, side, mesh, num, spread_y)
        (Y_PLUM1,  -1, mesh_plum,   10, 14.0),   # Burst 1: Left bank blazing 朱砂红梅!
        (Y_PLUM1 + 12, 1, mesh_plum, 6, 12.0),
        (Y_PEAK2,  -1, mesh_pink,    6, 12.0),
        (Y_ARCH - 10, -1, mesh_plum, 5,  8.0),   # Framing arch approach!
        (Y_ARCH - 10,  1, mesh_ginkgo, 5, 8.0),
        (Y_GINKGO, -1, mesh_ginkgo, 11, 15.0),   # Burst 4: Left bank blazing 鎏金银杏!
        (Y_GINKGO + 8, 1, mesh_plum, 6, 12.0),
        (Y_PINK,    1, mesh_pink,   11, 15.0),   # Burst 5: Right bank 绯霞桃粉雪樱!
        (Y_PINK + 8, -1, mesh_ginkgo, 6, 12.0),
        (Y_CLIMAX, -1, mesh_plum,    7, 16.0),
        (Y_CLIMAX,  1, mesh_ginkgo,  7, 16.0),
    ]

    for yc, side, tmesh, num, sp_y in groves:
        for k in range(num):
            y = yc + rng.uniform(-sp_y, sp_y)
            # Keep clear of arch abutments (Y_ARCH ± 4)
            if abs(y - Y_ARCH) < 4.5:
                continue
            lat = rng.uniform(7.8, 18.5) * side
            x = river_x(y) + lat
            z = canyon_ground_z(x, y)
            o = bpy.data.objects.new(f"WinterTree_{count}", tmesh)
            s = rng.uniform(0.82, 1.48)
            o.location = (x, y, z - 0.25)
            o.scale = (s, s, s * rng.uniform(0.92, 1.24))
            o.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(0, math.tau))
            link_obj(o, col)
            count += 1
    print(f"Scattered {count} high-contrast Crimson/Gold/Pink snow trees.")

def build_river_boats(col, mat_wood, mat_snow, mat_lantern):
    """Two graceful traditional winter boats moored near the banks (never blocking center FPV line!)"""
    for idx, (y_b, side_off) in enumerate([(62.0, 3.6), (146.0, -3.8)]):
        cx = river_x(y_b) + side_off
        tang = river_tangent(y_b)
        yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5 + (0.18 if idx == 0 else -0.22)

        root = bpy.data.objects.new(f"RiverBoat_{idx}", None)
        root.location = (cx, y_b, 0.06)
        root.rotation_euler = (0.0, 0.0, yaw)
        link_obj(root, col)

        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"BoatHullM_{idx}")
        hull = bpy.data.objects.new(f"BoatHull_{idx}", mesh)
        link_obj(hull, col)
        hull.parent = root
        rings = []
        for i in range(15):
            u = i / 14.0
            yy = (u - 0.5) * 4.4
            wp = math.sin(u * math.pi) ** 0.72
            w = 0.85 * wp + 0.04
            rock = 0.45 * ((u - 0.48) * 2.0) ** 2
            d = 0.42 * (0.45 + 0.55 * wp)
            pts = [(-w, yy, rock + d), (-w * 0.6, yy, rock), (w * 0.6, yy, rock), (w, yy, rock + d)]
            rings.append([bm.verts.new(p) for p in pts])
        for i in range(14):
            for j in range(3):
                bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))
        bm.to_mesh(mesh)
        bm.free()
        hull.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.08
        set_smooth(hull)
        hull.data.materials.append(mat_wood)

        # Snow canopy
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.72, depth=1.7, location=(0.0, -0.1, 0.62))
        can = bpy.context.active_object
        can.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        can.scale = (1.0, 0.85, 1.0)
        can.name = f"BoatCanopy_{idx}"
        link_obj(can, col)
        can.parent = root
        set_smooth(can)
        can.data.materials.append(mat_snow)

        # Red-gold bow lantern
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.22, location=(0.0, 1.85, 1.25))
        lan = bpy.context.active_object
        lan.name = f"BoatLantern_{idx}"
        link_obj(lan, col)
        lan.parent = root
        lan.data.materials.append(mat_lantern)

def build_winter_sun_and_flash(col, cam_obj):
    """Blazing Crimson-Gold Winter Sun at canyon exit + smooth golden solar flash bridging into Desk Scroll reveal!"""
    sx = river_x(248.0)
    sun_pos = Vector((sx, Y_SUN, 32.0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=13.5, location=sun_pos)
    sun_orb = bpy.context.active_object
    sun_orb.name = "HeroWinterSun"
    link_obj(sun_orb, col)
    set_smooth(sun_orb)
    sun_orb.visible_shadow = False

    mat_sun = build_emissive_mat(
        "Mat_HeroSun", (1.0, 0.62, 0.16, 1.0),
        [(1, 0.0), (F_CLIMAX - 4, 0.0), (F_CLIMAX + 10, 14.0), (F_SUN_CUT - 10, 32.0), (F_SUN_CUT, 65.0), (TOTAL_FRAMES, 20.0)]
    )
    sun_orb.data.materials.append(mat_sun)

    # Outer golden solar halo ring
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=21.0, location=sun_pos)
    halo = bpy.context.active_object
    halo.name = "HeroSunHalo"
    link_obj(halo, col)
    set_smooth(halo)
    halo.visible_shadow = False
    mat_halo = bpy.data.materials.new("Mat_SunHalo")
    nt = mat_halo.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    inv, _ = math_op(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], clamp=True)
    soft, _ = math_op(nt, "POWER", inv, 2.2)
    v_h = nt.nodes.new("ShaderNodeValue")
    key_val(v_h.outputs[0], [(1, 0.0), (F_CLIMAX - 2, 0.0), (F_CLIMAX + 15, 0.65), (F_SUN_CUT - 4, 1.0), (TOTAL_FRAMES, 0.6)])
    a_h, _ = math_op(nt, "MULTIPLY", soft, v_h.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.72, 0.28, 1.0)
    em.inputs["Strength"].default_value = 9.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_h, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1])
    nt.links.new(em.outputs["Emission"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat_halo, "surface_render_method"):
        mat_halo.surface_render_method = "BLENDED"
    halo.data.materials.append(mat_halo)

    # Camera-parented seamless Golden Sun-Flash veil (peaks at F_SUN_CUT = Frame 349 for silky magical transition!)
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.0, 0.0, -0.55))
    veil = bpy.context.active_object
    veil.name = "SunFlashVeil"
    link_obj(veil, col)
    veil.parent = cam_obj
    veil.visible_shadow = False

    mat_v = bpy.data.materials.new("Mat_SunFlashVeil")
    ntv = mat_v.node_tree
    ntv.nodes.clear()
    outv = ntv.nodes.new("ShaderNodeOutputMaterial")
    vv = ntv.nodes.new("ShaderNodeValue")
    key_val(vv.outputs[0], [
        (1, 0.0),
        (F_SUN_CUT - 18, 0.0),
        (F_SUN_CUT - 5, 0.65),
        (F_SUN_CUT, 1.0),       # peak blazing warm gold-white flash right at transition cut!
        (F_SUN_CUT + 12, 0.0),  # smoothly clears to reveal Desk Scroll!
        (TOTAL_FRAMES, 0.0),
    ])
    emv = ntv.nodes.new("ShaderNodeEmission")
    emv.inputs["Color"].default_value = (1.0, 0.90, 0.65, 1.0)
    emv.inputs["Strength"].default_value = 6.0
    trv = ntv.nodes.new("ShaderNodeBsdfTransparent")
    msv = ntv.nodes.new("ShaderNodeMixShader")
    ntv.links.new(vv.outputs[0], msv.inputs["Fac"])
    ntv.links.new(trv.outputs["BSDF"], msv.inputs[1])
    ntv.links.new(emv.outputs["Emission"], msv.inputs[2])
    ntv.links.new(msv.outputs["Shader"], outv.inputs["Surface"])
    if hasattr(mat_v, "surface_render_method"):
        mat_v.surface_render_method = "BLENDED"
    veil.data.materials.append(mat_v)
    return sun_pos

def build_blizzard_snowfall(col, ctrl_group):
    """3,600 crisp 3D wind-swept snowflakes along the 240m canyon (NO Z-wrap -> ZERO vertical streak artifacts!)"""
    mat_fl = bpy.data.materials.new("Mat_CanyonSnowflake")
    nt = mat_fl.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group

    # Subtle grey-white flakes against Xuan sky -> bright golden/ice-white blizzard in color mode!
    c_fl, _ = mix_color(nt, ctrl.outputs["ColorMask"], (0.35, 0.37, 0.40, 1.0), (1.0, 0.98, 0.95, 1.0))
    c_g, _ = mix_color(nt, ctrl.outputs["GoldRim"], c_fl, (1.0, 0.82, 0.30, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_g, em.inputs["Color"])
    s_em, _ = map_r(nt, ctrl.outputs["ColorMask"], 0.0, 1.0, 0.85, 2.8, clamp=True)
    nt.links.new(s_em, em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(202655)
    for li in range(12):
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"CanyonSnowM_{li}")
        obj = bpy.data.objects.new(f"CanyonSnow_{li}", mesh)
        link_obj(obj, col)
        for _ in range(300):
            yy = rng.uniform(-5.0, 245.0)
            xx = river_x(yy) + rng.uniform(-28.0, 28.0)
            zz = rng.uniform(0.5, 48.0)
            r = rng.uniform(0.032, 0.085)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            for v in res["verts"]:
                v.co += Vector((xx, yy, zz))
        bm.to_mesh(mesh)
        bm.free()
        obj.data.materials.append(mat_fl)

        fall_s = rng.uniform(0.035, 0.072)
        wind_x = rng.uniform(0.025, 0.065) * (1 if li % 2 == 0 else -0.6)
        phase = rng.uniform(0, math.tau)
        za, xa = 0.0, 0.0
        for f in range(1, F_SUN_CUT + 10, 5):
            mult = 1.75 if f >= F_CLIMAX else (1.25 if f >= F_SPLASH else 0.60)
            za -= fall_s * 5.0 * mult
            xa += wind_x * 5.0 * mult
            obj.location = (xa + math.sin(f * 0.05 + phase) * 0.9, math.cos(f * 0.04 + phase) * 0.7, za)
            obj.keyframe_insert(data_path="location", frame=f)

# ---------------------------------------------------------------------------
# ZONE B: THE GRAND TWIST — Artist's Walnut Desk + Living 3D Scroll Painting!
# ---------------------------------------------------------------------------
def build_desk_scroll_finale(col, ctrl_group):
    """
    Located at DESK_ORIGIN = (0, -320, 0).
    When camera emerges from the blazing Sun at Frame 349 and pulls back, it reveals:
      - Rich dark walnut wood studio desk
      - Silk-brocade bordered Xuan-paper Chinese scroll painting (4.2m x 2.2m) with wooden scroll rollers & jade caps
      - INSIDE the scroll painting: a TRUE 3D sculpted miniature painted winter canyon relief (Qinglv/Sapphire peaks,
        winding turquoise river, crimson plum & golden ginkgo snow trees, tiny stone arch, blazing painted sun)
        with rising golden dust/snow sparkles lifting magically off the paper!
      - Surrounding studio props: wooden brush rest + 2 calligraphy brushes dipped in teal & crimson,
        glossy black carved inkstone (砚台), 3 ceramic pigment dishes (青绿 / 朱砂红 / 鎏金), warm studio key lamp!
    """
    ox, oy, oz = DESK_ORIGIN.x, DESK_ORIGIN.y, DESK_ORIGIN.z
    root = bpy.data.objects.new("DeskFinale_Root", None)
    root.location = (ox, oy, oz)
    link_obj(root, col)

    # Rich walnut wood desk material
    mat_walnut = bpy.data.materials.new("Mat_WalnutDesk")
    nt = mat_walnut.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 8.5, 1.0)
    nt.links.new(tex_c.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value = 3.5
    nw.inputs["Detail"].default_value = 8.0
    nw.inputs["Distortion"].default_value = 1.2
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    rw = nt.nodes.new("ShaderNodeValToRGB")
    rw.color_ramp.elements[0].color = (0.045, 0.022, 0.012, 1.0)
    rw.color_ramp.elements[1].color = (0.14, 0.072, 0.038, 1.0)
    nt.links.new(nw.outputs["Fac"], rw.inputs["Fac"])
    nt.links.new(rw.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45

    def simple_bsdf(mname, col_rgba, rough=0.4, metal=0.0, em_col=None, em_s=0.0):
        m = bpy.data.materials.new(mname)
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = col_rgba
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if em_col and em_s > 0:
            b.inputs["Emission Color"].default_value = em_col
            b.inputs["Emission Strength"].default_value = em_s
        return m

    mat_silk   = simple_bsdf("Mat_ScrollSilk", (0.58, 0.48, 0.32, 1.0), rough=0.72)
    # Rich antique Xuan-paper scroll canvas with painted twilight-gold & blue watercolor sky wash!
    mat_paper  = bpy.data.materials.new("Mat_ScrollPaper")
    ntp = mat_paper.node_tree
    bsdf_p = ntp.nodes.get("Principled BSDF")
    tcp = ntp.nodes.new("ShaderNodeTexCoord")
    sepp = ntp.nodes.new("ShaderNodeSeparateXYZ")
    ntp.links.new(tcp.outputs["Generated"], sepp.inputs["Vector"])
    np_g = ntp.nodes.new("ShaderNodeTexNoise")
    np_g.inputs["Scale"].default_value = 9.0
    np_g.inputs["Detail"].default_value = 8.0
    ntp.links.new(tcp.outputs["Generated"], np_g.inputs["Vector"])
    # Watercolor sky wash from warm antique paper bottom -> golden-sunset mid -> soft indigo twilight top!
    rp = ntp.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.15
    rp.color_ramp.elements[0].color = (0.76, 0.71, 0.59, 1.0)
    rp.color_ramp.elements[1].position = 0.92
    rp.color_ramp.elements[1].color = (0.14, 0.25, 0.42, 1.0)
    ep1 = rp.color_ramp.elements.new(0.58)
    ep1.color = (0.82, 0.64, 0.42, 1.0)
    ntp.links.new(sepp.outputs["Y"], rp.inputs["Fac"])
    p_tex, _ = mix_color(ntp, 0.18, rp.outputs["Color"], np_g.outputs["Color"], blend_type="MULTIPLY")
    ntp.links.new(p_tex, bsdf_p.inputs["Base Color"])
    bsdf_p.inputs["Roughness"].default_value = 0.92

    mat_roller = simple_bsdf("Mat_ScrollRoller", (0.09, 0.035, 0.015, 1.0), rough=0.22)
    mat_jade   = simple_bsdf("Mat_ScrollJade", (0.08, 0.48, 0.38, 1.0), rough=0.14)
    mat_seal   = simple_bsdf("Mat_RedSealStamp", (0.75, 0.06, 0.06, 1.0), rough=0.65)
    mat_inkst  = simple_bsdf("Mat_Inkstone", (0.03, 0.035, 0.045, 1.0), rough=0.28)
    mat_inkliq = simple_bsdf("Mat_LiquidInk", (0.008, 0.01, 0.014, 1.0), rough=0.02)
    mat_porc   = simple_bsdf("Mat_PorcelainDish", (0.86, 0.84, 0.78, 1.0), rough=0.16)
    mat_bamboo = simple_bsdf("Mat_BrushBamboo", (0.42, 0.26, 0.10, 1.0), rough=0.35)

    mat_pig_teal = simple_bsdf("Mat_PigmentTeal", (0.02, 0.52, 0.48, 1.0), rough=0.12, em_col=(0.04, 0.68, 0.62, 1.0), em_s=0.45)
    mat_pig_red  = simple_bsdf("Mat_PigmentRed",  (0.82, 0.06, 0.08, 1.0), rough=0.12, em_col=(0.95, 0.14, 0.16, 1.0), em_s=0.45)
    mat_pig_gold = simple_bsdf("Mat_PigmentGold", (0.95, 0.66, 0.10, 1.0), rough=0.10, metal=0.75, em_col=(1.0, 0.72, 0.14, 1.0), em_s=0.65)

    # 1. Rich Dark Walnut Desk Surface
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.15))
    desk = bpy.context.active_object
    desk.scale = (16.0, 10.0, 0.30)
    desk.name = "WalnutDesk"
    link_obj(desk, col)
    desk.parent = root
    desk.data.materials.append(mat_walnut)

    # 2. Chinese Handscroll Mounting (Silk Brocade Border + Painted Xuan Paper + Wooden Rollers + Red Artist Seal!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.012))
    silk = bpy.context.active_object
    silk.scale = (4.2, 2.38, 0.024)
    silk.name = "ScrollSilkMount"
    link_obj(silk, col)
    silk.parent = root
    silk.data.materials.append(mat_silk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.026))
    canvas = bpy.context.active_object
    canvas.scale = (3.55, 1.92, 0.012)
    canvas.name = "ScrollCanvas"
    link_obj(canvas, col)
    canvas.parent = root
    canvas.data.materials.append(mat_paper)

    # Red Artist's Chop Stamp (朱文印章) in top-left corner of scroll!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.55, 0.75, 0.034))
    seal = bpy.context.active_object
    seal.scale = (0.14, 0.14, 0.004)
    seal.name = "ArtistSealStamp"
    link_obj(seal, col)
    seal.parent = root
    seal.data.materials.append(mat_seal)

    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.082, depth=2.55, location=(side * 2.14, 0.0, 0.082))
        rol = bpy.context.active_object
        rol.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        rol.name = f"ScrollRoller_{int(side>0)}"
        link_obj(rol, col)
        rol.parent = root
        set_smooth(rol)
        rol.data.materials.append(mat_roller)
        for end_y in (-1.34, 1.34):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.065, depth=0.16, location=(side * 2.14, end_y, 0.082))
            cap = bpy.context.active_object
            cap.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
            cap.name = f"ScrollJadeCap_{int(side>0)}_{int(end_y>0)}"
            link_obj(cap, col)
            cap.parent = root
            set_smooth(cap)
            cap.data.materials.append(mat_jade)

    # 3. LIVING 3D BAS-RELIEF PAINTED WINTER CANYON RIGHT ON THE SCROLL!
    mini_mtn_mat = build_mineral_ink_material(
        "Mat_MiniMtn", ctrl_group,
        lit_color=(0.02, 0.54, 0.46, 1.0), mid_color=(0.015, 0.22, 0.56, 1.0), shadow_color=(0.008, 0.05, 0.26, 1.0),
        mode="MOUNTAIN_QINGLV", always_colored=True,
    )
    mini_river_mat = build_canyon_ice_river_material(ctrl_group, always_colored=True)
    mini_wood_mat = simple_bsdf("Mat_MiniWood", (0.16, 0.07, 0.03, 1.0), rough=0.8)
    mini_plum_mat = simple_bsdf("Mat_MiniPlum", (0.85, 0.05, 0.08, 1.0), rough=0.55)
    mini_gold_mat = simple_bsdf("Mat_MiniGold", (0.96, 0.62, 0.04, 1.0), rough=0.45)
    mini_pink_mat = simple_bsdf("Mat_MiniPink", (0.92, 0.22, 0.42, 1.0), rough=0.55)
    mini_arch_mat = simple_bsdf("Mat_MiniArch", (0.18, 0.44, 0.46, 1.0), rough=0.6)
    mini_sun_mat  = build_emissive_mat("Mat_MiniSun", (1.0, 0.55, 0.12, 1.0), 3.8)

    bm_mr = bmesh.new()
    mrm = bpy.data.meshes.new("MiniRiverMesh")
    mro = bpy.data.objects.new("MiniRiver", mrm)
    link_obj(mro, col)
    mro.parent = root
    r_pts = []
    for i in range(42):
        u = i / 41.0
        px = -1.62 + u * 3.24
        py = 0.24 * math.sin(u * math.pi * 2.2) - 0.14
        w = 0.19 + 0.04 * math.sin(u * math.pi)
        r_pts.append((bm_mr.verts.new((px, py - w, 0.036)), bm_mr.verts.new((px, py + w, 0.036))))
    for i in range(41):
        bm_mr.faces.new((r_pts[i][0], r_pts[i + 1][0], r_pts[i + 1][1], r_pts[i][1]))
    bm_mr.to_mesh(mrm)
    bm_mr.free()
    mro.data.materials.append(mini_river_mat)

    rng_m = random.Random(555)
    mini_peak_coords = [
        (-1.26,  0.46, 0.32, 0.36), (-0.68,  0.56, 0.42, 0.40), (-0.08,  0.52, 0.36, 0.38),
        ( 0.52,  0.58, 0.44, 0.42), ( 1.18,  0.46, 0.34, 0.36),
        (-1.18, -0.54, 0.20, 0.30), (-0.32, -0.56, 0.24, 0.32), ( 0.68, -0.52, 0.22, 0.30),
    ]
    for pi, (px, py, ph, pr) in enumerate(mini_peak_coords):
        pm = create_mountain_spire_mesh(f"MiniPeakM_{pi}", ph * 14.0, pr * 14.0, seed=900 + pi * 11, sub_peaks=3)
        po = bpy.data.objects.new(f"MiniPeak_{pi}", pm)
        po.location = (px, py, 0.032)
        po.scale = (1.0 / 14.0, 1.0 / 14.0, 1.0 / 14.0)
        link_obj(po, col)
        po.parent = root
        set_smooth(po)
        po.data.materials.append(mini_mtn_mat)

    # Miniature arched bridge across the scroll river
    bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=8, major_radius=0.21, minor_radius=0.038, location=(-0.05, -0.10, 0.04))
    ma = bpy.context.active_object
    ma.rotation_euler = (math.pi * 0.5, 0.0, 0.12)
    ma.scale = (1.0, 0.8, 0.9)
    ma.name = "MiniArch"
    link_obj(ma, col)
    ma.parent = root
    ma.data.materials.append(mini_arch_mat)

    # Blazing crimson-gold sun hovering softly above the miniature valley horizon!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.14, location=(1.15, 0.64, 0.22))
    msun = bpy.context.active_object
    msun.scale = (1.0, 0.35, 1.0)
    msun.name = "MiniPaintedSun"
    link_obj(msun, col)
    msun.parent = root
    set_smooth(msun)
    msun.data.materials.append(mini_sun_mat)

    # REAL miniature sculpted Crimson Plum / Gold Ginkgo / Pink Blossom trees (using real multi-cluster tree geometry!)
    mt_plum = build_blossom_tree_prototype("MiniTreeP_Plum", mini_wood_mat, mini_plum_mat, seed=71)
    mt_gold = build_blossom_tree_prototype("MiniTreeP_Gold", mini_wood_mat, mini_gold_mat, seed=72)
    mt_pink = build_blossom_tree_prototype("MiniTreeP_Pink", mini_wood_mat, mini_pink_mat, seed=73)
    mt_protos = [mt_plum, mt_gold, mt_pink]
    for ti in range(32):
        u = rng_m.uniform(0.08, 0.92)
        px = -1.62 + u * 3.24
        py_r = 0.24 * math.sin(u * math.pi * 2.2) - 0.14
        py = py_r + rng_m.choice((-1, 1)) * rng_m.uniform(0.22, 0.42)
        tb = bpy.data.objects.new(f"MiniRealTree_{ti}", mt_protos[ti % 3])
        sc = rng_m.uniform(0.022, 0.036)
        tb.location = (px, py, 0.032)
        tb.scale = (sc, sc, sc * 1.15)
        tb.rotation_euler = (0.0, 0.0, rng_m.uniform(0, math.tau))
        link_obj(tb, col)
        tb.parent = root

    # Fine delicate golden snow embers rising gently off the scroll!
    bm_sp = bmesh.new()
    spm = bpy.data.meshes.new("ScrollSparklesMesh")
    spo = bpy.data.objects.new("ScrollSparkles", spm)
    link_obj(spo, col)
    spo.parent = root
    for _ in range(95):
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=rng_m.uniform(0.005, 0.011))
        pt = Vector((rng_m.uniform(-1.7, 1.7), rng_m.uniform(-0.85, 0.85), rng_m.uniform(0.08, 0.85)))
        for v in res["verts"]:
            v.co += pt
    bm_sp.to_mesh(spm)
    bm_sp.free()
    spo.data.materials.append(build_emissive_mat("Mat_ScrollSparkle", (1.0, 0.82, 0.38, 1.0), 3.6))
    spo.location = (0.0, 0.0, -0.04)
    spo.keyframe_insert(data_path="location", frame=F_SUN_CUT)
    spo.location = (0.10, 0.04, 0.32)
    spo.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)

    # 4. Studio Props TUCKED CLOSE beside the scroll rollers so ALL appear inside the 16:9 cinema frame!
    # Carved Inkstone (Right-top beside roller)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.68, 0.52, 0.055))
    inks = bpy.context.active_object
    inks.scale = (0.55, 0.78, 0.11)
    inks.rotation_euler = (0.0, 0.0, -0.15)
    inks.name = "DeskInkstone"
    link_obj(inks, col)
    inks.parent = root
    inks.modifiers.new("Bevel", "BEVEL").width = 0.02
    inks.data.materials.append(mat_inkst)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.02, location=(2.68, 0.58, 0.112))
    inkp = bpy.context.active_object
    inkp.name = "DeskInkPool"
    link_obj(inkp, col)
    inkp.parent = root
    inkp.data.materials.append(mat_inkliq)

    # 3 Ceramic Pigment Dishes (青绿 / 朱砂红 / 鎏金) right next to the scroll!
    for di, (dx, dy, pmat) in enumerate([
        (2.62, -0.25, mat_pig_teal),
        (3.05, -0.52, mat_pig_red),
        (2.58, -0.82, mat_pig_gold),
    ]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.19, depth=0.065, location=(dx, dy, 0.032))
        dish = bpy.context.active_object
        dish.name = f"PigmentDish_{di}"
        link_obj(dish, col)
        dish.parent = root
        set_smooth(dish)
        dish.data.materials.append(mat_porc)

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.15, depth=0.02, location=(dx, dy, 0.062))
        pig = bpy.context.active_object
        pig.name = f"PigmentFill_{di}"
        link_obj(pig, col)
        pig.parent = root
        set_smooth(pig)
        pig.data.materials.append(pmat)

    # 2 Calligraphy Brushes resting beside left roller!
    for bi, (bx, by, rot_z, tip_mat) in enumerate([
        (-2.55, -0.35, 0.28, mat_pig_teal),
        (-2.88, -0.10, 0.08, mat_pig_red),
    ]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.036, depth=1.45, location=(bx, by, 0.045))
        handle = bpy.context.active_object
        handle.rotation_euler = (math.pi * 0.5, 0.0, rot_z)
        handle.name = f"BrushHandle_{bi}"
        link_obj(handle, col)
        handle.parent = root
        set_smooth(handle)
        handle.data.materials.append(mat_bamboo)

        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.045, radius2=0.004, depth=0.32, location=(bx - math.sin(rot_z) * 0.86, by + math.cos(rot_z) * 0.86, 0.045))
        tip = bpy.context.active_object
        tip.rotation_euler = (-math.pi * 0.5, 0.0, rot_z)
        tip.name = f"BrushTip_{bi}"
        link_obj(tip, col)
        tip.parent = root
        set_smooth(tip)
        tip.data.materials.append(tip_mat)

    # Moody Warm Studio Raking Desk Lighting (DISK softbox + no harsh rectangle glare on walnut wood!)
    dl1 = bpy.data.lights.new("DeskKeyLight", type="AREA")
    dl1.shape = "DISK"
    dl1.energy = 135.0
    dl1.color = (1.0, 0.80, 0.54)
    dl1.size = 3.2
    dlo1 = bpy.data.objects.new("DeskKeyLight", dl1)
    dlo1.location = (ox + 2.4, oy - 1.4, oz + 3.2)
    dlo1.rotation_euler = (math.radians(24), math.radians(34), 0.0)
    link_obj(dlo1, col)

    dl2 = bpy.data.lights.new("DeskRimLight", type="AREA")
    dl2.shape = "DISK"
    dl2.energy = 62.0
    dl2.color = (0.36, 0.72, 1.0)
    dl2.size = 4.2
    dlo2 = bpy.data.objects.new("DeskRimLight", dl2)
    dlo2.location = (ox - 2.8, oy + 2.2, oz + 3.0)
    dlo2.rotation_euler = (math.radians(-30), math.radians(-34), 0.0)
    dlo2.visible_glossy = False
    link_obj(dlo2, col)

# ---------------------------------------------------------------------------
# World Sky (Xuan-Paper White -> Rich Jewel Twilight-Gold Dawn -> Dark Cozy Studio)
# ---------------------------------------------------------------------------
def setup_world_and_lights(col):
    world = bpy.data.worlds.new("EpicWinterWorld")
    bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Sky transition 0 = crisp Xuan-paper ink sky -> 1 = epic turquoise-indigo-golden twilight -> 2 = moody desk studio
    v_col = nt.nodes.new("ShaderNodeValue")
    key_val(v_col.outputs[0], [
        (1, 0.0),
        (F_SPLASH - 1, 0.0),
        (F_SPLASH + 28, 0.62),
        (F_CLIMAX - 2, 0.78),
        (F_CLIMAX + 18, 1.0),
        (F_SUN_CUT - 1, 1.0),
        (F_SUN_CUT, 1.0),
    ])
    v_desk = nt.nodes.new("ShaderNodeValue")
    key_val(v_desk.outputs[0], [
        (1, 0.0),
        (F_SUN_CUT - 1, 0.0),
        (F_SUN_CUT, 1.0),
        (TOTAL_FRAMES, 1.0),
    ])

    # Pure Xuan-paper sky (bright ivory horizon -> cool paper silver zenith)
    ink_sky, _ = mix_color(nt, sep.outputs["Z"], (0.97, 0.95, 0.90, 1.0), (0.82, 0.84, 0.86, 1.0))

    # Dramatic winter sunset-aurora sky (warm molten-gold horizon -> rich peacock-blue -> deep sapphire zenith!)
    twi_r = nt.nodes.new("ShaderNodeValToRGB")
    twi_r.color_ramp.elements[0].position = 0.0
    twi_r.color_ramp.elements[0].color = (0.92, 0.48, 0.18, 1.0)
    twi_r.color_ramp.elements[1].position = 0.48
    twi_r.color_ramp.elements[1].color = (0.015, 0.055, 0.18, 1.0)
    e1 = twi_r.color_ramp.elements.new(0.11)
    e1.color = (0.14, 0.42, 0.62, 1.0)
    e2 = twi_r.color_ramp.elements.new(0.24)
    e2.color = (0.04, 0.18, 0.42, 1.0)
    nt.links.new(sep.outputs["Z"], twi_r.inputs["Fac"])

    canyon_sky, _ = mix_color(nt, v_col.outputs[0], ink_sky, twi_r.outputs["Color"])
    final_sky, _ = mix_color(nt, v_desk.outputs[0], canyon_sky, (0.018, 0.015, 0.014, 1.0))

    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(final_sky, bg.inputs["Color"])
    str_c, _ = map_r(nt, v_desk.outputs[0], 0.0, 1.0, 1.15, 0.25, clamp=True)
    nt.links.new(str_c, bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Raking golden-winter directional sun carving deep relief across canyon peaks!
    sun = bpy.data.lights.new("CanyonSun", type="SUN")
    sun.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("CanyonSun", sun)
    sun_o.rotation_euler = (math.radians(70), math.radians(-12), math.radians(-22))
    link_obj(sun_o, col)
    for f, e, rgb in [
        (1, 3.2, (0.98, 0.97, 0.94)),
        (F_SPLASH, 3.8, (1.0, 0.88, 0.68)),
        (F_CLIMAX, 4.8, (1.0, 0.80, 0.48)),
        (F_SUN_CUT - 1, 5.2, (1.0, 0.82, 0.50)),
        (F_SUN_CUT, 0.1, (1.0, 0.85, 0.65)),
    ]:
        sun.energy = e
        sun.color = rgb
        sun.keyframe_insert(data_path="energy", frame=f)
        sun.keyframe_insert(data_path="color", frame=f)

    # Cool azure sky rim light
    rim = bpy.data.lights.new("CanyonRim", type="SUN")
    rim.energy = 1.1
    rim.color = (0.35, 0.72, 1.0)
    rim_o = bpy.data.objects.new("CanyonRim", rim)
    rim_o.rotation_euler = (math.radians(52), math.radians(22), math.radians(150))
    link_obj(rim_o, col)

# ---------------------------------------------------------------------------
# True FPV Drone Camera (1-3m above river, continuous motion, banking roll,
# drum-beat impact shake, passes through Stone Arch, blasts into Sun -> Desk Pull-Out!)
# ---------------------------------------------------------------------------
def build_fpv_camera(col, sun_pos):
    cam_data = bpy.data.cameras.new("FPVCam")
    cam_data.lens = 21.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 700.0
    cam_data.dof.use_dof = False  # Keep ultra-crisp FPV sharpness; motion blur provides natural speed depth!

    cam_obj = bpy.data.objects.new("FPVCam", cam_data)
    cam_obj.rotation_mode = "XYZ"
    link_obj(cam_obj, col)
    bpy.context.scene.camera = cam_obj

    impact_frames = [ev["frame"] for ev in BEATS.get("events", []) if ev.get("type") in ("drop_splash", "drum_burst", "climax")]

    def look_at_euler_with_roll(eye, target, roll_rad=0.0):
        direction = (target - eye).normalized()
        rot_quat = direction.to_track_quat("-Z", "Y")
        mat = rot_quat.to_matrix().to_4x4()
        roll_mat = Matrix.Rotation(roll_rad, 4, "Z")
        return (mat @ roll_mat).to_euler("XYZ")

    # Continuous motion every single frame from Frame 1 to Frame 450!
    for f in range(1, TOTAL_FRAMES + 1):
        # ------------------------------------------------------------------
        # PHASE 1: Frames 1 .. F_SPLASH (Chasing falling ink droplet to ice!)
        # ------------------------------------------------------------------
        if f < F_SPLASH:
            u = (f - 1) / max(1.0, (F_SPLASH - 1))
            # Swoop downward right behind the glowing ink droplet!
            y_cam = 4.0 + u * 8.5
            x_cam = river_x(y_cam) - 2.2 * (1.0 - u)
            z_cam = 12.0 * (1.0 - u * u * 0.78) + 2.4
            drop_z = 11.5 * (1.0 - u * u) + 0.15
            eye = Vector((x_cam, y_cam, z_cam))
            tgt = Vector((river_x(Y_SPLASH), Y_SPLASH + 2.0 * u, max(1.2, drop_z * 0.75)))
            roll = 0.10 * math.sin(u * math.pi)
            lens = 24.0 - 3.0 * u

        # ------------------------------------------------------------------
        # PHASE 2: Frames F_SPLASH .. F_SUN_CUT - 1 (FPV Canyon Fly-Through -> Blast into Sun!)
        # ------------------------------------------------------------------
        elif f < F_SUN_CUT:
            t_flight = (f - F_SPLASH) / float(F_SUN_CUT - F_SPLASH)  # 0.0 -> 1.0
            # Continuous smooth forward velocity along the 225m winding canyon (speeds up dynamically in climax!)
            # Ensure we pass right through Y_ARCH (112m) at F_ARCH (Frame 141 -> t_arch = 107/315 = 0.340)!
            # Piecewise smooth cubic progress calibrated so y(F_ARCH) ≈ 111.5m and y(F_CLIMAX) ≈ 186m!
            y_cam = 12.5 + 225.0 * (0.94 * t_flight + 0.12 * math.sin(t_flight * math.pi * 0.85))
            # Keep y_cam monotonically increasing
            y_look = y_cam + 16.0

            # Swooping height: 1.5m to 3.4m above ice during canyon run, soaring up toward Sun after Frame 305!
            if f < 305:
                # Dive low (1.6m) near splash & through Stone Arch (y=112), crest smoothly to 3.4m in between!
                arch_dip = math.exp(-((y_cam - Y_ARCH) / 14.0) ** 2)
                z_base = 2.45 + 0.95 * math.sin(t_flight * math.pi * 5.2) - 0.65 * arch_dip
                z_cam = max(1.45, z_base)
                z_tgt = z_cam + 1.6 + 2.2 * max(0.0, t_flight - 0.55)
                x_cam = river_x(y_cam) + 1.4 * math.sin(t_flight * math.pi * 4.0) * (1.0 - arch_dip)
                eye = Vector((x_cam, y_cam, z_cam))
                tgt = Vector((river_x(y_look), y_look, z_tgt))
                # Authentic FPV banking roll proportional to river curvature!
                curv = river_d2x_dy2(y_cam)
                roll = max(-0.34, min(0.34, -curv * 11.0))
                lens = 20.5 + 2.0 * math.sin(t_flight * math.pi * 3.0)
            else:
                # CLIMAX SUN BLAST (Frames 305 .. 348): Rocket straight up into the blazing Golden Sun!
                us = (f - 305) / float(F_SUN_CUT - 305)
                us_e = us * us * (3.0 - 2.0 * us)
                y_s = 212.0 + us * 34.0
                z_s = 3.2 + (sun_pos.z - 4.0) * (us ** 1.35)
                x_s = river_x(212.0) * (1.0 - us_e) + sun_pos.x * us_e
                eye = Vector((x_s, y_s, z_s))
                tgt = sun_pos.copy()
                roll = 0.22 * math.sin(us * math.pi)
                lens = 21.0 + 16.0 * us_e

            # Crisp FPV chassis shock vibration on EVERY single drum burst!
            for imp_f in impact_frames:
                dt = f - imp_f
                if 0 <= dt <= 9:
                    amp = 0.28 * math.exp(-dt * 0.42)
                    eye.x += math.sin(dt * 4.5) * amp
                    eye.z += math.cos(dt * 5.2) * amp * 0.85
                    roll += math.sin(dt * 5.8) * 0.045 * math.exp(-dt * 0.42)

        # ------------------------------------------------------------------
        # PHASE 3: Frames F_SUN_CUT .. 450 (Pull Out Reveal -> Living Scroll on Artist's Desk!)
        # ------------------------------------------------------------------
        else:
            ud = (f - F_SUN_CUT) / float(TOTAL_FRAMES - F_SUN_CUT)  # 0.0 -> 1.0
            # Ease-out smooth majestic crane pull-back (always moving continuously to Frame 450!)
            ue = 1.0 - ((1.0 - ud) ** 2.1)
            # Start hovering right over the glowing miniature painted sun/canyon on the scroll -> wide cinematic desk reveal showing brushes, inkstone & pigment dishes!
            p0 = DESK_ORIGIN + Vector((0.85,  0.35, 0.72))
            p1 = DESK_ORIGIN + Vector((0.18, -4.85, 3.65))
            t0 = DESK_ORIGIN + Vector((0.30,  0.15, 0.05))
            t1 = DESK_ORIGIN + Vector((0.10, -0.05, 0.05))
            eye = p0.lerp(p1, ue)
            eye.x += 0.25 * math.sin(ud * math.pi)
            tgt = t0.lerp(t1, ue)
            roll = 0.0
            lens = 28.0 + 3.0 * ue

        cam_obj.location = eye
        cam_obj.rotation_euler = look_at_euler_with_roll(eye, tgt, roll)
        cam_data.lens = lens
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        cam_data.keyframe_insert(data_path="lens", frame=f)

    # IMPORTANT: Set CONSTANT interpolation right across the F_SUN_CUT-1 -> F_SUN_CUT cut frame so Motion Blur NEVER smears between Zone A and Zone B!
    if cam_obj.animation_data and cam_obj.animation_data.action:
        try:
            for layer in getattr(cam_obj.animation_data.action, "layers", []):
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points:
                                if int(round(kp.co[0])) == F_SUN_CUT - 1:
                                    kp.interpolation = "CONSTANT"
        except Exception:
            pass
    return cam_obj

# ---------------------------------------------------------------------------
# Blender 5.2 Compositor (Vivid Cinema Bloom Glare) & Render Setup
# ---------------------------------------------------------------------------
def setup_compositor(scene):
    ng = bpy.data.node_groups.new("EpicComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    glare = ng.nodes.new("CompositorNodeGlare")
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Bloom"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.65
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.42
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.72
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

    # Prompt Spec: Shutter = 0.42 frames, 20 true sub-frame Motion Blur steps!
    scene.eevee.taa_render_samples = 48
    scene.eevee.use_raytracing = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    scene.eevee.motion_blur_steps = 20

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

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
        strips.new_sound(name="EpicWinterBeat", filepath=AUDIO_PATH, channel=1, frame_start=1)
        print("Attached 134 BPM rhythmic audio:", AUDIO_PATH)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    render_previews = "--previews" in argv

    clear_scene()
    scene = bpy.context.scene

    col_canyon = ensure_col("01_CanyonWorld")
    col_mtns   = ensure_col("02_LayeredMountains")
    col_trees  = ensure_col("03_VibrantWinterTrees")
    col_fx     = ensure_col("04_DropSnowSun")
    col_desk   = ensure_col("05_DeskScrollFinale")
    col_cam    = ensure_col("06_CameraAndLights")

    ctrl = create_7burst_controller()

    # High-Contrast Mineral Pigment Materials (《千里江山图》 青绿/宝蓝 山 + 浓烈朱砂红梅 / 鎏金银杏 / 绯霞桃粉 树!)
    mat_ground = build_mineral_ink_material(
        "Mat_CanyonSnowGround", ctrl,
        lit_color=(0.88, 0.92, 0.97, 1.0),
        mid_color=(0.34, 0.56, 0.82, 1.0),
        shadow_color=(0.04, 0.14, 0.38, 1.0),
        gold_rim_strength=6.5,
    )
    mat_mtn = build_mineral_ink_material(
        "Mat_QinglvSapphireMountain", ctrl,
        lit_color=(0.02, 0.56, 0.48, 1.0),   # Deep Jewel Malachite 青绿
        mid_color=(0.015, 0.20, 0.58, 1.0),  # Rich Royal Sapphire 宝蓝
        shadow_color=(0.008, 0.04, 0.24, 1.0),
        mode="MOUNTAIN_QINGLV",
        gold_rim_strength=7.2,
    )
    mat_river = build_canyon_ice_river_material(ctrl)
    mat_arch = build_mineral_ink_material(
        "Mat_SnowStoneArch", ctrl,
        lit_color=(0.14, 0.46, 0.48, 1.0),
        mid_color=(0.05, 0.18, 0.34, 1.0),
        shadow_color=(0.015, 0.04, 0.14, 1.0),
        mode="ARCH",
        gold_rim_strength=7.5,
    )
    mat_wood = build_mineral_ink_material(
        "Mat_DarkTimber", ctrl,
        lit_color=(0.32, 0.12, 0.05, 1.0),
        mid_color=(0.14, 0.05, 0.02, 1.0),
        shadow_color=(0.03, 0.015, 0.02, 1.0),
        ink_paper=(0.24, 0.24, 0.26, 1.0),
        ink_dark=(0.015, 0.018, 0.025, 1.0),
    )
    mat_snow = build_mineral_ink_material(
        "Mat_PureSnow", ctrl,
        lit_color=(0.90, 0.93, 0.97, 1.0),
        mid_color=(0.48, 0.68, 0.88, 1.0),
        shadow_color=(0.10, 0.24, 0.48, 1.0),
    )
    # 3 High-Saturation Jewel Tree Palettes!
    mat_plum = build_mineral_ink_material(
        "Mat_CrimsonPlum", ctrl,
        lit_color=(0.94, 0.10, 0.12, 1.0),   # Vivid 朱砂红梅!
        mid_color=(0.64, 0.02, 0.05, 1.0),
        shadow_color=(0.18, 0.005, 0.02, 1.0),
        ink_paper=(0.28, 0.28, 0.30, 1.0),
        mode="BLOSSOM_TREE",
        gold_rim_strength=7.0,
    )
    mat_ginkgo = build_mineral_ink_material(
        "Mat_GoldGinkgo", ctrl,
        lit_color=(0.98, 0.72, 0.05, 1.0),   # Rich 鎏金银杏!
        mid_color=(0.82, 0.36, 0.015, 1.0),
        shadow_color=(0.26, 0.08, 0.005, 1.0),
        ink_paper=(0.34, 0.34, 0.36, 1.0),
        mode="BLOSSOM_TREE",
        gold_rim_strength=7.0,
    )
    mat_pink = build_mineral_ink_material(
        "Mat_PeachPinkBlossom", ctrl,
        lit_color=(0.96, 0.38, 0.56, 1.0),   # Saturated 绯霞桃粉!
        mid_color=(0.76, 0.12, 0.32, 1.0),
        shadow_color=(0.22, 0.02, 0.12, 1.0),
        ink_paper=(0.32, 0.32, 0.34, 1.0),
        mode="BLOSSOM_TREE",
        gold_rim_strength=7.0,
    )

    mat_drop = build_emissive_mat("Mat_HeroInkDrop", (0.15, 0.88, 1.0, 1.0), 10.0)
    mat_ring = build_emissive_mat("Mat_GoldSplashRing", (1.0, 0.76, 0.16, 1.0), 14.0)
    mat_lantern = build_emissive_mat("Mat_RedGoldLantern", (1.0, 0.36, 0.10, 1.0), 12.0)

    # Build Zone A: Winding Winter Canyon World
    build_canyon_floor_and_river(col_canyon, mat_ground, mat_river)
    build_layered_mountains(col_mtns, mat_mtn)
    build_snow_stone_arch(col_canyon, mat_arch, mat_lantern)
    build_river_boats(col_canyon, mat_wood, mat_snow, mat_lantern)

    m_plum   = build_blossom_tree_prototype("TreeProto_Plum",   mat_wood, mat_plum,   seed=11)
    m_ginkgo = build_blossom_tree_prototype("TreeProto_Ginkgo", mat_wood, mat_ginkgo, seed=22)
    m_pink   = build_blossom_tree_prototype("TreeProto_Pink",   mat_wood, mat_pink,   seed=33)
    scatter_vibrant_winter_trees(col_trees, m_plum, m_ginkgo, m_pink)

    build_ink_droplet_and_splash(col_fx, mat_drop, mat_ring)
    build_blizzard_snowfall(col_fx, ctrl)

    # Build Zone B: Artist's Walnut Desk & Living Scroll Finale
    build_desk_scroll_finale(col_desk, ctrl)

    # Lights, FPV Camera, Sun & Flash, Compositor, Audio
    setup_world_and_lights(col_cam)
    sun_pos = Vector((river_x(248.0), Y_SUN, 32.0))
    cam_obj = build_fpv_camera(col_cam, sun_pos)
    build_winter_sun_and_flash(col_fx, cam_obj)
    setup_compositor(scene)
    setup_render_and_audio(scene)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("Saved Epic Blender v2 project:", BLEND_OUT)

    if render_previews:
        # Prompt Rule: "先出 4 张定格给我看，我点头了再渲染整条"
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        # 4 iconic beats:
        #   1) F42  = Ink droplet splash exploding wet molten gold across B&W ink canyon!
        #   2) F143 = FPV banking right through the Snow Stone Arch as molten gold & crimson/teal burst!
        #   3) F272 = Music CLIMAX: full-valley Qinglv/Sapphire peaks + crimson/gold/pink snow trees + blazing Winter Sun + blizzard!
        #   4) F435 = GRAND TWIST FINALE: Pulled back revealing the living winter scroll on the artist's walnut desk!
        for pf in [42, 134, 272, 435]:
            scene.frame_set(pf)
            out_png = os.path.join(PREVIEW_DIR, f"still_{pf:03d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print("Rendered keyframe still:", out_png)

if __name__ == "__main__":
    main()
