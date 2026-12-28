"""
Blender 5.2.2 LTS — Lush Chinese Ink-Wash (水墨晕染) + Rich 8-Pigment Heavy Mineral
Impasto (丰富重彩) & Delicate Xuan-Paper Shader + Compositor Module (V4 Swarm).

Exports (100% compatible with assemble_and_render.py):
  1. create_burst_grain_controller(bursts, total_frames=450) -> bpy.types.NodeTree
  2. build_all_materials(ctrl_group) -> dict  (24 materials: 14 legacy + 10 new scenic/sky)
  3. setup_gritty_compositor(scene)
"""
import math
import bpy


# ---------------------------------------------------------------------------
# Canonical 8+ Traditional Chinese Mineral Pigments (Linear sRGB for AgX)
# ---------------------------------------------------------------------------
PIGMENT_SHIQING   = (0.014, 0.240, 0.720, 1.0)  # 石青 Azurite Blue
PIGMENT_SHILV     = (0.018, 0.620, 0.420, 1.0)  # 石绿 Malachite Green
PIGMENT_ZHUSHA    = (0.940, 0.085, 0.052, 1.0)  # 朱砂 Cinnabar Red
PIGMENT_YANZHI    = (0.760, 0.045, 0.260, 1.0)  # 胭脂 Carmine Crimson
PIGMENT_TENGHUANG = (0.980, 0.660, 0.025, 1.0)  # 藤黄 Gamboge Gold-Yellow
PIGMENT_ZHESHI    = (0.620, 0.210, 0.045, 1.0)  # 赭石 Burnt Sienna / Ochre
PIGMENT_NIJIN     = (0.960, 0.740, 0.160, 1.0)  # 泥金 Burnished Gold
PIGMENT_QUNQING   = (0.022, 0.085, 0.780, 1.0)  # 群青 Ultramarine
PIGMENT_FEICUI    = (0.020, 0.560, 0.640, 1.0)  # 翡翠 Jade Cyan (accent)
PIGMENT_TAOHONG   = (0.950, 0.240, 0.440, 1.0)  # 绯霞 Peach-Rose (accent)

# Delicate Warm Xuan Paper & Authentic Pine-Soot Wet Sumi Ink (五墨: 浓/中/淡/清)
XUAN_IVORY        = (0.945, 0.925, 0.875, 1.0)  # 温润宣纸底色
XUAN_FIBER_SUBTLE = (0.875, 0.850, 0.795, 1.0)  # 细腻桑皮纤维 (gentle, never muddy)
SUMI_DEEP         = (0.018, 0.022, 0.032, 1.0)  # 浓墨 (deep ink core)
SUMI_MID          = (0.145, 0.160, 0.192, 1.0)  # 中墨 (wet pine-soot wash)
SUMI_PALE         = (0.500, 0.520, 0.545, 1.0)  # 淡墨 (pale mist ink)
SUMI_MIST         = (0.765, 0.765, 0.745, 1.0)  # 清墨 (ethereal water wash)
SUMI_BLEED_LEAD   = (0.024, 0.028, 0.042, 1.0)  # 水墨晕开前沿
MOLTEN_GOLD_RGB   = (1.000, 0.540, 0.065, 1.0)  # 温润泥金晕染波前

# 9 Distinct Primary + Secondary Mineral Pigment Pairs (one per burst point!)
BURST_PIGMENT_PAIRS = [
    (PIGMENT_SHIQING,   PIGMENT_NIJIN),      # 0: Splash -> 石青 + 泥金 (Azurite + Burnished Gold)
    (PIGMENT_ZHUSHA,    PIGMENT_TENGHUANG),  # 1: Pagoda/Plum -> 朱砂 + 藤黄 (Cinnabar + Gamboge)
    (PIGMENT_SHILV,     PIGMENT_QUNQING),    # 2: Waterfall/Peak -> 石绿 + 群青 (Malachite + Ultramarine)
    (PIGMENT_YANZHI,    PIGMENT_NIJIN),      # 3: Arch/Bridge -> 胭脂 + 泥金 (Carmine + Burnished Gold)
    (PIGMENT_TENGHUANG, PIGMENT_SHILV),      # 4: Boats/Ginkgo -> 藤黄 + 石绿 (Gamboge + Malachite)
    (PIGMENT_YANZHI,    PIGMENT_ZHUSHA),     # 5: Valley/Maple -> 胭脂 + 朱砂 (Carmine + Cinnabar)
    (PIGMENT_QUNQING,   PIGMENT_ZHESHI),     # 6: Twin Peaks -> 群青 + 赭石 (Ultramarine + Burnt Sienna)
    (PIGMENT_SHILV,     PIGMENT_ZHUSHA),     # 7: Valley Climax -> 石绿 + 朱砂 (Malachite + Cinnabar)
    (PIGMENT_NIJIN,     PIGMENT_ZHESHI),     # 8: Sun Ridge -> 泥金 + 赭石 (Burnished Gold + Ochre)
]


# ---------------------------------------------------------------------------
# Low-Level Node Graph Helpers (Blender 5.2 ShaderNodeTree & CompositorNodeTree)
# ---------------------------------------------------------------------------
def _out_fac(node):
    if "Factor" in node.outputs:
        return node.outputs["Factor"]
    if "Fac" in node.outputs:
        return node.outputs["Fac"]
    if "Value" in node.outputs:
        return node.outputs["Value"]
    return node.outputs[0]


def _mix_color(nt, fac, a, b, blend_type="MIX", clamp_factor=True):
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


def _math_op(nt, op, a, b=None, c=None, clamp=False):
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
    if c is not None and len(n.inputs) > 2:
        if isinstance(c, (int, float)):
            n.inputs[2].default_value = float(c)
        else:
            nt.links.new(c, n.inputs[2])
    return n.outputs[0], n


def _vec_op(nt, op, a, b=None, scale=None):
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
    if scale is not None and "Scale" in n.inputs:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = float(scale)
        else:
            nt.links.new(scale, n.inputs["Scale"])
    out_sock = n.outputs["Value"] if op in ("DISTANCE", "DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]
    return out_sock, n


def _map_r(nt, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, interp="SMOOTHSTEP"):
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


def _key_val(sock, keyframes):
    for f, v in keyframes:
        sock.default_value = float(v)
        sock.keyframe_insert(data_path="default_value", frame=int(f))


def _clamp_action_fcurves_linear_hold(anim_target):
    """Ensure burst radius & global climax keyframes never dip negative or pre-leak."""
    ad = getattr(anim_target, "animation_data", None)
    if not ad or not ad.action:
        return
    action = ad.action
    fcurves = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    fcurves.extend(getattr(cb, "fcurves", []))
    elif hasattr(action, "fcurves"):
        fcurves.extend(action.fcurves)

    for fc in fcurves:
        pts = fc.keyframe_points
        n_pts = len(pts)
        for idx, kp in enumerate(pts):
            if n_pts == 2 or idx <= 2 or kp.co[1] <= 0.001:
                kp.interpolation = "LINEAR"
            else:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def _set_blended_alpha(mat):
    """Configure smooth alpha blending in Blender 5.2 EEVEE with double-sided visibility."""
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False


# ---------------------------------------------------------------------------
# 1. Master 9-Burst Watercolor-Bleed & Multi-Pigment Controller
# ---------------------------------------------------------------------------
def create_burst_grain_controller(bursts, total_frames=450):
    """
    Build the shared world-space 9-burst ink-wash / multi-pigment shockwave controller.

    Outputs (backward-compatible 7 floats + 4 rich v4 sockets):
      - ColorMask    (Float): 0 outside bursts (Wet Ink-Wash), 1 inside bursts (Rich Mineral Pigment),
                              feathered with organic watercolor/ink capillary bleed (水渍晕开).
      - GoldRim      (Float): Soft, wider painterly molten-gold wavefront with organic watercolor bleed.
      - CharredLead  (Float): Soft wet sumi-ink bleed frontier ahead of the golden wavefront.
      - StippleGrain (Float): Refined fine sumi-ink tooth (used ONLY inside dark shadows at ~0.30).
      - FlyingWhite  (Float): Subtle dry-brush 飞白 streaks (used ONLY on mountain rock 皴笔).
      - EdgeInk      (Float): Soft calligraphic wet-brush silhouette contour.
      - PaperFiber   (Float): Delicate warm handmade Xuan-paper fiber weave (never muddy/coarse).
      - BurstTint    (Color): Per-burst multi-hued dual-pigment cloud swirling across 8+ pigments!
      - WashBleed    (Float): Low/mid-frequency wet-ink capillary water-stain feathering field [0..1].
      - GlobalClimax (Float): Global burst-to-climax progression [0..1] for distant sky & horizon mist.
      - TimeAnim     (Float): Linear elapsed time in seconds [0 .. total_frames/30] for waterfalls/mist.
    """
    ng = bpy.data.node_groups.new("WinterBurstGrainController", "ShaderNodeTree")
    float_sockets = (
        "ColorMask",
        "GoldRim",
        "CharredLead",
        "StippleGrain",
        "FlyingWhite",
        "EdgeInk",
        "PaperFiber",
    )
    for sname in float_sockets:
        ng.interface.new_socket(name=sname, in_out="OUTPUT", socket_type="NodeSocketFloat")

    ng.interface.new_socket(name="BurstTint", in_out="OUTPUT", socket_type="NodeSocketColor")
    ng.interface.new_socket(name="WashBleed", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="GlobalClimax", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="TimeAnim", in_out="OUTPUT", socket_type="NodeSocketFloat")

    out_n = ng.nodes.new("NodeGroupOutput")
    geom = ng.nodes.new("ShaderNodeNewGeometry")
    cam_data = ng.nodes.new("ShaderNodeCameraData")
    pos = geom.outputs["Position"]

    total_f = max(30, int(total_frames))

    # Linear animated time (seconds) for flowing waterfalls, drifting ink clouds & river mist
    v_time = ng.nodes.new("ShaderNodeValue")
    v_time.label = "TimeAnimSeconds"
    _key_val(v_time.outputs[0], [(1, 0.0), (total_f, total_f / 30.0)])

    # -----------------------------------------------------------------------
    # A. Soft Organic Watercolor / Wet-Ink Bleed Fields (水渍晕开)
    # -----------------------------------------------------------------------
    # Low-frequency sweeping wet-ink cloud bloom (Scale = 0.14)
    n_wash_lo = ng.nodes.new("ShaderNodeTexNoise")
    n_wash_lo.inputs["Scale"].default_value = 0.14
    n_wash_lo.inputs["Detail"].default_value = 6.0
    n_wash_lo.inputs["Roughness"].default_value = 0.62
    n_wash_lo.inputs["Distortion"].default_value = 1.45
    ng.links.new(pos, n_wash_lo.inputs["Vector"])

    # Mid-frequency damp paper ink feathering (Scale = 0.58)
    n_wash_mid = ng.nodes.new("ShaderNodeTexNoise")
    n_wash_mid.inputs["Scale"].default_value = 0.58
    n_wash_mid.inputs["Detail"].default_value = 6.0
    n_wash_mid.inputs["Roughness"].default_value = 0.66
    n_wash_mid.inputs["Distortion"].default_value = 1.15
    ng.links.new(pos, n_wash_mid.inputs["Vector"])

    wash_comb, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "MULTIPLY", _out_fac(n_wash_lo), 0.62)[0],
        _math_op(ng, "MULTIPLY", _out_fac(n_wash_mid), 0.38)[0],
        clamp=True,
    )
    wash_bleed, _ = _map_r(ng, wash_comb, 0.24, 0.76, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # Organic painter's multi-pigment swirl noise (for per-burst primary/secondary clouds!)
    n_swirl_a = ng.nodes.new("ShaderNodeTexNoise")
    n_swirl_a.inputs["Scale"].default_value = 0.048
    n_swirl_a.inputs["Detail"].default_value = 6.0
    n_swirl_a.inputs["Roughness"].default_value = 0.65
    n_swirl_a.inputs["Distortion"].default_value = 1.60
    ng.links.new(pos, n_swirl_a.inputs["Vector"])

    n_swirl_b = ng.nodes.new("ShaderNodeTexNoise")
    n_swirl_b.inputs["Scale"].default_value = 0.165
    n_swirl_b.inputs["Detail"].default_value = 5.0
    n_swirl_b.inputs["Roughness"].default_value = 0.62
    n_swirl_b.inputs["Distortion"].default_value = 0.95
    ng.links.new(pos, n_swirl_b.inputs["Vector"])

    swirl_raw, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "MULTIPLY", _out_fac(n_swirl_a), 0.64)[0],
        _math_op(ng, "MULTIPLY", _out_fac(n_swirl_b), 0.36)[0],
        clamp=True,
    )
    swirl_01, _ = _map_r(ng, swirl_raw, 0.28, 0.72, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    swirl_alt, _ = _map_r(ng, _out_fac(n_swirl_b), 0.26, 0.74, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # Soft Painterly Wavefront Bleed Jitter + Organic Ink Splash Blooms
    jit_med, _ = _map_r(ng, _out_fac(n_wash_lo), 0.18, 0.82, -5.2, 5.2, clamp=False, interp="LINEAR")
    jit_mid, _ = _map_r(ng, _out_fac(n_wash_mid), 0.20, 0.80, -2.2, 2.2, clamp=False, interp="LINEAR")

    n_splat = ng.nodes.new("ShaderNodeTexNoise")
    n_splat.inputs["Scale"].default_value = 1.85
    n_splat.inputs["Detail"].default_value = 5.0
    n_splat.inputs["Roughness"].default_value = 0.68
    n_splat.inputs["Distortion"].default_value = 1.25
    ng.links.new(pos, n_splat.inputs["Vector"])
    jit_fine, _ = _map_r(ng, _out_fac(n_splat), 0.22, 0.78, -0.95, 0.95, clamp=False, interp="LINEAR")

    edge_jitter, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "ADD", jit_med, jit_mid)[0],
        jit_fine,
    )

    # Soft watercolor splash droplets near wavefront (organic feathered pools, NOT harsh sharp grit)
    warp_off, _ = _vec_op(ng, "ADD", n_splat.outputs["Color"], (-0.5, -0.5, -0.5))
    warp_scaled, _ = _vec_op(ng, "SCALE", warp_off, scale=0.45)
    pos_splat, _ = _vec_op(ng, "ADD", pos, warp_scaled)

    vor_splat = ng.nodes.new("ShaderNodeTexVoronoi")
    vor_splat.feature = "F1"
    vor_splat.inputs["Scale"].default_value = 2.1
    vor_splat.inputs["Randomness"].default_value = 1.0
    ng.links.new(pos_splat, vor_splat.inputs["Vector"])

    cell_bw = ng.nodes.new("ShaderNodeRGBToBW")
    ng.links.new(vor_splat.outputs["Color"], cell_bw.inputs["Color"])
    cell_gate, _ = _map_r(ng, cell_bw.outputs["Val"], 0.54, 0.64, 0.0, 1.0, clamp=True)
    drop_rad, _ = _map_r(ng, cell_bw.outputs["Val"], 0.54, 1.0, 0.14, 0.32, clamp=True, interp="LINEAR")
    dist_pert, _ = _math_op(ng, "ADD", vor_splat.outputs["Distance"], _math_op(ng, "MULTIPLY", _out_fac(n_splat), 0.10)[0])
    rad_diff, _ = _math_op(ng, "SUBTRACT", drop_rad, dist_pert)
    soft_blob, _ = _map_r(ng, rad_diff, -0.04, 0.08, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    detached_dots, _ = _math_op(ng, "MULTIPLY", soft_blob, cell_gate, clamp=True)

    # Painterly liquid-gold watercolor wash modulator along the wavefront (soft flowing gold ink)
    n_gold_flow = ng.nodes.new("ShaderNodeTexNoise")
    n_gold_flow.inputs["Scale"].default_value = 1.8
    n_gold_flow.inputs["Detail"].default_value = 5.0
    n_gold_flow.inputs["Roughness"].default_value = 0.65
    n_gold_flow.inputs["Distortion"].default_value = 1.2
    ng.links.new(pos, n_gold_flow.inputs["Vector"])
    gold_flow_mod, _ = _map_r(ng, _out_fac(n_gold_flow), 0.25, 0.78, 0.55, 1.25, clamp=True, interp="SMOOTHSTEP")

    # -----------------------------------------------------------------------
    # B. Accumulate All Burst Shockwaves + Per-Burst Multi-Pigment Clouds!
    # -----------------------------------------------------------------------
    color_mask_acc = None
    gold_rim_acc = None
    charred_lead_acc = None
    tint_rgb_sum = None
    tint_w_sum = None

    burst_items = list(bursts) if bursts else []

    for idx, (b_pos, f_start_raw, r_fast_raw, r_slow_raw) in enumerate(burst_items):
        f_start = int(f_start_raw)
        r_fast = float(r_fast_raw)
        r_slow = float(r_slow_raw)

        v_r = ng.nodes.new("ShaderNodeValue")
        v_r.label = f"Burst_{idx}_Radius"

        # Rapid 14-frame painterly ink/pigment bloom, then graceful organic seepage to r_slow
        raw_kfs = [
            (1, 0.0),
            (max(1, f_start - 1), 0.0),
            (f_start, 0.08),
            (f_start + 3, r_fast * 0.46),
            (f_start + 8, r_fast * 0.84),
            (f_start + 14, r_fast),
            (f_start + 54, r_fast + (r_slow - r_fast) * 0.60),
            (total_f, r_slow),
        ]
        dedup = []
        last_f = -1
        for fk, vk in raw_kfs:
            fk_clamped = min(total_f, max(1, int(fk)))
            if fk_clamped > last_f:
                dedup.append((fk_clamped, vk))
                last_f = fk_clamped
            elif fk_clamped == last_f and dedup:
                dedup[-1] = (fk_clamped, max(dedup[-1][1], vk) if fk >= f_start else vk)
        _key_val(v_r.outputs[0], dedup)

        # Active gate: strictly 0 before start_frame
        act, _ = _map_r(ng, v_r.outputs[0], 0.04, 0.65, 0.0, 1.0, clamp=True)

        d_raw, _ = _vec_op(ng, "DISTANCE", pos, tuple(b_pos))
        d_j, _ = _math_op(ng, "ADD", d_raw, edge_jitter)
        # diff > 0 inside burst, diff < 0 outside burst
        diff, _ = _math_op(ng, "SUBTRACT", v_r.outputs[0], d_j)

        w_sc = 1.55 if r_fast >= 65.0 else 1.05

        # Soft watercolor ink droplets bleeding gently ahead of wave
        ahead_rise, _ = _map_r(ng, diff, -3.8 * w_sc, -0.60 * w_sc, 0.0, 1.0, clamp=True)
        ahead_fall, _ = _map_r(ng, diff, -0.15 * w_sc, 0.65 * w_sc, 1.0, 0.0, clamp=True)
        ahead_zone, _ = _math_op(ng, "MULTIPLY", ahead_rise, ahead_fall)
        dots_ahead, _ = _math_op(ng, "MULTIPLY", _math_op(ng, "MULTIPLY", detached_dots, 0.68)[0], ahead_zone)

        # Soft liquid-gold bleed droplets around the wavefront
        gold_dot_dist, _ = _math_op(ng, "ABSOLUTE", _math_op(ng, "SUBTRACT", diff, 1.15 * w_sc)[0])
        gold_dot_zone, _ = _map_r(ng, gold_dot_dist, 0.0, 2.85 * w_sc, 1.0, 0.0, clamp=True)
        dots_gold, _ = _math_op(ng, "MULTIPLY", _math_op(ng, "MULTIPLY", detached_dots, 0.72)[0], gold_dot_zone)

        # 1) Soft Wet-Ink Bleed Frontier (水墨晕开前沿, feathered wider than v3)
        lead_in, _ = _map_r(ng, diff, -2.55 * w_sc, -0.95 * w_sc, 0.0, 0.85, clamp=True, interp="SMOOTHSTEP")
        lead_out, _ = _map_r(ng, diff, -0.15 * w_sc, 0.85 * w_sc, 1.0, 0.0, clamp=True, interp="SMOOTHSTEP")
        lead_band, _ = _math_op(ng, "MULTIPLY", lead_in, lead_out)
        lead_bleed, _ = _math_op(ng, "MULTIPLY", lead_band, _map_r(ng, wash_bleed, 0.0, 1.0, 0.55, 1.05, clamp=True)[0])
        lead_comb, _ = _math_op(ng, "MAXIMUM", lead_bleed, dots_ahead, clamp=True)
        charred_i, _ = _math_op(ng, "MULTIPLY", lead_comb, act, clamp=True)

        # 2) Softer, Wider Painterly Wet Molten-Gold Bleed Wavefront (泥金晕染边缘!)
        gold_off, _ = _math_op(ng, "SUBTRACT", diff, 1.25 * w_sc)
        gold_abs, _ = _math_op(ng, "ABSOLUTE", gold_off)
        gold_raw, _ = _map_r(ng, gold_abs, 0.0, 1.65 * w_sc, 1.0, 0.0, clamp=True, interp="SMOOTHSTEP")
        gold_soft, _ = _math_op(ng, "POWER", gold_raw, 1.22)
        gold_tex, _ = _math_op(ng, "MULTIPLY", gold_soft, gold_flow_mod)
        gold_with_dots, _ = _math_op(ng, "MAXIMUM", gold_tex, _math_op(ng, "MULTIPLY", dots_gold, 0.85)[0])
        gold_i, _ = _math_op(ng, "MULTIPLY", gold_with_dots, act, clamp=True)

        # 3) Soft Feathered Watercolor Pigment Fill Mask (wider smoothstep for wet bleed!)
        fill_raw, _ = _map_r(ng, diff, -0.35 * w_sc, 1.85 * w_sc, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
        fill_dots, _ = _math_op(ng, "MAXIMUM", fill_raw, _math_op(ng, "MULTIPLY", dots_gold, 0.65)[0], clamp=True)
        mask_i, _ = _math_op(ng, "MULTIPLY", fill_dots, act, clamp=True)

        # 4) Distinct Per-Burst Primary + Secondary Mineral Pigment Cloud!
        col_pri, col_sec = BURST_PIGMENT_PAIRS[idx % len(BURST_PIGMENT_PAIRS)]
        sw_base = swirl_01 if (idx % 2 == 0) else swirl_alt
        # Mix primary + secondary via organic cloud noise + slight radial gradient so core & rim vary!
        r_grad, _ = _map_r(ng, d_raw, 0.0, max(12.0, r_fast * 0.95), 0.15, 0.85, clamp=True)
        sw_blend, _ = _math_op(
            ng, "ADD",
            _math_op(ng, "MULTIPLY", sw_base, 0.72)[0],
            _math_op(ng, "MULTIPLY", r_grad, 0.28)[0],
            clamp=True,
        )
        burst_col_i, _ = _mix_color(ng, sw_blend, col_pri, col_sec)

        # For huge climax bursts (idx >= 7), weave in a 3rd vibrant gold/azurite accent so valley stays multi-hued!
        if idx == 7:
            third_mix, _ = _map_r(ng, swirl_alt, 0.42, 0.82, 0.0, 0.58, clamp=True)
            burst_col_i, _ = _mix_color(ng, third_mix, burst_col_i, PIGMENT_SHIQING)
        elif idx == 8:
            third_mix, _ = _map_r(ng, swirl_01, 0.45, 0.85, 0.0, 0.48, clamp=True)
            burst_col_i, _ = _mix_color(ng, third_mix, burst_col_i, PIGMENT_YANZHI)

        # Smooth localized Gaussian-like weight so each landmark preserves its signature burst hue
        # even after the valley-wide climax burst washes over it!
        norm_r = max(14.0, r_fast * 0.58)
        d_norm, _ = _math_op(ng, "DIVIDE", d_raw, norm_r)
        d_sq, _ = _math_op(ng, "MULTIPLY", d_norm, d_norm)
        denom_r, _ = _math_op(ng, "ADD", 1.0, d_sq)
        rad_focus, _ = _math_op(ng, "DIVIDE", 2.4, denom_r)
        base_w = 0.22 if r_fast >= 65.0 else 0.16
        w_prof, _ = _math_op(ng, "ADD", base_w, rad_focus)
        w_i, _ = _math_op(ng, "MULTIPLY", mask_i, w_prof)

        col_w_i, _ = _vec_op(ng, "SCALE", burst_col_i, scale=w_i)

        if color_mask_acc is None:
            color_mask_acc = mask_i
            gold_rim_acc = gold_i
            charred_lead_acc = charred_i
            tint_rgb_sum = col_w_i
            tint_w_sum = w_i
        else:
            color_mask_acc, _ = _math_op(ng, "MAXIMUM", color_mask_acc, mask_i, clamp=True)
            gold_rim_acc, _ = _math_op(ng, "MAXIMUM", gold_rim_acc, gold_i, clamp=True)
            charred_lead_acc, _ = _math_op(ng, "MAXIMUM", charred_lead_acc, charred_i, clamp=True)
            tint_rgb_sum, _ = _vec_op(ng, "ADD", tint_rgb_sum, col_w_i)
            tint_w_sum, _ = _math_op(ng, "ADD", tint_w_sum, w_i)

    # Default multi-pigment fallback before any burst activates
    fallback_tint, _ = _mix_color(ng, swirl_01, PIGMENT_SHIQING, PIGMENT_SHILV)

    if color_mask_acc is None:
        v_zero = ng.nodes.new("ShaderNodeValue")
        v_zero.outputs[0].default_value = 0.0
        color_mask_acc = v_zero.outputs[0]
        gold_rim_acc = v_zero.outputs[0]
        charred_lead_acc = v_zero.outputs[0]
        burst_tint_out = fallback_tint
    else:
        safe_w, _ = _math_op(ng, "MAXIMUM", tint_w_sum, 0.0001)
        inv_w, _ = _math_op(ng, "DIVIDE", 1.0, safe_w)
        avg_rgb, _ = _vec_op(ng, "SCALE", tint_rgb_sum, scale=inv_w)
        valid_tint, _ = _map_r(ng, tint_w_sum, 0.0005, 0.03, 0.0, 1.0, clamp=True)
        burst_tint_out, _ = _mix_color(ng, valid_tint, fallback_tint, avg_rgb)

    # Global Climax Curve (for distant sky clouds & far horizon mist mountains!)
    v_climax = ng.nodes.new("ShaderNodeValue")
    v_climax.label = "GlobalClimaxEnergy"
    if burst_items:
        f_starts = sorted(int(b[1]) for b in burst_items)
        f_first = f_starts[0]
        f_mid = f_starts[len(f_starts) // 2]
        f_clim = f_starts[-2] if len(f_starts) >= 2 else f_starts[-1]
        f_end_b = f_starts[-1]
        climax_kfs = [
            (1, 0.0),
            (max(1, f_first - 1), 0.0),
            (min(total_f, f_first + 16), 0.14),
            (min(total_f, f_mid), 0.36),
            (min(total_f, f_clim), 0.62),
            (min(total_f, f_clim + 20), 0.94),
            (min(total_f, f_end_b + 12), 1.0),
            (total_f, 1.0),
        ]
        # Deduplicate strictly increasing frames
        c_dedup = []
        last_cf = -1
        for cf, cv in climax_kfs:
            cf_c = min(total_f, max(1, int(cf)))
            if cf_c > last_cf:
                c_dedup.append((cf_c, cv))
                last_cf = cf_c
            elif cf_c == last_cf and c_dedup:
                c_dedup[-1] = (cf_c, max(c_dedup[-1][1], cv))
        _key_val(v_climax.outputs[0], c_dedup)
    else:
        v_climax.outputs[0].default_value = 0.0

    _clamp_action_fcurves_linear_hold(ng)

    # -----------------------------------------------------------------------
    # C. Refined Fine Sumi-Ink Tooth (StippleGrain — ONLY used in dark shadows at ~0.30!)
    # -----------------------------------------------------------------------
    n_st_f = ng.nodes.new("ShaderNodeTexNoise")
    n_st_f.inputs["Scale"].default_value = 34.0
    n_st_f.inputs["Detail"].default_value = 7.0
    n_st_f.inputs["Roughness"].default_value = 0.72
    ng.links.new(pos, n_st_f.inputs["Vector"])

    n_st_m = ng.nodes.new("ShaderNodeTexNoise")
    n_st_m.inputs["Scale"].default_value = 9.5
    n_st_m.inputs["Detail"].default_value = 7.0
    n_st_m.inputs["Roughness"].default_value = 0.72
    ng.links.new(pos, n_st_m.inputs["Vector"])

    n_st_c = ng.nodes.new("ShaderNodeTexNoise")
    n_st_c.inputs["Scale"].default_value = 2.4
    n_st_c.inputs["Detail"].default_value = 6.0
    n_st_c.inputs["Roughness"].default_value = 0.70
    ng.links.new(pos, n_st_c.inputs["Vector"])

    vdist = cam_data.outputs["View Distance"]
    w_mid, _ = _map_r(ng, vdist, 6.0, 28.0, 0.20, 0.78, clamp=True)
    w_far, _ = _map_r(ng, vdist, 26.0, 90.0, 0.0, 0.65, clamp=True)

    st_nm, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "MULTIPLY", _out_fac(n_st_f), _math_op(ng, "SUBTRACT", 1.0, w_mid)[0])[0],
        _math_op(ng, "MULTIPLY", _out_fac(n_st_m), w_mid)[0],
    )
    st_blended, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "MULTIPLY", st_nm, _math_op(ng, "SUBTRACT", 1.0, w_far)[0])[0],
        _math_op(ng, "MULTIPLY", _out_fac(n_st_c), w_far)[0],
    )
    stipple_grain, _ = _map_r(ng, st_blended, 0.28, 0.72, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # -----------------------------------------------------------------------
    # D. Subtler Dry-Brush 飞白 (FlyingWhite — ONLY applied on Mountain Rock 皴笔!)
    # -----------------------------------------------------------------------
    map_fw = ng.nodes.new("ShaderNodeMapping")
    map_fw.inputs["Scale"].default_value = (3.6, 0.42, 5.8)
    map_fw.inputs["Rotation"].default_value = (0.34, 0.20, 0.44)
    ng.links.new(pos, map_fw.inputs["Vector"])

    w_dry = ng.nodes.new("ShaderNodeTexWave")
    w_dry.wave_type = "BANDS"
    w_dry.bands_direction = "DIAGONAL"
    w_dry.inputs["Scale"].default_value = 1.85
    w_dry.inputs["Distortion"].default_value = 16.0
    w_dry.inputs["Detail"].default_value = 6.0
    w_dry.inputs["Detail Roughness"].default_value = 0.74
    ng.links.new(map_fw.outputs["Vector"], w_dry.inputs["Vector"])

    map_hair = ng.nodes.new("ShaderNodeMapping")
    map_hair.inputs["Scale"].default_value = (10.5, 1.0, 15.0)
    map_hair.inputs["Rotation"].default_value = (0.34, 0.20, 0.44)
    ng.links.new(pos, map_hair.inputs["Vector"])

    n_hair = ng.nodes.new("ShaderNodeTexNoise")
    n_hair.inputs["Scale"].default_value = 1.6
    n_hair.inputs["Detail"].default_value = 7.0
    n_hair.inputs["Roughness"].default_value = 0.76
    n_hair.inputs["Distortion"].default_value = 1.25
    ng.links.new(map_hair.outputs["Vector"], n_hair.inputs["Vector"])

    fw_raw, _ = _math_op(ng, "MULTIPLY", _out_fac(w_dry), _out_fac(n_hair))
    flying_white, _ = _map_r(ng, fw_raw, 0.48, 0.78, 0.0, 0.75, clamp=True, interp="SMOOTHSTEP")

    # -----------------------------------------------------------------------
    # E. Delicate Fine Warm Xuan-Paper Fiber (PaperFiber — zero muddy sand!)
    # -----------------------------------------------------------------------
    map_pf = ng.nodes.new("ShaderNodeMapping")
    map_pf.inputs["Scale"].default_value = (2.4, 0.70, 2.2)
    map_pf.inputs["Rotation"].default_value = (0.12, -0.22, 0.55)
    ng.links.new(pos, map_pf.inputs["Vector"])

    n_pf1 = ng.nodes.new("ShaderNodeTexNoise")
    n_pf1.inputs["Scale"].default_value = 28.0
    n_pf1.inputs["Detail"].default_value = 8.0
    n_pf1.inputs["Roughness"].default_value = 0.68
    n_pf1.inputs["Distortion"].default_value = 0.65
    ng.links.new(map_pf.outputs["Vector"], n_pf1.inputs["Vector"])

    n_pf2 = ng.nodes.new("ShaderNodeTexNoise")
    n_pf2.inputs["Scale"].default_value = 7.5
    n_pf2.inputs["Detail"].default_value = 6.0
    n_pf2.inputs["Roughness"].default_value = 0.65
    ng.links.new(map_pf.outputs["Vector"], n_pf2.inputs["Vector"])

    pf_mix, _ = _math_op(
        ng, "ADD",
        _math_op(ng, "MULTIPLY", _out_fac(n_pf1), 0.58)[0],
        _math_op(ng, "MULTIPLY", _out_fac(n_pf2), 0.42)[0],
        clamp=True,
    )
    paper_fiber, _ = _map_r(ng, pf_mix, 0.30, 0.72, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # -----------------------------------------------------------------------
    # F. Soft Calligraphic Wet-Brush Contour (EdgeInk)
    # -----------------------------------------------------------------------
    lw = ng.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    wash_jit, _ = _map_r(ng, wash_bleed, 0.0, 1.0, -0.09, 0.09, clamp=False, interp="LINEAR")
    facing_j, _ = _math_op(ng, "ADD", lw.outputs["Facing"], wash_jit, clamp=True)
    edge_ink, _ = _map_r(ng, facing_j, 0.48, 0.82, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    ng.links.new(color_mask_acc, out_n.inputs["ColorMask"])
    ng.links.new(gold_rim_acc, out_n.inputs["GoldRim"])
    ng.links.new(charred_lead_acc, out_n.inputs["CharredLead"])
    ng.links.new(stipple_grain, out_n.inputs["StippleGrain"])
    ng.links.new(flying_white, out_n.inputs["FlyingWhite"])
    ng.links.new(edge_ink, out_n.inputs["EdgeInk"])
    ng.links.new(paper_fiber, out_n.inputs["PaperFiber"])
    ng.links.new(burst_tint_out, out_n.inputs["BurstTint"])
    ng.links.new(wash_bleed, out_n.inputs["WashBleed"])
    ng.links.new(v_climax.outputs[0], out_n.inputs["GlobalClimax"])
    ng.links.new(v_time.outputs[0], out_n.inputs["TimeAnim"])
    return ng


# ---------------------------------------------------------------------------
# 2. Core Ink-Wash (水墨晕染) + Rich Mineral Pigment (重彩) Material Builders
# ---------------------------------------------------------------------------
def _build_inkwash_mineral_material(
    name,
    ctrl_group,
    lit_color,
    mid_color,
    shadow_color,
    accent_color=None,
    mode="STANDARD",
    # Modes: "MOUNTAIN" | "MINI_MOUNTAIN" | "SNOW_GROUND" | "BLOSSOM_TREE" | "MAPLE" |
    #        "BAMBOO" | "ARCH" | "WOOD" | "PAVILION_RED" | "ROOF_TILE" | "CRANE" | "SAIL" | "STANDARD"
    ink_dark_bias=0.0,       # Shifts ink-wash density: >0 darker ink (wood/pavilion/tiles), <0 lighter (snow/crane)
    burst_tint_weight=0.38,  # How strongly each burst's unique 2-color pigment cloud tints this material
    gold_rim_strength=5.4,
    ink_edge_strength=0.68,
    always_colored=False,
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    pos = geom.outputs["Position"]
    norm = geom.outputs["Normal"]
    wash_bleed = ctrl.outputs["WashBleed"]
    stipple_sig = ctrl.outputs["StippleGrain"]
    burst_tint = ctrl.outputs["BurstTint"]

    # 1) Sculptural Lighting: Soft raking sun (72%) + EEVEE ShaderToRGB cast shadows (28%)
    rake_dot, _ = _vec_op(nt, "DOT_PRODUCT", norm, (0.68, -0.34, 0.65))
    rake_01, _ = _map_r(nt, rake_dot, -0.50, 0.74, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.88
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    lum = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2rgb.outputs["Color"], lum.inputs["Color"])
    lum_01, _ = _map_r(nt, lum.outputs["Val"], 0.62, 2.00, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    shade_core, _ = _math_op(
        nt, "ADD",
        _math_op(nt, "MULTIPLY", rake_01, 0.72)[0],
        _math_op(nt, "MULTIPLY", lum_01, 0.28)[0],
        clamp=True,
    )

    # Organic Painterly Brushstroke & Rock-Cun (皴笔) Facet Modulation
    coord_scale = 26.0 if mode == "MINI_MOUNTAIN" else 1.0
    p_scaled, _ = _vec_op(nt, "SCALE", pos, scale=coord_scale)

    map_stroke = nt.nodes.new("ShaderNodeMapping")
    if mode in ("MOUNTAIN", "MINI_MOUNTAIN"):
        map_stroke.inputs["Scale"].default_value = (2.0, 2.0, 0.34)
        map_stroke.inputs["Rotation"].default_value = (0.0, 0.18, 0.32)
    elif mode in ("BAMBOO", "WOOD", "PAVILION_RED"):
        map_stroke.inputs["Scale"].default_value = (3.5, 3.5, 0.28)
    else:
        map_stroke.inputs["Scale"].default_value = (1.4, 1.4, 1.4)
    nt.links.new(p_scaled, map_stroke.inputs["Vector"])

    n_stroke = nt.nodes.new("ShaderNodeTexNoise")
    n_stroke.inputs["Scale"].default_value = 0.82 if mode in ("MOUNTAIN", "MINI_MOUNTAIN") else 1.85
    n_stroke.inputs["Detail"].default_value = 7.0
    n_stroke.inputs["Roughness"].default_value = 0.68
    n_stroke.inputs["Distortion"].default_value = 0.72
    nt.links.new(map_stroke.outputs["Vector"], n_stroke.inputs["Vector"])
    stroke_fac = _out_fac(n_stroke)

    # Soft wet-edge watercolor bleed offset (水渍晕开)
    wash_off, _ = _map_r(nt, wash_bleed, 0.0, 1.0, -0.15, 0.15, clamp=False, interp="LINEAR")
    stroke_off, _ = _map_r(nt, stroke_fac, 0.28, 0.72, -0.14, 0.11, clamp=True, interp="SMOOTHSTEP")
    shade_wash, _ = _math_op(
        nt, "ADD",
        _math_op(ng_or_nt := nt, "ADD", shade_core, stroke_off)[0],
        wash_off,
        clamp=True,
    )
    _ = ng_or_nt

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(norm, sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep_p.inputs["Vector"])

    # -----------------------------------------------------------------------
    # A. OUTSIDE BURSTS (ColorMask == 0): Authentic Wet Ink-Wash (水墨晕染)!
    # -----------------------------------------------------------------------
    # Delicate warm Xuan paper base (subtle fiber, zero harsh dark speckles)
    paper_base, _ = _mix_color(nt, ctrl.outputs["PaperFiber"], XUAN_FIBER_SUBTLE, XUAN_IVORY)

    # Shift shade_wash by ink_dark_bias for material ink weight
    ink_val_raw, _ = _math_op(nt, "SUBTRACT", shade_wash, float(ink_dark_bias), clamp=True)

    # Subtle FlyingWhite (飞白) ONLY on mountain rock texture strokes (皴笔)!
    if mode in ("MOUNTAIN", "MINI_MOUNTAIN"):
        rock_mid_gate, _ = _map_r(nt, ink_val_raw, 0.16, 0.62, 0.0, 1.0, clamp=True)
        fw_rock, _ = _math_op(
            nt, "MULTIPLY",
            _math_op(nt, "MULTIPLY", ctrl.outputs["FlyingWhite"], rock_mid_gate)[0],
            0.22,
        )
        ink_val, _ = _math_op(nt, "ADD", ink_val_raw, fw_rock, clamp=True)
    else:
        ink_val = ink_val_raw

    # Smooth 4-stage Wet-Ink Wash Ramp: 浓墨 -> 中墨 -> 淡墨 -> 宣纸留白!
    ramp_ink = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ink.color_ramp.interpolation = "B_SPLINE"
    ramp_ink.color_ramp.elements[0].position = 0.08
    ramp_ink.color_ramp.elements[0].color = SUMI_DEEP
    ramp_ink.color_ramp.elements[1].position = 0.88
    ramp_ink.color_ramp.elements[1].color = XUAN_IVORY
    e_mid = ramp_ink.color_ramp.elements.new(0.34)
    e_mid.color = SUMI_MID
    e_pale = ramp_ink.color_ramp.elements.new(0.62)
    e_pale.color = SUMI_PALE
    nt.links.new(ink_val, ramp_ink.inputs["Fac"])

    # Blend subtle Xuan paper warmth into pale-wash & highlight zones
    paper_show, _ = _map_r(nt, ink_val, 0.56, 0.92, 0.0, 0.78, clamp=True, interp="SMOOTHSTEP")
    ink_wash_col, _ = _mix_color(nt, paper_show, ramp_ink.outputs["Color"], paper_base)

    # Apply StippleGrain ONLY inside dark sumi-ink shadow areas at ~0.30 strength!
    dark_shadow_mask, _ = _map_r(nt, ink_val, 0.0, 0.38, 1.0, 0.0, clamp=True, interp="SMOOTHSTEP")
    shadow_grain_fac, _ = _math_op(
        nt, "MULTIPLY",
        _math_op(ng_nt := nt, "MULTIPLY", dark_shadow_mask, stipple_sig)[0],
        0.30,
        clamp=True,
    )
    _ = ng_nt
    ink_body, _ = _mix_color(nt, shadow_grain_fac, ink_wash_col, (0.008, 0.010, 0.016, 1.0))

    # Subtle watercolor wet-edge capillary ring (水渍微晕) around mid-tone washes
    ring_dist, _ = _math_op(nt, "ABSOLUTE", _math_op(nt, "SUBTRACT", wash_bleed, 0.52)[0])
    wet_ring, _ = _map_r(nt, ring_dist, 0.0, 0.14, 0.14, 0.0, clamp=True)
    ring_mid_mask, _ = _map_r(nt, ink_val, 0.24, 0.78, 1.0, 0.15, clamp=True)
    ink_body, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", wet_ring, ring_mid_mask)[0], ink_body, SUMI_MID)

    # -----------------------------------------------------------------------
    # B. INSIDE BURSTS (ColorMask == 1): Rich 8-Pigment Heavy Mineral Impasto!
    # -----------------------------------------------------------------------
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.interpolation = "EASE"
    ramp_c.color_ramp.elements[0].position = 0.10
    ramp_c.color_ramp.elements[0].color = shadow_color
    ramp_c.color_ramp.elements[1].position = 0.82
    ramp_c.color_ramp.elements[1].color = lit_color
    em_c = ramp_c.color_ramp.elements.new(0.45)
    em_c.color = mid_color
    nt.links.new(shade_wash, ramp_c.inputs["Fac"])
    painted = ramp_c.outputs["Color"]

    # Optional secondary mineral accent swirled via organic wash_bleed
    if accent_color is not None:
        acc_fac, _ = _map_r(nt, wash_bleed, 0.38, 0.84, 0.0, 0.52, clamp=True, interp="SMOOTHSTEP")
        painted, _ = _mix_color(nt, acc_fac, painted, accent_color)

    # Mode-specific rich artistic details (both Ink-Wash & Mineral Pigment states!)
    if mode in ("MOUNTAIN", "MINI_MOUNTAIN"):
        if mode == "MINI_MOUNTAIN":
            z_ochre_max = 0.075
            z_teal_min, z_teal_max = 0.045, 0.185
            z_snow_min, z_snow_max = 0.145, 0.285
        else:
            z_ochre_max = 6.5
            z_teal_min, z_teal_max = 4.0, 21.0
            z_snow_min, z_snow_max = 12.5, 27.5

        # 1) Warm Burnt Sienna / Ochre (赭石) foothills blending into Ultramarine/Azurite (群青/石青) base!
        ochre_h, _ = _map_r(nt, sep_p.outputs["Z"], 0.0, z_ochre_max, 0.58, 0.0, clamp=True)
        ochre_w, _ = _math_op(nt, "MULTIPLY", ochre_h, _map_r(nt, wash_bleed, 0.20, 0.80, 0.45, 1.0, clamp=True)[0])
        ochre_col, _ = _mix_color(nt, shade_wash, (0.28, 0.085, 0.020, 1.0), PIGMENT_ZHESHI)
        painted, _ = _mix_color(nt, ochre_w, painted, ochre_col)

        # 2) Lush Malachite Green (石绿) upper mountain slopes
        qh_raw, _ = _map_r(nt, sep_p.outputs["Z"], z_teal_min, z_teal_max, 0.0, 1.0, clamp=True)
        qh_bleed, _ = _math_op(nt, "ADD", qh_raw, _math_op(nt, "MULTIPLY", wash_off, 1.4)[0], clamp=True)
        mal_col, _ = _mix_color(nt, shade_wash, (0.006, 0.22, 0.24, 1.0), PIGMENT_SHILV)
        painted, _ = _mix_color(nt, qh_bleed, painted, mal_col)

        # 3) Burnished Gold (泥金) mineral veins gleaming along sharp upper rock ridges!
        ridge_h, _ = _map_r(nt, qh_raw, 0.30, 0.85, 0.0, 1.0, clamp=True)
        ridge_c, _ = _map_r(nt, stroke_fac, 0.58, 0.74, 0.0, 1.0, clamp=True)
        gold_vein, _ = _math_op(nt, "MULTIPLY", _math_op(nt, "MULTIPLY", ridge_h, ridge_c)[0], 0.52)
        painted, _ = _mix_color(nt, gold_vein, painted, PIGMENT_NIJIN)

        # 4) Soft snow crests on upward summits
        h_snow, _ = _map_r(nt, sep_p.outputs["Z"], z_snow_min, z_snow_max, 0.0, 1.0, clamp=True)
        n_snow, _ = _map_r(nt, sep_n.outputs["Z"], 0.38, 0.78, 0.0, 1.0, clamp=True)
        snow_score, _ = _math_op(
            nt, "ADD",
            _math_op(nt, "ADD", _math_op(nt, "MULTIPLY", h_snow, 0.52)[0], _math_op(nt, "MULTIPLY", n_snow, 0.52)[0])[0],
            wash_off,
        )
        snow_cap, _ = _map_r(nt, snow_score, 0.62, 0.78, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
        snow_col, _ = _mix_color(nt, shade_wash, (0.24, 0.44, 0.78, 1.0), (0.94, 0.95, 0.97, 1.0))
        painted, _ = _mix_color(nt, snow_cap, painted, snow_col)
        ink_body, _ = _mix_color(nt, snow_cap, ink_body, paper_base)

        # Subtle FlyingWhite (飞白) paper tooth ONLY on mountain rock strokes
        fw_col, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["FlyingWhite"], 0.08)
        painted, _ = _mix_color(nt, fw_col, painted, XUAN_IVORY)

    elif mode in ("BLOSSOM_TREE", "MAPLE"):
        # Soft snow dusting on top of blossom/maple crowns
        top_score, _ = _math_op(nt, "ADD", sep_n.outputs["Z"], _math_op(nt, "MULTIPLY", wash_off, 1.2)[0])
        snow_crown, _ = _map_r(nt, top_score, 0.62, 0.80, 0.0, 0.68, clamp=True, interp="SMOOTHSTEP")
        painted, _ = _mix_color(nt, snow_crown, painted, (0.94, 0.94, 0.96, 1.0))
        ink_body, _ = _mix_color(nt, snow_crown, ink_body, paper_base)

    elif mode == "BAMBOO":
        # Classic subtle horizontal bamboo culm node rings (竹节)
        z_ring_mod, _ = _math_op(nt, "PINGPONG", _math_op(nt, "MULTIPLY", sep_p.outputs["Z"], 1.35)[0], 1.0)
        node_ring, _ = _map_r(nt, z_ring_mod, 0.90, 0.99, 0.0, 0.45, clamp=True)
        painted, _ = _mix_color(nt, node_ring, painted, (0.015, 0.24, 0.18, 1.0))
        ink_body, _ = _mix_color(nt, node_ring, ink_body, SUMI_DEEP)

        # Warm gamboge-gold sunlit leaf tips
        sun_tips, _ = _map_r(nt, sep_n.outputs["Z"], 0.48, 0.88, 0.0, 0.34, clamp=True)
        painted, _ = _mix_color(nt, sun_tips, painted, PIGMENT_TENGHUANG)

    elif mode == "ARCH":
        # Subtle carved masonry joints + soft snow bridge deck
        vor_stone = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_stone.feature = "DISTANCE_TO_EDGE"
        vor_stone.inputs["Scale"].default_value = 1.75
        vor_stone.inputs["Randomness"].default_value = 0.42
        nt.links.new(pos, vor_stone.inputs["Vector"])
        mortar, _ = _map_r(nt, vor_stone.outputs["Distance"], 0.0, 0.042, 0.68, 0.0, clamp=True)
        painted, _ = _mix_color(nt, mortar, painted, (0.015, 0.04, 0.12, 1.0))
        ink_body, _ = _mix_color(nt, mortar, ink_body, SUMI_DEEP)

        top_arch, _ = _math_op(nt, "ADD", sep_n.outputs["Z"], wash_off)
        snow_deck, _ = _map_r(nt, top_arch, 0.58, 0.74, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
        painted, _ = _mix_color(nt, snow_deck, painted, (0.92, 0.94, 0.97, 1.0))
        ink_body, _ = _mix_color(nt, snow_deck, ink_body, paper_base)

    elif mode == "PAVILION_RED":
        # Imperial vermilion lacquer with subtle golden trim glints along upward edges
        gold_trim, _ = _map_r(nt, sep_n.outputs["Z"], 0.72, 0.96, 0.0, 0.42, clamp=True)
        painted, _ = _mix_color(nt, gold_trim, painted, PIGMENT_NIJIN)

    elif mode == "ROOF_TILE":
        # Procedural curved roof tile rib fluting (琉璃瓦楞) + snow along upper roof ridges
        wave_tile = nt.nodes.new("ShaderNodeTexWave")
        wave_tile.wave_type = "BANDS"
        wave_tile.bands_direction = "X"
        wave_tile.inputs["Scale"].default_value = 3.2
        wave_tile.inputs["Distortion"].default_value = 0.6
        nt.links.new(pos, wave_tile.inputs["Vector"])
        rib_dark, _ = _map_r(nt, _out_fac(wave_tile), 0.15, 0.55, 0.42, 0.0, clamp=True)
        painted, _ = _mix_color(nt, rib_dark, painted, (0.008, 0.025, 0.12, 1.0))
        ink_body, _ = _mix_color(nt, rib_dark, ink_body, SUMI_DEEP)

        # Burnished gold imperial ridge accents + delicate snow trim on flat upper ledges
        ridge_snow, _ = _map_r(nt, sep_n.outputs["Z"], 0.66, 0.88, 0.0, 0.78, clamp=True)
        painted, _ = _mix_color(nt, ridge_snow, painted, (0.92, 0.94, 0.97, 1.0))
        ink_body, _ = _mix_color(nt, ridge_snow, ink_body, paper_base)

    elif mode == "CRANE":
        # Classic Chinese ink crane: luminous ivory body + sumi-black trailing wingtips/tail + cinnabar crown hint!
        tip_wave, _ = _map_r(nt, stroke_fac, 0.66, 0.82, 0.0, 1.0, clamp=True)
        rear_wing, _ = _map_r(nt, sep_n.outputs["Z"], -0.35, 0.18, 0.72, 0.0, clamp=True)
        wingtip_mask, _ = _math_op(nt, "MULTIPLY", tip_wave, rear_wing, clamp=True)
        ink_body, _ = _mix_color(nt, wingtip_mask, ink_body, SUMI_DEEP)
        painted, _ = _mix_color(nt, wingtip_mask, painted, (0.015, 0.028, 0.095, 1.0))

        # Subtle cinnabar crown & golden rim light in colored state
        warm_rim, _ = _map_r(nt, ctrl.outputs["EdgeInk"], 0.25, 0.85, 0.0, 0.32, clamp=True)
        painted, _ = _mix_color(nt, warm_rim, painted, PIGMENT_NIJIN)

    elif mode == "SAIL":
        # Horizontal bamboo sail battens (帆骨) & warm gilded parchment cloth
        z_bat, _ = _math_op(nt, "PINGPONG", _math_op(nt, "MULTIPLY", sep_p.outputs["Z"], 1.15)[0], 1.0)
        batten, _ = _map_r(nt, z_bat, 0.92, 0.99, 0.0, 0.55, clamp=True)
        painted, _ = _mix_color(nt, batten, painted, (0.28, 0.09, 0.025, 1.0))
        ink_body, _ = _mix_color(nt, batten, ink_body, SUMI_DEEP)

    # -----------------------------------------------------------------------
    # C. Blend Each Burst's Unique Dual-Pigment Cloud (BurstTint) Organically!
    # -----------------------------------------------------------------------
    if (not always_colored) and burst_tint_weight > 0.001:
        bt_mod, _ = _math_op(
            nt, "MULTIPLY",
            float(burst_tint_weight),
            _map_r(nt, wash_bleed, 0.12, 0.88, 0.45, 1.0, clamp=True)[0],
            clamp=True,
        )
        # Preserve sculptural chiaroscuro value while infusing the burst's vivid dual-pigment cloud!
        lit_bt_scale, _ = _map_r(nt, shade_wash, 0.0, 1.0, 0.34, 1.12, clamp=True)
        tinted_cloud, _ = _vec_op(nt, "SCALE", burst_tint, scale=lit_bt_scale)
        painted, _ = _mix_color(nt, bt_mod, painted, tinted_cloud)

    # Subtle dark mineral pigment depth ONLY in deep shadow pockets (StippleGrain ~0.28 in darks)
    col_dark_mask, _ = _map_r(nt, shade_wash, 0.0, 0.36, 1.0, 0.0, clamp=True)
    col_grain_fac, _ = _math_op(
        nt, "MULTIPLY",
        _math_op(nt, "MULTIPLY", col_dark_mask, stipple_sig)[0],
        0.26,
        clamp=True,
    )
    deep_pig = (shadow_color[0] * 0.55, shadow_color[1] * 0.55, shadow_color[2] * 0.65, 1.0)
    painted, _ = _mix_color(nt, col_grain_fac, painted, deep_pig)

    # Soft calligraphic wet-brush silhouette contours on both states
    edge_bw, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], float(ink_edge_strength), clamp=True)
    ink_final, _ = _mix_color(nt, edge_bw, ink_body, SUMI_DEEP)

    edge_col, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["EdgeInk"], float(ink_edge_strength) * 0.48, clamp=True)
    painted_final, _ = _mix_color(nt, edge_col, painted, (0.014, 0.022, 0.068, 1.0))

    # -----------------------------------------------------------------------
    # D. Wet-Ink Bleed Frontier + Soft Wider Molten-Gold Bleed Wavefront!
    # -----------------------------------------------------------------------
    if always_colored:
        surf_col = painted_final
        gold_s = 0.0
    else:
        blended, _ = _mix_color(nt, ctrl.outputs["ColorMask"], ink_final, painted_final)
        # Soft wet-ink capillary bleed leading edge
        lead_soft, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["CharredLead"], 0.78, clamp=True)
        surf_col, _ = _mix_color(nt, lead_soft, blended, SUMI_BLEED_LEAD)
        # Warm golden pigment halo blended gently into base color along wavefront for watercolor bleed feel!
        gold_halo, _ = _map_r(ng_n := nt, ctrl.outputs["GoldRim"], 0.05, 0.75, 0.0, 0.45, clamp=True)
        _ = ng_n
        surf_col, _ = _mix_color(nt, gold_halo, surf_col, PIGMENT_NIJIN)
        gold_s, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], float(gold_rim_strength))

    em_base = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(surf_col, em_base.inputs["Color"])
    em_base.inputs["Strength"].default_value = 0.98

    if always_colored:
        nt.links.new(em_base.outputs["Emission"], out.inputs["Surface"])
    else:
        em_gold = nt.nodes.new("ShaderNodeEmission")
        em_gold.inputs["Color"].default_value = MOLTEN_GOLD_RGB
        nt.links.new(gold_s, em_gold.inputs["Strength"])

        add_s = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(em_base.outputs["Emission"], add_s.inputs[0])
        nt.links.new(em_gold.outputs["Emission"], add_s.inputs[1])
        nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])

    return mat


def _build_inkwash_ice_river_material(ctrl_group, always_colored=False):
    """
    Silky reflective canyon waterway:
      - Ink-Wash (0): Wet pine-soot mirror reflections, soft pale-ink mist drifts & delicate ice fissures.
      - Mineral Pigment (1): Rich Azurite-Ultramarine + Malachite-Jade water reflecting BurstTint clouds!
    """
    name = "Mat_MiniIceRiver" if always_colored else "Mat_CanyonIceRiver"
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    coord_scale = 22.0 if always_colored else 1.0
    pos_s, _ = _vec_op(nt, "SCALE", geom.outputs["Position"], scale=coord_scale)

    # Organic additive domain warp for delicate ice/water current lines
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 0.25
    n_warp.inputs["Detail"].default_value = 6.0
    n_warp.inputs["Roughness"].default_value = 0.65
    nt.links.new(pos_s, n_warp.inputs["Vector"])

    w_cent, _ = _vec_op(nt, "ADD", n_warp.outputs["Color"], (-0.5, -0.5, -0.5))
    w_off, _ = _vec_op(nt, "SCALE", w_cent, scale=2.4)
    wpos, _ = _vec_op(nt, "ADD", pos_s, w_off)

    vor_crack = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_crack.feature = "DISTANCE_TO_EDGE"
    vor_crack.inputs["Scale"].default_value = 0.32
    vor_crack.inputs["Randomness"].default_value = 1.0
    nt.links.new(wpos, vor_crack.inputs["Vector"])
    cracks, _ = _map_r(nt, vor_crack.outputs["Distance"], 0.0, 0.015, 0.82, 0.0, clamp=True)

    # Soft wet-ink mist/frost wash across the ice surface (NO harsh stipple dots!)
    n_frost = nt.nodes.new("ShaderNodeTexNoise")
    n_frost.inputs["Scale"].default_value = 0.22
    n_frost.inputs["Detail"].default_value = 6.0
    n_frost.inputs["Roughness"].default_value = 0.65
    n_frost.inputs["Distortion"].default_value = 1.15
    nt.links.new(pos_s, n_frost.inputs["Vector"])
    frost_mask, _ = _map_r(nt, _out_fac(n_frost), 0.44, 0.68, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # Outside bursts: Silky wet sumi-ink mirror ice + soft pale-ink frost veils + ivory cracks
    ink_deep, _ = _mix_color(nt, ctrl.outputs["WashBleed"], (0.045, 0.055, 0.075, 1.0), (0.16, 0.18, 0.21, 1.0))
    ink_ice, _ = _mix_color(nt, frost_mask, ink_deep, (0.84, 0.83, 0.79, 1.0))
    ink_ice, _ = _mix_color(nt, cracks, ink_ice, XUAN_IVORY)

    # Inside bursts: Deep Azurite-Ultramarine + Malachite-Jade mineral mirror infused with BurstTint!
    mineral_water, _ = _mix_color(nt, _out_fac(n_frost), (0.010, 0.075, 0.34, 1.0), PIGMENT_FEICUI)
    if not always_colored:
        bt_water, _ = _vec_op(nt, "SCALE", ctrl.outputs["BurstTint"], scale=0.68)
        mineral_water, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", ctrl.outputs["WashBleed"], 0.42)[0], mineral_water, bt_water)
    col_ice, _ = _mix_color(nt, frost_mask, mineral_water, (0.44, 0.80, 0.90, 1.0))
    col_ice, _ = _mix_color(nt, cracks, col_ice, (0.88, 0.96, 1.0, 1.0))

    if always_colored:
        base_col = col_ice
    else:
        blended, _ = _mix_color(nt, ctrl.outputs["ColorMask"], ink_ice, col_ice)
        lead_s, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["CharredLead"], 0.75, clamp=True)
        base_col, _ = _mix_color(nt, lead_s, blended, SUMI_BLEED_LEAD)

    rough, _ = _map_r(nt, frost_mask, 0.0, 1.0, 0.04, 0.30, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.33
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.88
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    if not always_colored:
        gold_s, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 5.6)
        bsdf.inputs["Emission Color"].default_value = MOLTEN_GOLD_RGB
        nt.links.new(gold_s, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sky_cloud_material(ctrl_group):
    """
    Filled Layered Ink-to-Sunset Sky Clouds (淡墨云层 -> 金红晚霞 & 青绿霞光):
      - Before bursts: Soft layered pale-to-mid ink wash clouds with warm Xuan-paper silver linings.
      - During bursts / climax (ColorMask / GlobalClimax -> 1): Luminous golden-crimson sunset clouds
        (金红晚霞), vibrant azure-cyan sky washes, and soft molten-gold bleed!
      - Shadow rays forced Transparent so sky clouds never cast dark shadows onto canyon terrain.
    """
    mat = bpy.data.materials.new("Mat_InkSunsetSkyCloud")
    _set_blended_alpha(mat)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38

    pos = geom.outputs["Position"]
    norm = geom.outputs["Normal"]
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(norm, sep_n.inputs["Vector"])

    # Gentle horizontal billowing drift animated via TimeAnim
    drift_x, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["TimeAnim"], 1.35)
    drift_y, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["TimeAnim"], 0.45)
    comb_drift = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(drift_x, comb_drift.inputs["X"])
    nt.links.new(drift_y, comb_drift.inputs["Y"])
    comb_drift.inputs["Z"].default_value = 0.0

    pos_drift, _ = _vec_op(nt, "ADD", pos, comb_drift.outputs["Vector"])
    map_c = nt.nodes.new("ShaderNodeMapping")
    map_c.inputs["Scale"].default_value = (0.018, 0.018, 0.045)
    nt.links.new(pos_drift, map_c.inputs["Vector"])

    n_cloud1 = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud1.inputs["Scale"].default_value = 1.6
    n_cloud1.inputs["Detail"].default_value = 6.0
    n_cloud1.inputs["Roughness"].default_value = 0.62
    n_cloud1.inputs["Distortion"].default_value = 1.25
    ng_l = nt.links
    ng_l.new(map_c.outputs["Vector"], n_cloud1.inputs["Vector"])

    n_cloud2 = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud2.inputs["Scale"].default_value = 4.2
    n_cloud2.inputs["Detail"].default_value = 5.0
    n_cloud2.inputs["Roughness"].default_value = 0.58
    ng_l.new(map_c.outputs["Vector"], n_cloud2.inputs["Vector"])

    cloud_dens, _ = _math_op(
        nt, "ADD",
        _math_op(nt, "MULTIPLY", _out_fac(n_cloud1), 0.68)[0],
        _math_op(nt, "MULTIPLY", _out_fac(n_cloud2), 0.32)[0],
        clamp=True,
    )
    # Top-lit shading + organic cloud thickness
    up_fac, _ = _map_r(nt, sep_n.outputs["Z"], -0.55, 0.72, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    shade_cloud, _ = _math_op(
        nt, "ADD",
        _math_op(nt, "MULTIPLY", up_fac, 0.62)[0],
        _math_op(nt, "MULTIPLY", cloud_dens, 0.38)[0],
        clamp=True,
    )

    # 1) Ink-Wash State (0): Layered Pale Ink Clouds (淡墨云层 -> 中墨云底 + 宣纸云边)
    ramp_ink = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ink.color_ramp.interpolation = "B_SPLINE"
    ramp_ink.color_ramp.elements[0].position = 0.14
    ramp_ink.color_ramp.elements[0].color = (0.34, 0.37, 0.42, 1.0)  # soft cool ink underbelly
    ramp_ink.color_ramp.elements[1].position = 0.86
    ramp_ink.color_ramp.elements[1].color = (0.92, 0.90, 0.85, 1.0)  # warm Xuan-paper cloud crest
    e_cm = ramp_ink.color_ramp.elements.new(0.48)
    e_cm.color = (0.64, 0.65, 0.66, 1.0)                             # pale mist ink (淡墨)
    ng_l.new(shade_cloud, ramp_ink.inputs["Fac"])
    ink_cloud_col = ramp_ink.outputs["Color"]

    # 2) Burst / Climax State (1): Luminous Golden-Crimson Sunset Clouds (金红晚霞) + Azure-Cyan Sky Washes!
    ramp_sun = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sun.color_ramp.interpolation = "B_SPLINE"
    ramp_sun.color_ramp.elements[0].position = 0.08
    ramp_sun.color_ramp.elements[0].color = (0.045, 0.090, 0.440, 1.0)  # deep twilight ultramarine-azurite belly
    ramp_sun.color_ramp.elements[1].position = 0.88
    ramp_sun.color_ramp.elements[1].color = (1.000, 0.680, 0.120, 1.0)  # rich burnished gold rim (泥金)
    e_s1 = ramp_sun.color_ramp.elements.new(0.36)
    e_s1.color = (0.720, 0.035, 0.220, 1.0)                             # deep carmine sunset heart (胭脂)
    e_s2 = ramp_sun.color_ramp.elements.new(0.64)
    e_s2.color = (0.940, 0.190, 0.045, 1.0)                             # blazing cinnabar-amber flame (朱砂霞)
    ng_l.new(shade_cloud, ramp_sun.inputs["Fac"])

    # Swirl azure-cyan sky wash & BurstTint cleanly in distinct cloud bands (no muddy complementary mix!)
    azure_swirl, _ = _map_r(nt, _out_fac(n_cloud1), 0.62, 0.86, 0.0, 0.48, clamp=True, interp="SMOOTHSTEP")
    sunset_col, _ = _mix_color(nt, azure_swirl, ramp_sun.outputs["Color"], PIGMENT_SHIQING)
    sunset_col, _ = _mix_color(nt, 0.18, sunset_col, ctrl.outputs["BurstTint"])

    # Link directly to ColorMask AND GlobalClimax sweep so distant high clouds also ignite at climax!
    sweep_bias, _ = _map_r(nt, _out_fac(n_cloud1), 0.22, 0.78, 0.72, 1.15, clamp=True)
    global_sky_fac, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GlobalClimax"], sweep_bias, clamp=True)
    sky_color_fac, _ = _math_op(nt, "MAXIMUM", ctrl.outputs["ColorMask"], global_sky_fac, clamp=True)

    cloud_col, _ = _mix_color(nt, sky_color_fac, ink_cloud_col, sunset_col)
    # Molten-gold wavefront glow along cloud seams
    cloud_col, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 0.65, clamp=True)[0], cloud_col, PIGMENT_NIJIN)

    # Keep AgX saturation rich while letting golden-crimson sunset rims softly bloom
    rim_warm, _ = _map_r(nt, shade_cloud, 0.58, 0.92, 0.0, 0.28, clamp=True)
    base_sun_str, _ = _map_r(nt, sky_color_fac, 0.0, 1.0, 0.95, 1.12, clamp=True)
    cloud_str, _ = _math_op(nt, "ADD", base_sun_str, _math_op(nt, "MULTIPLY", rim_warm, sky_color_fac)[0])
    rim_boost, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 2.6)
    final_str, _ = _math_op(nt, "ADD", cloud_str, rim_boost)

    em = nt.nodes.new("ShaderNodeEmission")
    ng_l.new(cloud_col, em.inputs["Color"])
    ng_l.new(final_str, em.inputs["Strength"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    # Solid painterly cloud core (0.80..0.95) softly feathered at thin edges so sky feels full, NEVER empty!
    edge_soft, _ = _map_r(nt, lw.outputs["Facing"], 0.0, 0.85, 0.94, 0.34, clamp=True, interp="SMOOTHSTEP")
    dens_alpha, _ = _map_r(nt, cloud_dens, 0.22, 0.68, 0.42, 0.96, clamp=True, interp="SMOOTHSTEP")
    cloud_alpha, _ = _math_op(nt, "MULTIPLY", edge_soft, dens_alpha, clamp=True)

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    ng_l.new(cloud_alpha, mix_vis.inputs[0])
    ng_l.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    ng_l.new(em.outputs["Emission"], mix_vis.inputs[2])

    # Disable shadow casting cleanly via LightPath
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    ng_l.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs[0])
    ng_l.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    ng_l.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    ng_l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_far_mist_mountain_material(ctrl_group):
    """
    Receding Layered Far Horizon Mountain Silhouettes (远山淡墨层叠 -> 青绿金霞远山):
      - Before bursts: Authentic multi-layer misty pale ink silhouettes fading softly into mist at the base.
      - After bursts / climax (ColorMask / GlobalClimax -> 1): Atmospheric Azurite-Ultramarine,
        Malachite-Cyan, and Golden-Crimson sunset ridges glowing against the sky!
    """
    mat = bpy.data.materials.new("Mat_FarMistMountain")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    cam_data = nt.nodes.new("ShaderNodeCameraData")

    pos = geom.outputs["Position"]
    norm = geom.outputs["Normal"]
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep_p.inputs["Vector"])

    # Distance-based receding atmospheric layering (三远法: nearer = deeper ink, farther = paler mist!)
    vdist = cam_data.outputs["View Distance"]
    dist_fade, _ = _map_r(nt, vdist, 120.0, 560.0, 0.0, 0.58, clamp=True, interp="SMOOTHSTEP")

    # Height-based valley mist veiling ONLY the lower foothills (山脚云雾缠腰)
    base_mist, _ = _map_r(nt, sep_p.outputs["Z"], -2.0, 14.0, 0.56, 0.0, clamp=True, interp="SMOOTHSTEP")
    ridge_crest, _ = _map_r(nt, sep_p.outputs["Z"], 20.0, 72.0, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    rake, _ = _vec_op(nt, "DOT_PRODUCT", norm, (0.65, -0.30, 0.70))
    rake_01, _ = _map_r(nt, rake, -0.45, 0.75, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    wash_val, _ = _math_op(
        nt, "ADD",
        _math_op(nt, "MULTIPLY", rake_01, 0.60)[0],
        _math_op(nt, "MULTIPLY", ctrl.outputs["WashBleed"], 0.40)[0],
        clamp=True,
    )

    # 1) Ink-Wash State (0): Crisp Layered Pale/Mid Ink Silhouettes (远山淡墨层叠)
    ink_sil, _ = _mix_color(nt, wash_val, (0.14, 0.17, 0.22, 1.0), (0.46, 0.49, 0.54, 1.0))
    ink_recede, _ = _mix_color(nt, dist_fade, ink_sil, (0.68, 0.70, 0.72, 1.0))
    ink_final, _ = _mix_color(nt, base_mist, ink_recede, (0.88, 0.87, 0.83, 1.0))

    # 2) Burst / Climax State (1): Rich Ultramarine-Azurite-Malachite Silhouettes + Golden Sunset Crests!
    # (Avoids mixing complementary orange + cyan into grey!)
    col_body, _ = _mix_color(nt, wash_val, (0.015, 0.055, 0.36, 1.0), PIGMENT_SHIQING)
    mal_band, _ = _map_r(nt, ctrl.outputs["WashBleed"], 0.48, 0.84, 0.0, 0.55, clamp=True)
    col_body, _ = _mix_color(nt, mal_band, col_body, PIGMENT_SHILV)
    # Warm golden-crimson sunset rim grazing ONLY upper sunlit ridges
    sun_rim_fac, _ = _math_op(nt, "MULTIPLY", ridge_crest, _map_r(nt, rake_01, 0.45, 0.92, 0.0, 0.78, clamp=True)[0])
    col_crest, _ = _mix_color(nt, sun_rim_fac, col_body, (0.98, 0.48, 0.14, 1.0))
    col_tinted, _ = _mix_color(nt, 0.22, col_crest, ctrl.outputs["BurstTint"])
    # Atmospheric azure-violet distance haze & luminous jade-azure valley mist
    col_recede, _ = _mix_color(nt, dist_fade, col_tinted, (0.16, 0.28, 0.62, 1.0))
    col_final, _ = _mix_color(nt, base_mist, col_recede, (0.34, 0.66, 0.82, 1.0))

    # Transition smoothly via ColorMask OR GlobalClimax so distant horizon mountains also bloom!
    g_far, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GlobalClimax"], 0.94, clamp=True)
    far_fac, _ = _math_op(nt, "MAXIMUM", ctrl.outputs["ColorMask"], g_far, clamp=True)

    surf_col, _ = _mix_color(nt, far_fac, ink_final, col_final)
    em_base = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(surf_col, em_base.inputs["Color"])
    em_base.inputs["Strength"].default_value = 0.96

    em_gold = nt.nodes.new("ShaderNodeEmission")
    em_gold.inputs["Color"].default_value = MOLTEN_GOLD_RGB
    gold_s, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 4.2)
    nt.links.new(gold_s, em_gold.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em_base.outputs["Emission"], add_s.inputs[0])
    nt.links.new(em_gold.outputs["Emission"], add_s.inputs[1])
    nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_waterfall_material(ctrl_group):
    """
    Animated Cliffside Waterfall (悬崖白练瀑布 -> 翡翠石青彩瀑):
      - Vertical cascading flow animated cleanly via ctrl.outputs["TimeAnim"].
      - Ink-Wash (0): Silky Xuan-paper white cascade streaked with delicate pale ink wash.
      - Mineral Pigment (1): Shimmering Malachite-Jade & Azurite-Cyan water + BurstTint rainbow mist!
    """
    mat = bpy.data.materials.new("Mat_CliffWaterfall")
    _set_blended_alpha(mat)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")

    pos = geom.outputs["Position"]

    # Scroll Z upward in texture space so water streaks visibly cascade DOWNWARD!
    flow_z, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["TimeAnim"], 5.8)
    comb_flow = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_flow.inputs["X"].default_value = 0.0
    comb_flow.inputs["Y"].default_value = 0.0
    nt.links.new(flow_z, comb_flow.inputs["Z"])

    pos_flow, _ = _vec_op(nt, "ADD", pos, comb_flow.outputs["Vector"])
    map_wf = nt.nodes.new("ShaderNodeMapping")
    map_wf.inputs["Scale"].default_value = (1.6, 1.6, 0.24)
    nt.links.new(pos_flow, map_wf.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 2.4
    n_streak.inputs["Detail"].default_value = 7.0
    n_streak.inputs["Roughness"].default_value = 0.68
    n_streak.inputs["Distortion"].default_value = 0.85
    nt.links.new(map_wf.outputs["Vector"], n_streak.inputs["Vector"])

    n_foam = nt.nodes.new("ShaderNodeTexNoise")
    n_foam.inputs["Scale"].default_value = 6.5
    n_foam.inputs["Detail"].default_value = 6.0
    n_foam.inputs["Roughness"].default_value = 0.65
    nt.links.new(map_wf.outputs["Vector"], n_foam.inputs["Vector"])

    foam_fac, _ = _map_r(nt, _out_fac(n_streak), 0.30, 0.74, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    spray_fac, _ = _map_r(nt, _out_fac(n_foam), 0.42, 0.78, 0.0, 1.0, clamp=True)

    # 1) Ink-Wash Waterfall (0): Pale ink currents + luminous Xuan-paper silk foam
    ink_wf, _ = _mix_color(nt, foam_fac, (0.42, 0.45, 0.49, 1.0), (0.95, 0.94, 0.90, 1.0))
    ink_wf, _ = _mix_color(nt, spray_fac, ink_wf, (0.98, 0.97, 0.94, 1.0))

    # 2) Mineral Pigment Waterfall (1): Malachite-Jade + Azurite-Cyan + Iridescent BurstTint foam!
    col_wf_base, _ = _mix_color(nt, foam_fac, PIGMENT_SHIQING, (0.42, 0.92, 0.88, 1.0))
    col_wf_tint, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", ctrl.outputs["WashBleed"], 0.35)[0], col_wf_base, ctrl.outputs["BurstTint"])
    col_wf, _ = _mix_color(nt, spray_fac, col_wf_tint, (0.95, 0.99, 1.0, 1.0))

    surf_col, _ = _mix_color(nt, ctrl.outputs["ColorMask"], ink_wf, col_wf)
    surf_col, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", ctrl.outputs["CharredLead"], 0.55, clamp=True)[0], surf_col, SUMI_BLEED_LEAD)

    em_base = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(surf_col, em_base.inputs["Color"])
    wf_str, _ = _map_r(nt, spray_fac, 0.0, 1.0, 1.02, 1.38, clamp=True)
    nt.links.new(wf_str, em_base.inputs["Strength"])

    em_gold = nt.nodes.new("ShaderNodeEmission")
    em_gold.inputs["Color"].default_value = MOLTEN_GOLD_RGB
    gold_s, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 5.2)
    nt.links.new(gold_s, em_gold.inputs["Strength"])

    add_em = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em_base.outputs["Emission"], add_em.inputs[0])
    nt.links.new(em_gold.outputs["Emission"], add_em.inputs[1])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha_wf, _ = _map_r(nt, foam_fac, 0.0, 1.0, 0.56, 0.94, clamp=True)
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_wf, mix_vis.inputs[0])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(add_em.outputs["Shader"], mix_vis.inputs[2])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs[0])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_mist_ribbon_material(ctrl_group):
    """
    Soft Translucent River Mist Ribbons & Waterfall Splash Mist (河面低雾 / 彩雾烟岚):
      - Before bursts: Ethereal pale ink mist softly veiling the river and cliff bases.
      - Inside bursts / climax: Luminous golden-amber, rose-crimson & jade-azure glowing colored mist!
      - Shadow rays forced Transparent so mist never darkens underlying scenery.
    """
    mat = bpy.data.materials.new("Mat_RiverColoredMist")
    _set_blended_alpha(mat)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42

    pos = geom.outputs["Position"]

    drift_y, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["TimeAnim"], 1.15)
    drift_x, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["TimeAnim"], 0.40)
    comb_d = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(drift_x, comb_d.inputs["X"])
    nt.links.new(drift_y, comb_d.inputs["Y"])
    comb_d.inputs["Z"].default_value = 0.0

    pos_d, _ = _vec_op(nt, "ADD", pos, comb_d.outputs["Vector"])
    n_mist = nt.nodes.new("ShaderNodeTexNoise")
    n_mist.inputs["Scale"].default_value = 0.14
    n_mist.inputs["Detail"].default_value = 5.0
    n_mist.inputs["Roughness"].default_value = 0.58
    n_mist.inputs["Distortion"].default_value = 1.35
    nt.links.new(pos_d, n_mist.inputs["Vector"])

    mist_billow, _ = _map_r(nt, _out_fac(n_mist), 0.28, 0.76, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")

    # 1) Ink-Wash Mist (0): Soft pale-ink & warm Xuan mist
    ink_mist, _ = _mix_color(nt, mist_billow, (0.64, 0.66, 0.69, 1.0), (0.93, 0.91, 0.87, 1.0))

    # 2) Colored Mist (1): Glowing golden-peach, jade-cyan & BurstTint mist!
    col_mist_base, _ = _mix_color(nt, mist_billow, (0.45, 0.78, 0.88, 1.0), (1.0, 0.78, 0.42, 1.0))
    col_mist, _ = _mix_color(nt, 0.48, col_mist_base, ctrl.outputs["BurstTint"])

    mist_fac, _ = _math_op(
        nt, "MAXIMUM",
        ctrl.outputs["ColorMask"],
        _math_op(nt, "MULTIPLY", ctrl.outputs["GlobalClimax"], 0.55)[0],
        clamp=True,
    )
    surf_col, _ = _mix_color(nt, mist_fac, ink_mist, col_mist)
    surf_col, _ = _mix_color(nt, _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 0.65, clamp=True)[0], surf_col, PIGMENT_NIJIN)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(surf_col, em.inputs["Color"])
    mist_str, _ = _map_r(nt, mist_fac, 0.0, 1.0, 0.95, 1.24, clamp=True)
    gold_lift, _ = _math_op(nt, "MULTIPLY", ctrl.outputs["GoldRim"], 2.4)
    nt.links.new(_math_op(nt, "ADD", mist_str, gold_lift)[0], em.inputs["Strength"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    # Silky feathered alpha (0.04..0.46) so mist floats softly without ever looking like solid plastic ribbons!
    edge_fade, _ = _map_r(nt, lw.outputs["Facing"], 0.0, 0.82, 0.88, 0.14, clamp=True, interp="SMOOTHSTEP")
    alpha_m, _ = _math_op(nt, "MULTIPLY", _math_op(nt, "MULTIPLY", mist_billow, edge_fade)[0], 0.48, clamp=True)

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_m, mix_vis.inputs[0])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[2])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs[0])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_sparkling_emissive_material(name, core_color, rim_color, strength=10.5, noise_scale=18.0):
    """Painterly luminous mineral/gold emissive material for ink droplet, splash rings, and lanterns."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = float(noise_scale)
    nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], nz.inputs["Vector"])

    col, _ = _mix_color(nt, lw.outputs["Facing"], core_color, rim_color)
    spark, _ = _map_r(nt, _out_fac(nz), 0.24, 0.78, 0.82, 1.24, clamp=True, interp="SMOOTHSTEP")
    str_mod, _ = _math_op(nt, "MULTIPLY", float(strength), spark)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(str_mod, em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_all_materials(ctrl_group):
    """
    Build and return the complete 24-key dictionary of Chinese Ink-Wash (水墨晕染)
    & Rich 8-Pigment Heavy Mineral Impasto (丰富重彩) materials:
      - 14 Legacy Keys: ground, mountain, river, arch, wood, snow, plum, ginkgo, pink,
                        drop, ring, lantern, mini_mountain, mini_river
      - 10 New V4 Keys: sky_cloud, far_mist_mountain, pavilion_red, roof_tile, waterfall,
                        crane, maple, bamboo, sail, mist
    """
    mats = {}

    # -----------------------------------------------------------------------
    # 14 EXISTING KEYS (upgraded to lush v4 Ink-Wash + Rich 8-Pigment look)
    # -----------------------------------------------------------------------
    # 1. Canyon Snowbanks: soft pale ink-wash drifts -> azurite-tinted snow reflecting multi-color bursts
    mats["ground"] = _build_inkwash_mineral_material(
        "Mat_CanyonSnowGround",
        ctrl_group,
        lit_color=(0.94, 0.95, 0.97, 1.0),
        mid_color=(0.36, 0.60, 0.88, 1.0),
        shadow_color=(0.035, 0.14, 0.46, 1.0),
        accent_color=PIGMENT_FEICUI,
        mode="SNOW_GROUND",
        ink_dark_bias=-0.24,
        burst_tint_weight=0.42,
        gold_rim_strength=5.4,
        ink_edge_strength=0.45,
    )

    # 2. Towering 3D Canyon Mountains: Song wet ink-wash + subtle 飞白 -> 群青/石青/石绿/赭石/泥金重彩
    mats["mountain"] = _build_inkwash_mineral_material(
        "Mat_QinglvCobaltMountain",
        ctrl_group,
        lit_color=PIGMENT_SHILV,
        mid_color=PIGMENT_SHIQING,
        shadow_color=(0.014, 0.055, 0.42, 1.0),   # deep 群青 shadow core
        accent_color=PIGMENT_QUNQING,
        mode="MOUNTAIN",
        ink_dark_bias=0.04,
        burst_tint_weight=0.38,
        gold_rim_strength=5.6,
        ink_edge_strength=0.72,
    )

    # 3. Frozen / Flowing Canyon River
    mats["river"] = _build_inkwash_ice_river_material(ctrl_group, always_colored=False)

    # 4. Carved Chinese Snow Stone Arch Bridge
    mats["arch"] = _build_inkwash_mineral_material(
        "Mat_SnowStoneArch",
        ctrl_group,
        lit_color=(0.14, 0.56, 0.54, 1.0),
        mid_color=(0.04, 0.24, 0.48, 1.0),
        shadow_color=(0.015, 0.05, 0.22, 1.0),
        accent_color=PIGMENT_ZHESHI,
        mode="ARCH",
        ink_dark_bias=0.06,
        burst_tint_weight=0.30,
        gold_rim_strength=5.8,
        ink_edge_strength=0.74,
    )

    # 5. Gnarled Tree Trunks & Boat Hulls (浓墨 -> 赭石古木)
    mats["wood"] = _build_inkwash_mineral_material(
        "Mat_GnarledTimber",
        ctrl_group,
        lit_color=PIGMENT_ZHESHI,
        mid_color=(0.24, 0.08, 0.025, 1.0),
        shadow_color=(0.045, 0.016, 0.014, 1.0),
        accent_color=(0.45, 0.18, 0.04, 1.0),
        mode="WOOD",
        ink_dark_bias=0.28,
        burst_tint_weight=0.18,
        gold_rim_strength=5.0,
        ink_edge_strength=0.76,
    )

    # 6. Pure Crisp Winter Snow Accents (boat canopies, icicles)
    mats["snow"] = _build_inkwash_mineral_material(
        "Mat_CrispWinterSnow",
        ctrl_group,
        lit_color=(0.95, 0.96, 0.98, 1.0),
        mid_color=(0.44, 0.68, 0.90, 1.0),
        shadow_color=(0.08, 0.22, 0.54, 1.0),
        mode="SNOW_GROUND",
        ink_dark_bias=-0.22,
        burst_tint_weight=0.34,
        gold_rim_strength=5.0,
        ink_edge_strength=0.46,
    )

    # 7. Vivid Cinnabar Red Plum (朱砂红梅 + 胭脂)
    mats["plum"] = _build_inkwash_mineral_material(
        "Mat_CinnabarPlum",
        ctrl_group,
        lit_color=PIGMENT_ZHUSHA,
        mid_color=PIGMENT_YANZHI,
        shadow_color=(0.20, 0.008, 0.045, 1.0),
        accent_color=PIGMENT_NIJIN,
        mode="BLOSSOM_TREE",
        ink_dark_bias=0.14,
        burst_tint_weight=0.16,
        gold_rim_strength=5.4,
        ink_edge_strength=0.68,
    )

    # 8. Imperial Gold Ginkgo (藤黄 + 泥金银杏)
    mats["ginkgo"] = _build_inkwash_mineral_material(
        "Mat_ImperialGoldGinkgo",
        ctrl_group,
        lit_color=PIGMENT_NIJIN,
        mid_color=PIGMENT_TENGHUANG,
        shadow_color=(0.38, 0.12, 0.012, 1.0),
        accent_color=PIGMENT_ZHESHI,
        mode="BLOSSOM_TREE",
        ink_dark_bias=0.08,
        burst_tint_weight=0.24,
        gold_rim_strength=5.5,
        ink_edge_strength=0.66,
    )

    # 9. Vivid Carmine-Peach Blossom (胭脂绯霞桃粉)
    mats["pink"] = _build_inkwash_mineral_material(
        "Mat_MagentaPeachBlossom",
        ctrl_group,
        lit_color=PIGMENT_TAOHONG,
        mid_color=PIGMENT_YANZHI,
        shadow_color=(0.26, 0.018, 0.12, 1.0),
        accent_color=PIGMENT_ZHUSHA,
        mode="BLOSSOM_TREE",
        ink_dark_bias=0.10,
        burst_tint_weight=0.26,
        gold_rim_strength=5.4,
        ink_edge_strength=0.66,
    )

    # 10. Hero Falling Ink-Crystal Droplet & Explosive Pigment Particles
    mats["drop"] = _build_sparkling_emissive_material(
        "Mat_HeroInkDrop",
        core_color=(0.06, 0.84, 1.0, 1.0),
        rim_color=PIGMENT_NIJIN,
        strength=10.8,
        noise_scale=20.0,
    )

    # 11. Expanding 3D Molten-Gold Splash Rings & Gold Splatter Droplets
    mats["ring"] = _build_sparkling_emissive_material(
        "Mat_MoltenGoldSplashRing",
        core_color=PIGMENT_NIJIN,
        rim_color=(1.0, 0.52, 0.06, 1.0),
        strength=11.5,
        noise_scale=22.0,
    )

    # 12. Glowing Red-Gold Palace, Pavilion & Boat Lanterns
    mats["lantern"] = _build_sparkling_emissive_material(
        "Mat_PalaceLantern",
        core_color=(1.0, 0.78, 0.24, 1.0),
        rim_color=PIGMENT_ZHUSHA,
        strength=10.5,
        noise_scale=16.0,
    )

    # 13. Miniature 3D Bas-Relief Scroll Mountains (always colored, scroll relief calibrated)
    mats["mini_mountain"] = _build_inkwash_mineral_material(
        "Mat_MiniScrollMountain",
        ctrl_group,
        lit_color=PIGMENT_SHILV,
        mid_color=PIGMENT_SHIQING,
        shadow_color=(0.014, 0.055, 0.42, 1.0),
        accent_color=PIGMENT_QUNQING,
        mode="MINI_MOUNTAIN",
        always_colored=True,
        ink_edge_strength=0.66,
    )

    # 14. Miniature 3D Bas-Relief Scroll River
    mats["mini_river"] = _build_inkwash_ice_river_material(ctrl_group, always_colored=True)

    # -----------------------------------------------------------------------
    # 10 NEW V4 SCENIC & SKY MATERIALS (Ink-Wash <-> 8-Pigment + Golden Bleed)
    # -----------------------------------------------------------------------
    # 15. Layered 3D Sky Clouds (淡墨云层 -> 金红晚霞 & 青绿霞光)
    mats["sky_cloud"] = _build_sky_cloud_material(ctrl_group)

    # 16. Receding Layered Far Horizon Mountain Silhouettes (远山淡墨层叠 -> 青绿金霞远山)
    mats["far_mist_mountain"] = _build_far_mist_mountain_material(ctrl_group)

    # 17. Crimson Pavilion / Pagoda Pillars & Vermilion Bridge (浓墨朱柱 -> 朱砂红漆 + 泥金饰边)
    mats["pavilion_red"] = _build_inkwash_mineral_material(
        "Mat_PavilionVermilion",
        ctrl_group,
        lit_color=PIGMENT_ZHUSHA,
        mid_color=(0.74, 0.042, 0.032, 1.0),
        shadow_color=(0.24, 0.008, 0.018, 1.0),
        accent_color=PIGMENT_YANZHI,
        mode="PAVILION_RED",
        ink_dark_bias=0.22,
        burst_tint_weight=0.18,
        gold_rim_strength=5.8,
        ink_edge_strength=0.76,
    )

    # 18. Upturned Curved Pagoda / Pavilion Glazed Roof Eaves (黛墨瓦楞 -> 石青群青琉璃瓦)
    mats["roof_tile"] = _build_inkwash_mineral_material(
        "Mat_PagodaGlazedRoofTile",
        ctrl_group,
        lit_color=PIGMENT_FEICUI,
        mid_color=PIGMENT_SHIQING,
        shadow_color=(0.012, 0.035, 0.28, 1.0),
        accent_color=PIGMENT_QUNQING,
        mode="ROOF_TILE",
        ink_dark_bias=0.26,
        burst_tint_weight=0.24,
        gold_rim_strength=5.6,
        ink_edge_strength=0.78,
    )

    # 19. Animated Cliffside Waterfall (悬崖白练瀑布 -> 翡翠石青彩瀑)
    mats["waterfall"] = _build_waterfall_material(ctrl_group)

    # 20. Soaring White Cranes (水墨丹顶仙鹤 -> 宣白金光羽翼 + 墨尖)
    mats["crane"] = _build_inkwash_mineral_material(
        "Mat_SoaringInkCrane",
        ctrl_group,
        lit_color=(0.98, 0.97, 0.94, 1.0),
        mid_color=(0.86, 0.88, 0.92, 1.0),
        shadow_color=(0.22, 0.34, 0.56, 1.0),
        accent_color=PIGMENT_NIJIN,
        mode="CRANE",
        ink_dark_bias=-0.28,
        burst_tint_weight=0.22,
        gold_rim_strength=5.0,
        ink_edge_strength=0.58,
    )

    # 21. Fiery Red Maple Foliage (水墨枫林 -> 朱砂/胭脂/赭石/藤黄丹枫)
    mats["maple"] = _build_inkwash_mineral_material(
        "Mat_CrimsonMapleFoliage",
        ctrl_group,
        lit_color=(0.98, 0.24, 0.04, 1.0),
        mid_color=PIGMENT_ZHUSHA,
        shadow_color=(0.28, 0.015, 0.030, 1.0),
        accent_color=PIGMENT_TENGHUANG,
        mode="MAPLE",
        ink_dark_bias=0.12,
        burst_tint_weight=0.24,
        gold_rim_strength=5.5,
        ink_edge_strength=0.68,
    )

    # 22. Winter Bamboo Groves (水墨翠竹 -> 石绿/翡翠/藤黄墨竹)
    mats["bamboo"] = _build_inkwash_mineral_material(
        "Mat_JadeInkBamboo",
        ctrl_group,
        lit_color=PIGMENT_SHILV,
        mid_color=(0.018, 0.40, 0.28, 1.0),
        shadow_color=(0.008, 0.12, 0.16, 1.0),
        accent_color=PIGMENT_FEICUI,
        mode="BAMBOO",
        ink_dark_bias=0.14,
        burst_tint_weight=0.24,
        gold_rim_strength=5.2,
        ink_edge_strength=0.72,
    )

    # 23. Traditional Riverboat Sails (宣墨风帆 -> 泥金/藤黄/赭石鎏金帆)
    mats["sail"] = _build_inkwash_mineral_material(
        "Mat_TraditionalBoatSail",
        ctrl_group,
        lit_color=(0.97, 0.86, 0.52, 1.0),
        mid_color=PIGMENT_NIJIN,
        shadow_color=PIGMENT_ZHESHI,
        accent_color=PIGMENT_TENGHUANG,
        mode="SAIL",
        ink_dark_bias=-0.10,
        burst_tint_weight=0.38,
        gold_rim_strength=5.4,
        ink_edge_strength=0.64,
    )

    # 24. Low River Mist Ribbons & Waterfall Splash Mist (淡墨烟岚 -> 彩霞流雾)
    mats["mist"] = _build_mist_ribbon_material(ctrl_group)

    return mats


# ---------------------------------------------------------------------------
# 3. Blender 5.2 Delicate Xuan-Paper & Soft Bloom Compositor (~0.25x v3 Grain!)
# ---------------------------------------------------------------------------
def setup_gritty_compositor(scene):
    """
    Configure Blender 5.2 CompositorNodeTree ("InkWashComp") for fine Xuan-paper ink painting:
      1. Soft Controlled Bloom Glare ("Bloom", "High", Threshold=1.42, Strength=0.44, Size=0.70)
      2. NO Diamond Sharpen (removed completely so washes stay silky & painterly!)
      3. NO Chromatic Dispersion / Lens Distortion (removed completely!)
      4. Gentle Ink-Painting Tonal Curve preserving smooth 淡墨/中墨 washes & vivid pigment richness
      5. Delicate Screen-Space Xuan-Paper & Film Grain scaled to ~0.25x of v3!
    """
    try:
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            scene.view_settings.look = "AgX - High Contrast"
        scene.view_settings.exposure = 0.04
    except Exception:
        pass

    ng = bpy.data.node_groups.new("InkWashComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    out = ng.nodes.new("NodeGroupOutput")

    # 1. Soft Controlled Bloom Glare (Title-Case Blender 5.2 inputs)
    glare = ng.nodes.new("CompositorNodeGlare")
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Bloom"
    if "Quality" in glare.inputs:
        glare.inputs["Quality"].default_value = "High"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.42
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.44
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.70
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # 2. Gentle Ink-Wash & Mineral-Pigment Tonal Curve (NO Diamond Sharpen, NO Lens Distortion!)
    curve = ng.nodes.new("CompositorNodeCurveRGB")
    curve.inputs["Factor"].default_value = 1.0
    c_all = curve.mapping.curves[3]
    c_all.points[0].location = (0.0, 0.0)
    c_all.points[1].location = (1.0, 1.0)
    p_sh = c_all.points.new(0.20, 0.175)
    p_hi = c_all.points.new(0.84, 0.865)
    _ = (p_sh, p_hi)
    curve.mapping.update()
    ng.links.new(glare.outputs["Image"], curve.inputs["Image"])

    # 3. Delicate Screen-Space Xuan-Paper & Fine Film Grain (~0.25x of v3!)
    ic = ng.nodes.new("CompositorNodeImageCoordinates")
    ng.links.new(curve.outputs["Image"], ic.inputs["Image"])
    u_coord = ic.outputs["Uniform"]

    stime = ng.nodes.new("CompositorNodeSceneTime")
    w_frame1, _ = _math_op(ng, "MULTIPLY", stime.outputs["Frame"], 0.73)
    w_frame2, _ = _math_op(ng, "MULTIPLY", stime.outputs["Frame"], 1.37)

    # Layer 3a: Soft subtle grain (~0.23x of v3's 0.29)
    nz_soft = ng.nodes.new("ShaderNodeTexNoise")
    nz_soft.noise_dimensions = "4D"
    nz_soft.inputs["Scale"].default_value = 540.0
    nz_soft.inputs["Detail"].default_value = 3.0
    nz_soft.inputs["Roughness"].default_value = 0.68
    ng.links.new(u_coord, nz_soft.inputs["Vector"])
    ng.links.new(w_frame1, nz_soft.inputs["W"])

    # Layer 3b: Micro paper tooth (~0.22x of v3's 0.22)
    nz_fine = ng.nodes.new("ShaderNodeTexNoise")
    nz_fine.noise_dimensions = "4D"
    nz_fine.inputs["Scale"].default_value = 1080.0
    nz_fine.inputs["Detail"].default_value = 2.0
    nz_fine.inputs["Roughness"].default_value = 0.70
    ng.links.new(u_coord, nz_fine.inputs["Vector"])
    ng.links.new(w_frame2, nz_fine.inputs["W"])

    # Layer 3c: Fine warm Xuan-paper fiber weave (~0.28x of v3's 0.16)
    fib_vec, _ = _vec_op(ng, "MULTIPLY", u_coord, (220.0, 62.0, 1.0))
    nz_fiber = ng.nodes.new("ShaderNodeTexNoise")
    nz_fiber.noise_dimensions = "3D"
    nz_fiber.inputs["Scale"].default_value = 1.0
    nz_fiber.inputs["Detail"].default_value = 5.0
    nz_fiber.inputs["Roughness"].default_value = 0.68
    nz_fiber.inputs["Distortion"].default_value = 0.75
    ng.links.new(fib_vec, nz_fiber.inputs["Vector"])

    # ~0.24x total strength compared to v3 (0.068 + 0.048 + 0.045 = 0.161 vs v3's 0.67)
    g1, _ = _math_op(ng, "MULTIPLY", _math_op(ng, "SUBTRACT", _out_fac(nz_soft), 0.5)[0], 0.068)
    g2, _ = _math_op(ng, "MULTIPLY", _math_op(ng, "SUBTRACT", _out_fac(nz_fine), 0.5)[0], 0.048)
    g3, _ = _math_op(ng, "MULTIPLY", _math_op(ng, "SUBTRACT", _out_fac(nz_fiber), 0.5)[0], 0.045)
    grain_raw, _ = _math_op(ng, "ADD", _math_op(ng, "ADD", g1, g2)[0], g3)

    # Gentle Luminance Envelope: protects pure dark blacks & bright sky/cloud highlights
    bw = ng.nodes.new("CompositorNodeRGBToBW")
    ng.links.new(curve.outputs["Image"], bw.inputs["Image"])

    sh_guard, _ = _math_op(
        ng, "ADD",
        0.25,
        _math_op(ng, "MULTIPLY", _math_op(ng, "MINIMUM", _math_op(ng, "MULTIPLY", bw.outputs["Val"], 10.0)[0], 1.0)[0], 0.75)[0],
    )
    over_88, _ = _math_op(ng, "MAXIMUM", _math_op(ng, "SUBTRACT", bw.outputs["Val"], 0.88)[0], 0.0)
    hi_taper, _ = _math_op(
        ng, "SUBTRACT",
        1.0,
        _math_op(ng, "MINIMUM", _math_op(ng, "MULTIPLY", over_88, 6.0)[0], 0.55)[0],
    )
    env, _ = _math_op(ng, "MULTIPLY", sh_guard, hi_taper)
    grain_mod, _ = _math_op(ng, "MULTIPLY", grain_raw, env)

    # Delicate warm Xuan-paper tint
    g_r, _ = _math_op(ng, "MULTIPLY", grain_mod, 1.04)
    g_g = grain_mod
    g_b, _ = _math_op(ng, "MULTIPLY", grain_mod, 0.94)

    comb_g = ng.nodes.new("CompositorNodeCombineColor")
    comb_g.mode = "RGB"
    ng.links.new(g_r, comb_g.inputs["Red"])
    ng.links.new(g_g, comb_g.inputs["Green"])
    ng.links.new(g_b, comb_g.inputs["Blue"])
    comb_g.inputs["Alpha"].default_value = 0.0

    final_img, _ = _mix_color(ng, 1.0, curve.outputs["Image"], comb_g.outputs["Image"], blend_type="ADD", clamp_factor=True)
    ng.links.new(final_img, out.inputs["Image"])
    return ng
