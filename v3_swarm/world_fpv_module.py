"""
Blender 5.2.2 LTS — V4 Swarm Scenic Ink-Wash & Mineral-Pigment Canyon World,
Sky-Filled Horizon, Rich Chinese Architecture/Flora/Fauna & 9-Shot Hard-Cut
Multi-Camera Masterpiece + Artist's Desk 3D Scroll Finale Module.

Owns:
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\world_fpv_module.py

Exports:
  1. get_bursts_list(beats_data) -> list[tuple[Vector, int, float, float]]
  2. build_entire_world_and_camera(scene, mats_dict, ctrl_group, beats_data) -> bpy.types.Object
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

# ---------------------------------------------------------------------------
# Canyon Constants & Parametric 320m Winding S-Curve River (y in -18..348m)
# ---------------------------------------------------------------------------
Y_MIN = -18.0
Y_MAX = 348.0

# Iconic Canyon Landmark Y-Positions along the 320m S-curve
Y_SPLASH     = 22.0   # Burst 0 (F32): Ink drop splashes frozen river (Shot 2)
Y_PAGODA1    = 62.0   # Burst 1 (F63): Hero 3-tier Crimson Pagoda + Plum/Maple cliff (Shot 3 orbit)
Y_WATERFALL1 = 98.0   # Burst 2 (F95): Cliffside Waterfall 1 + Crane Flock + Pavilion 3 (Shot 4)
Y_ARCH       = 135.0  # Burst 3 (F127): Snow Stone Arch Bridge (Shot 5 double-bridge run)
Y_VERMILION  = 148.0  # Vermilion Arched Bridge immediately downstream of Stone Arch (Shot 5 & 6a)
Y_SAIL_COVE  = 172.0  # Burst 4 (F152): Sailboats, Bamboo, Ginkgo & Pagoda 4 (Shot 6a reveal)
Y_PINK_MAPLE = 212.0  # Burst 5 (F184): Peach-Pink & Red Maple banks + Waterfall 2 (Shot 6b panorama)
Y_WATERFALL2 = 224.0  # Second dramatic cliffside waterfall (visible in Shot 6b & Shot 7)
Y_TWIN_PEAKS = 246.0  # Burst 6 (F215): Twin Peaks + Cliff Pavilion 5 (Shot 7 dive)
Y_CLIMAX     = 276.0  # Burst 7 (F241): FULL VALLEY 8-COLOR CLIMAX EXPLOSION (Shot 7 pull-up)
Y_SUN_RIDGE  = 312.0  # Burst 8 (F279): Sun Ridge V-pass crescendo (Shot 8 climb)
Y_SUN        = 346.0  # Blazing Winter Sun orb (Shot 8)

# Back-compat aliases
Y_PLUM1  = Y_PAGODA1
Y_PEAK2  = Y_WATERFALL1
Y_GINKGO = Y_SAIL_COVE
Y_PINK   = Y_PINK_MAPLE

# Zone B Artist's Walnut Desk Studio (100% isolated from Zone A canyon)
DESK_ORIGIN = Vector((0.0, -350.0, 0.0))

# Guaranteed obstacle-free center FPV flight tunnel half-width
FLIGHT_CLEAR_HALF_W = 4.8


def river_x(y):
    """Winding S-curve Shan-Shui canyon centerline."""
    return 16.5 * math.sin(y * 0.029) + 6.5 * math.sin(y * 0.062 - 0.55)


def river_dx_dy(y):
    return 16.5 * 0.029 * math.cos(y * 0.029) + 6.5 * 0.062 * math.cos(y * 0.062 - 0.55)


def river_d2x_dy2(y):
    return (
        -16.5 * (0.029 ** 2) * math.sin(y * 0.029)
        - 6.5 * (0.062 ** 2) * math.sin(y * 0.062 - 0.55)
    )


def river_tangent(y):
    return Vector((river_dx_dy(y), 1.0, 0.0)).normalized()


def canyon_ground_z(x, y):
    """Carves an 11m frozen river channel flanked by sculpted snowbanks & canyon cliffs."""
    rx = river_x(y)
    dist = abs(x - rx)
    if dist < 5.4:
        return -1.35 * (1.0 - (dist / 5.4) ** 2)
    bank_t = min(1.0, (dist - 5.4) / 11.5)
    bank_h = 3.8 * (bank_t ** 1.38)
    n1 = noise.noise(Vector((x * 0.060, y * 0.060, 1.3))) * 0.5 + 0.5
    n2 = noise.noise(Vector((x * 0.155, y * 0.155, 3.7))) * 0.5 + 0.5
    drift = (n1 * 2.9 + n2 * 0.95) * min(1.0, (dist - 5.4) / 7.5)
    outer = (max(0.0, (dist - 19.0) / 34.0) ** 1.55) * 16.5
    return bank_h + drift + outer


# ---------------------------------------------------------------------------
# Event Frame Parsing & Public Burst List API (Aligned to all 9 Shots!)
# ---------------------------------------------------------------------------
def _ev_frame(beats_data, label, fallback):
    if beats_data:
        for ev in beats_data.get("events", []):
            if ev.get("label") == label:
                return int(ev["frame"])
    return int(fallback)


def get_bursts_list(beats_data):
    """
    Return the 9 canyon shockwave burst tuples:
      (Vector((x, y, z)), start_frame, fast_radius, slow_max_radius)
    Each burst sits directly inside the focal hero center of its corresponding v4 shot!
    """
    f0 = _ev_frame(beats_data, "burst0_splash", 32)
    f1 = _ev_frame(beats_data, "burst1_plum_L", 63)
    f2 = _ev_frame(beats_data, "burst2_peak_R", 95)
    f3 = _ev_frame(beats_data, "burst3_arch", 127)
    f4 = _ev_frame(beats_data, "burst4_ginkgo_L", 152)
    f5 = _ev_frame(beats_data, "burst5_pink_R", 184)
    f6 = _ev_frame(beats_data, "burst6_twin_peaks", 215)
    f7 = _ev_frame(beats_data, "burst7_climax_all", 241)
    f8 = _ev_frame(beats_data, "burst8_sun_ridge", 279)

    return [
        # 0 (F32, Shot 2): Ink droplet splashes frozen river
        (Vector((river_x(Y_SPLASH), Y_SPLASH, 0.35)),                     f0,  28.0,  72.0),
        # 1 (F63, Shot 3): Hero Crimson Pagoda 1 + Plum/Maple cliff terrace
        (Vector((river_x(Y_PAGODA1) - 11.5, Y_PAGODA1, 10.5)),            f1,  36.0,  86.0),
        # 2 (F95, Shot 4): Cliffside Waterfall 1 + Crane Flock + Pavilion 3
        (Vector((river_x(Y_WATERFALL1) + 12.5, Y_WATERFALL1, 11.5)),      f2,  42.0,  96.0),
        # 3 (F127, Shot 5): Snow Stone Arch & Vermilion Bridge portal
        (Vector((river_x(Y_ARCH), Y_ARCH + 4.0, 5.8)),                    f3,  44.0, 108.0),
        # 4 (F152, Shot 6a): Sailboats, Bamboo, Ginkgo & Pagoda 4 cove
        (Vector((river_x(Y_SAIL_COVE) - 8.5, Y_SAIL_COVE, 5.2)),          f4,  44.0, 106.0),
        # 5 (F184, Shot 6b): Grand Valley Peach-Pink & Red Maple banks + Waterfall 2
        (Vector((river_x(Y_PINK_MAPLE) + 9.0, Y_PINK_MAPLE, 8.5)),        f5,  54.0, 128.0),
        # 6 (F215, Shot 7): Twin Peaks + Pavilion 5 dive portal
        (Vector((river_x(Y_TWIN_PEAKS), Y_TWIN_PEAKS, 14.0)),             f6,  62.0, 155.0),
        # 7 (F241, Shot 7 Climax): FULL VALLEY 8-COLOR EXPLOSION
        (Vector((river_x(Y_CLIMAX), Y_CLIMAX, 14.5)),                     f7, 135.0, 420.0),
        # 8 (F279, Shot 8): Blazing Sun Ridge crescendo
        (Vector((river_x(Y_SUN_RIDGE), Y_SUN_RIDGE, 18.5)),               f8, 120.0, 360.0),
    ]


# ---------------------------------------------------------------------------
# Scene, Node & Blender 5.2 Layered Action Helpers
# ---------------------------------------------------------------------------
def _ensure_col(scene, name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        if col.name not in scene.collection.children:
            scene.collection.children.link(col)
        return col
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _set_smooth(obj):
    if obj.type == "MESH" and obj.data and len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def _set_mesh_smooth(mesh):
    if mesh and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()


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


def _math_op(nt, op, a, b=None, clamp=False):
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


def _iter_action_fcurves(action):
    """Blender 5.2 layered action FCurve iterator with legacy fallback."""
    if action is None:
        return
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    for fc in getattr(cb, "fcurves", []):
                        yield fc
    if hasattr(action, "fcurves"):
        for fc in action.fcurves:
            yield fc


def _set_constant_at_frame(id_datablock, target_frame):
    """Set CONSTANT interpolation on every FCurve keyframe matching target_frame (Blender 5.2 layered actions)."""
    ad = getattr(id_datablock, "animation_data", None)
    if not ad or not ad.action:
        return 0
    count = 0
    for fc in _iter_action_fcurves(ad.action):
        changed = False
        for kp in fc.keyframe_points:
            if int(round(kp.co[0])) == int(target_frame):
                kp.interpolation = "CONSTANT"
                changed = True
                count += 1
        if changed:
            fc.update()
    return count


def _clamp_fcurves_no_overshoot(id_datablock):
    ad = getattr(id_datablock, "animation_data", None)
    if not ad or not ad.action:
        return
    for fc in _iter_action_fcurves(ad.action):
        pts = fc.keyframe_points
        n = len(pts)
        for i, kp in enumerate(pts):
            prev_eq = i > 0 and abs(pts[i - 1].co[1] - kp.co[1]) < 1e-6
            next_eq = i < n - 1 and abs(pts[i + 1].co[1] - kp.co[1]) < 1e-6
            if prev_eq or next_eq:
                kp.interpolation = "LINEAR"
            else:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def _build_emissive_mat(name, color, strength_or_kfs):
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
        _key_val(v.outputs[0], strength_or_kfs)
        nt.links.new(v.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _simple_bsdf(mname, col_rgba, rough=0.4, metal=0.0, em_col=None, em_s=0.0):
    m = bpy.data.materials.new(mname)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = col_rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if em_col and em_s > 0.0:
        b.inputs["Emission Color"].default_value = em_col
        b.inputs["Emission Strength"].default_value = em_s
    return m


def _mat(mats_dict, key, fallback_key):
    """Safe lookup for v4 new shader keys with fallback to existing v3 keys."""
    m = mats_dict.get(key)
    if m is not None:
        return m
    return mats_dict.get(fallback_key)


def _bm_add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0, rot_z=0.0):
    prev = set(bm.faces)
    res = bmesh.ops.create_cube(bm, size=1.0)
    cos_z, sin_z = math.cos(rot_z), math.sin(rot_z)
    for v in res["verts"]:
        lx, ly, lz = v.co.x * sx, v.co.y * sy, v.co.z * sz
        v.co.x = cx + lx * cos_z - ly * sin_z
        v.co.y = cy + lx * sin_z + ly * cos_z
        v.co.z = cz + lz
    for f in set(bm.faces) - prev:
        f.material_index = mat_idx


def _bm_add_cylinder(bm, cx, cy, cz, radius, depth, segs=10, mat_idx=0, r_top=None):
    prev = set(bm.faces)
    r2 = radius if r_top is None else r_top
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=r2, depth=depth,
    )
    for v in res["verts"]:
        v.co.x += cx
        v.co.y += cy
        v.co.z += cz
    for f in set(bm.faces) - prev:
        f.material_index = mat_idx


def _bm_add_curved_eave_roof(bm, cx, cy, z_base, r_outer, r_top, height, sides=8, mat_idx=1, upturn=0.42):
    """Sculpted traditional Chinese pagoda/pavilion curved upturned roof tier."""
    prev = set(bm.faces)
    rings = 5
    ring_verts = []
    for ir in range(rings):
        t = ir / float(rings - 1)  # 0 = eaves tip, 1 = upper ridge
        # Concave swooping curve + upturned corner eaves!
        rad = r_outer * ((1.0 - t) ** 0.85) + r_top * t
        z = z_base + height * (t ** 1.45) + (upturn * ((1.0 - t) ** 2.6))
        row = []
        for s in range(sides):
            ang = (s / float(sides)) * math.tau
            # Slight extra radial flare & lift right at corners
            c_rad = rad * (1.07 if ir == 0 else 1.0)
            c_z = z + (0.28 * upturn if ir == 0 else 0.0)
            row.append(bm.verts.new((cx + math.cos(ang) * c_rad, cy + math.sin(ang) * c_rad, c_z)))
        ring_verts.append(row)
    for ir in range(rings - 1):
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((ring_verts[ir][s], ring_verts[ir][ns], ring_verts[ir + 1][ns], ring_verts[ir + 1][s]))
    # Underside soffit skirt so upward shots see solid roof eaves
    if r_top > 0.08:
        top_center = bm.verts.new((cx, cy, z_base + height + 0.05))
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((ring_verts[-1][s], ring_verts[-1][ns], top_center))
    else:
        apex = bm.verts.new((cx, cy, z_base + height + 0.55))
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((ring_verts[-1][s], ring_verts[-1][ns], apex))
    inner_bot = [
        bm.verts.new((cx + math.cos(s * math.tau / sides) * (r_outer * 0.62),
                      cy + math.sin(s * math.tau / sides) * (r_outer * 0.62),
                      z_base + 0.08))
        for s in range(sides)
    ]
    for s in range(sides):
        ns = (s + 1) % sides
        bm.faces.new((inner_bot[s], inner_bot[ns], ring_verts[0][ns], ring_verts[0][s]))
    for f in set(bm.faces) - prev:
        f.material_index = mat_idx


# ---------------------------------------------------------------------------
# 1. Winding Frozen River & Tight Canyon Snowbanks (y = -18..348m)
# ---------------------------------------------------------------------------
def _build_canyon_floor_and_river(col, mat_ground, mat_river):
    mesh = bpy.data.meshes.new("CanyonFloorMesh")
    obj = bpy.data.objects.new("CanyonFloor", mesh)
    _link_obj(obj, col)

    bm = bmesh.new()
    nx, ny = 92, 190
    half_w = 88.0
    verts = []
    for iy in range(ny + 1):
        y = Y_MIN + (iy / float(ny)) * (Y_MAX - Y_MIN)
        cx = river_x(y)
        row = []
        for ix in range(nx + 1):
            u = (ix / float(nx)) * 2.0 - 1.0
            x_off = math.copysign(abs(u) ** 1.42, u) * half_w
            x = cx + x_off
            z = canyon_ground_z(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(obj)
    obj.data.materials.append(mat_ground)

    # Winding frozen ice river ribbon at z = 0.0
    rmesh = bpy.data.meshes.new("WindingRiverMesh")
    robj = bpy.data.objects.new("WindingRiver", rmesh)
    _link_obj(robj, col)
    bm_r = bmesh.new()
    r_rows = []
    r_steps = 175
    for iy in range(r_steps + 1):
        y = Y_MIN + (iy / float(r_steps)) * (Y_MAX - Y_MIN)
        cx = river_x(y)
        r_rows.append([bm_r.verts.new((cx - 9.6 + ix * 3.2, y, 0.0)) for ix in range(7)])
    for iy in range(r_steps):
        for ix in range(6):
            bm_r.faces.new((r_rows[iy][ix], r_rows[iy][ix + 1], r_rows[iy + 1][ix + 1], r_rows[iy + 1][ix]))
    bm_r.to_mesh(rmesh)
    bm_r.free()
    _set_smooth(robj)
    robj.data.materials.append(mat_river)
    return obj, robj


# ---------------------------------------------------------------------------
# 2. 3D Multi-Peak Jagged Shan-Shui Mountains + 3 Receding Far Horizon Rings!
# ---------------------------------------------------------------------------
def _create_mountain_spire_mesh(name, height, base_r, seed, sub_peaks=3, segs=16, rings=9):
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_peak(ox, oy, h, r, s_id):
        ring_verts = []
        for ir in range(rings):
            t_h = ir / float(rings)
            z = t_h * h
            rad_t = r * ((1.0 - t_h) ** 0.74)
            row = []
            for iseg in range(segs):
                ang = (iseg / float(segs)) * math.tau
                ridge = 0.74 + 0.36 * abs(math.cos(ang * 2.5 + s_id)) + 0.18 * math.sin(ang * 5.0 - s_id)
                nv = noise.noise(Vector((math.cos(ang) * 1.45 + s_id, math.sin(ang) * 1.45, t_h * 2.9)))
                rad = rad_t * ridge * (0.85 + 0.30 * nv)
                row.append(bm.verts.new((ox + math.cos(ang) * rad, oy + math.sin(ang) * rad, z - 2.0)))
            ring_verts.append(row)
        apex = bm.verts.new((ox + rng.uniform(-0.7, 0.7), oy + rng.uniform(-0.7, 0.7), h))
        for ir in range(rings - 1):
            for iseg in range(segs):
                nseg = (iseg + 1) % segs
                bm.faces.new((ring_verts[ir][iseg], ring_verts[ir][nseg], ring_verts[ir + 1][nseg], ring_verts[ir + 1][iseg]))
        for iseg in range(segs):
            nseg = (iseg + 1) % segs
            bm.faces.new((ring_verts[-1][iseg], ring_verts[-1][nseg], apex))

    add_peak(0.0, 0.0, height, base_r, seed * 0.37)
    for k in range(sub_peaks):
        ang = (k / float(sub_peaks)) * math.tau + rng.uniform(-0.35, 0.35)
        dist = base_r * rng.uniform(0.42, 0.68)
        sh = height * rng.uniform(0.48, 0.78)
        sr = base_r * rng.uniform(0.50, 0.72)
        add_peak(math.cos(ang) * dist, math.sin(ang) * dist, sh, sr, seed * 0.37 + k * 2.1 + 1.3)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    return mesh


def _enforce_flight_tunnel_clearance(mesh, loc, rot_z, min_clear=6.8):
    cos_z = math.cos(rot_z)
    sin_z = math.sin(rot_z)
    ox, oy, _oz = loc
    changed = False
    for v in mesh.vertices:
        lx, ly = v.co.x, v.co.y
        wx = ox + lx * cos_z - ly * sin_z
        wy = oy + lx * sin_z + ly * cos_z
        rx = river_x(wy)
        dx = wx - rx
        if abs(dx) < min_clear:
            side = 1.0 if (ox - river_x(oy)) >= 0.0 else -1.0
            target_wx = rx + side * min_clear
            dw_x = target_wx - ox
            dw_y = wy - oy
            v.co.x = dw_x * cos_z + dw_y * sin_z
            v.co.y = -dw_x * sin_z + dw_y * cos_z
            changed = True
    if changed:
        mesh.update()


def _build_layered_mountains(col, mat_mtn, mat_far_mtn):
    """
    Build:
      - 40 Near/Mid/Sun-Ridge true 3D multi-peak Shan-Shui canyon cliffs (mat_mtn)
      - 3 Receding Rings (30 colossal instanced silhouettes) of Far Ink Mountains wrapping
        360 degrees around the entire horizon (mat_far_mtn) so NO angle ever sees blank sky!
    """
    rng = random.Random(202644)
    specs = []

    # Layer 1: Tight Near Canyon Cliffs (carefully keeping Shot 3 right-bank orbit & Shot 4 left-bank track wide open!)
    near_ys = [28.0, 56.0, 82.0, 98.0, 120.0, 154.0, 184.0, 214.0, 246.0, 282.0]
    for i, y in enumerate(near_ys):
        for side in (-1, 1):
            # Keep Shot 3 Pagoda-1 right-side orbit corridor (y=46..72, side=+1) pushed back cleanly
            if abs(y - 56.0) < 2.0 and side == 1:
                lat = 27.0
                h, r = 28.0, 11.0
            # Keep Shot 4 Crane-track left-side corridor (y=80..112, side=-1) pushed back cleanly
            elif y in (82.0, 98.0) and side == -1:
                lat = -24.5
                h, r = 26.0, 10.5
            # Hero Waterfall 1 cliff right at y=98, side=+1
            elif abs(y - 98.0) < 2.0 and side == 1:
                lat = 18.5
                h, r = 36.0, 12.0
            # Hero Waterfall 2 cliff right at y=214..224, side=-1
            elif abs(y - 214.0) < 2.0 and side == -1:
                lat = -18.5
                h, r = 36.0, 12.0
            # Hero Twin Peaks at Y_TWIN_PEAKS (246m)
            elif abs(y - Y_TWIN_PEAKS) < 2.0:
                lat = 18.0 * side
                h, r = rng.uniform(35.0, 40.0), 12.0
            else:
                lat = (17.5 + rng.uniform(0.0, 5.2)) * side
                h = rng.uniform(22.0, 34.0)
                r = rng.uniform(9.5, 13.0)
            x = river_x(y) + lat
            specs.append((f"Mtn_Near_{i}_{int(side > 0)}", x, y, h, r, 3, True))

    # Layer 2: Mid Soaring Multi-Peak Ranges (16 majestic 38..58m peaks)
    mid_ys = [34.0, 74.0, 112.0, 148.0, 186.0, 224.0, 262.0, 298.0]
    for i, y in enumerate(mid_ys):
        for side in (-1, 1):
            lat = (38.0 + rng.uniform(0.0, 12.0)) * side
            x = river_x(y) + lat
            h = rng.uniform(38.0, 58.0)
            r = rng.uniform(16.0, 22.0)
            specs.append((f"Mtn_Mid_{i}_{int(side > 0)}", x, y, h, r, 4, False))

    # Layer 3: Sun-Ridge V-Pass Framing HeroWinterSun
    sun_cx = river_x(Y_SUN_RIDGE)
    specs.extend([
        ("Mtn_SunRidge_L", sun_cx - 21.5, Y_SUN_RIDGE, 46.0, 15.0, 4, True),
        ("Mtn_SunRidge_R", sun_cx + 21.5, Y_SUN_RIDGE, 48.0, 15.0, 4, True),
        ("Mtn_Far_L1",     river_x(334.0) - 42.0, 338.0, 62.0, 24.0, 4, False),
        ("Mtn_Far_R1",     river_x(334.0) + 42.0, 336.0, 64.0, 24.0, 4, False),
    ])

    objs = []
    for idx, (mname, x, y, h, r, sp, clamp_tunnel) in enumerate(specs):
        mesh = _create_mountain_spire_mesh(mname + "Mesh", h, r, seed=200 + idx * 19, sub_peaks=sp)
        loc = (x, y, max(0.0, canyon_ground_z(x, y) - 2.4))
        rot_z = rng.uniform(0.0, math.tau)
        if clamp_tunnel:
            _enforce_flight_tunnel_clearance(mesh, loc, rot_z, min_clear=7.2)
        obj = bpy.data.objects.new(mname, mesh)
        obj.location = loc
        obj.rotation_euler = (0.0, 0.0, rot_z)
        _link_obj(obj, col)
        obj.data.materials.append(mat_mtn)
        objs.append(obj)

    # -----------------------------------------------------------------------
    # 3 RECEDING RINGS OF FAR MIST INK MOUNTAINS (30 Instanced Silhouettes!)
    # -----------------------------------------------------------------------
    far_protos = [
        _create_mountain_spire_mesh(f"FarMistProto_{k}", 1.0, 0.48, seed=700 + k * 31, sub_peaks=4, segs=12, rings=7)
        for k in range(5)
    ]
    for fp in far_protos:
        fp.materials.append(mat_far_mtn)

    center_x, center_y = 0.0, 165.0
    ring_configs = [
        # (ring_name, count, rx_rad, ry_rad, h_min, h_max, xy_scale_min, xy_scale_max, z_base)
        ("FarRing1", 12, 125.0, 225.0,  68.0,  96.0,  58.0,  86.0, -4.0),
        ("FarRing2", 10, 195.0, 305.0, 102.0, 142.0,  88.0, 128.0, -8.0),
        ("FarRing3",  8, 280.0, 405.0, 145.0, 195.0, 130.0, 185.0, -14.0),
    ]
    far_count = 0
    for r_idx, (rname, cnt, rx_r, ry_r, hmin, hmax, smin, smax, zb) in enumerate(ring_configs):
        for k in range(cnt):
            ang = (k / float(cnt)) * math.tau + r_idx * 0.27
            fx = center_x + math.cos(ang) * rx_r
            fy = center_y + math.sin(ang) * ry_r
            # Keep a clear scenic V-notch directly behind HeroWinterSun so the sun shines cleanly!
            if fy > 330.0 and abs(fx - river_x(332.0)) < 36.0:
                fx += 44.0 if fx >= river_x(332.0) else -44.0
            # Never encroach near Zone B Desk Studio (y = -350)
            if fy < -170.0:
                fy = -170.0
            proto = far_protos[(far_count + r_idx) % len(far_protos)]
            fobj = bpy.data.objects.new(f"{rname}_{k:02d}", proto)
            h_sc = rng.uniform(hmin, hmax)
            w_sc = rng.uniform(smin, smax)
            fobj.location = (fx, fy, zb)
            fobj.scale = (w_sc, w_sc * rng.uniform(0.85, 1.2), h_sc)
            fobj.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
            fobj.visible_shadow = False
            _link_obj(fobj, col)
            objs.append(fobj)
            far_count += 1

    return objs


# ---------------------------------------------------------------------------
# 3. Sculpted 3D Drifting Ink-Cloud Bands & High-Altitude Soaring Birds (Sky Fill!)
# ---------------------------------------------------------------------------
def _build_sky_cloud_prototype(name, mat_cloud, seed=1):
    """Wide painterly multi-lobe billowing 3D ink-cloud ribbon sheet."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # 7 overlapping elongated soft lobes forming an organic horizontal Chinese ink-cloud band
    lobes = [
        ( 0.0,  0.0,  0.0, 1.00, 0.42, 0.24),
        (-0.75, 0.12, 0.04, 0.72, 0.34, 0.18),
        ( 0.78,-0.10, 0.05, 0.76, 0.36, 0.19),
        (-1.38, 0.20,-0.04, 0.55, 0.26, 0.14),
        ( 1.42,-0.16,-0.03, 0.58, 0.28, 0.14),
        (-0.28, 0.28, 0.12, 0.62, 0.30, 0.16),
        ( 0.35,-0.22, 0.14, 0.64, 0.30, 0.16),
    ]
    for ox, oy, oz, sx, sy, sz in lobes:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            nv = noise.noise(Vector((v.co.x * 1.4 + ox + seed, v.co.y * 1.4 + oy, v.co.z * 1.4)))
            v.co.x = v.co.x * sx * (1.0 + 0.25 * nv) + ox
            v.co.y = v.co.y * sy * (1.0 + 0.25 * nv) + oy
            v.co.z = v.co.z * sz * (1.0 + 0.22 * nv) + oz
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_cloud)
    return mesh


def _build_3d_sky_clouds_and_birds(col, mat_cloud, mat_crane, f_sun_cut):
    """
    Place 22 sculpted 3D ink-cloud bands across mid (z=26..44m) & high (z=52..92m) altitudes
    + 18 distant high-altitude soaring silhouette birds, guaranteeing ZERO blank empty sky!
    """
    protos = [
        _build_sky_cloud_prototype(f"SkyCloudProto_{k}", mat_cloud, seed=401 + k * 17)
        for k in range(3)
    ]

    # Carefully distributed across all 9 shot sightlines (never colliding with cameras!)
    cloud_specs = [
        # Shot 1 & Shot 2 sky/mid-valley clouds
        (-36.0,  68.0, 32.0, 26.0, 15.0, 10.0,  0.18),
        ( 46.0,  86.0, 38.0, 28.0, 16.0, 11.0, -0.22),
        (  5.0, 128.0, 48.0, 36.0, 18.0, 12.0,  0.10),
        (-68.0, 110.0, 54.0, 38.0, 20.0, 13.0,  0.30),
        # Shot 3 Pagoda orbit backdrop clouds (NW & N)
        (-52.0,  78.0, 28.0, 24.0, 13.0,  9.0, -0.35),
        (-38.0, 108.0, 42.0, 30.0, 16.0, 11.0,  0.25),
        # Shot 4 Waterfall & Crane tracking backdrop clouds (E & NE)
        ( 64.0, 125.0, 34.0, 28.0, 15.0, 10.0, -0.28),
        ( 48.0, 160.0, 46.0, 34.0, 18.0, 12.0,  0.15),
        # Shot 5 & Shot 6a/6b Grand Valley clouds
        (-46.0, 188.0, 42.0, 32.0, 18.0, 12.0,  0.20),
        ( 52.0, 212.0, 46.0, 34.0, 18.0, 12.0, -0.18),
        ( -8.0, 245.0, 56.0, 42.0, 22.0, 14.0,  0.08),
        (-78.0, 248.0, 62.0, 44.0, 22.0, 14.0, -0.14),
        ( 76.0, 266.0, 58.0, 42.0, 22.0, 14.0,  0.22),
        # Shot 7 Climax & Shot 8 Sun Climb luminous sunset cloud bands!
        (-36.0, 298.0, 44.0, 32.0, 18.0, 11.0,  0.16),
        ( 42.0, 308.0, 46.0, 34.0, 18.0, 11.0, -0.20),
        (-62.0, 345.0, 68.0, 48.0, 24.0, 15.0,  0.12),
        ( 66.0, 350.0, 66.0, 48.0, 24.0, 15.0, -0.12),
        (  0.0, 378.0, 74.0, 56.0, 26.0, 16.0,  0.04),
        # High canopy cloud deck filling upper sky in wide panoramas
        (-24.0, 175.0, 78.0, 54.0, 26.0, 15.0,  0.12),
        ( 32.0, 225.0, 84.0, 58.0, 28.0, 16.0, -0.10),
        (-18.0, 315.0, 88.0, 58.0, 28.0, 16.0,  0.06),
        (  8.0,  55.0, 72.0, 48.0, 24.0, 14.0, -0.16),
    ]

    clouds = []
    for idx, (cx, cy, cz, sx, sy, sz, rz) in enumerate(cloud_specs):
        cobj = bpy.data.objects.new(f"SkyInkCloud_{idx:02d}", protos[idx % len(protos)])
        cobj.scale = (sx, sy, sz)
        cobj.rotation_euler = (0.0, 0.0, rz)
        cobj.visible_shadow = False
        _link_obj(cobj, col)

        drift_x = 14.0 if (idx % 2 == 0) else -12.0
        drift_y = 6.0
        cobj.location = (cx, cy, cz)
        cobj.keyframe_insert(data_path="location", frame=1)
        cobj.location = (cx + drift_x, cy + drift_y, cz + 1.5)
        cobj.keyframe_insert(data_path="location", frame=f_sun_cut)
        clouds.append(cobj)

    # Distant High-Altitude Soaring Silhouette Birds (18 instanced V-wing silhouettes circling high sky)
    bm_b = bmesh.new()
    v_nose = bm_b.verts.new((0.0, 0.65, 0.0))
    v_tail = bm_b.verts.new((0.0, -0.55, 0.0))
    v_wl   = bm_b.verts.new((-1.35, -0.15, 0.24))
    v_wr   = bm_b.verts.new(( 1.35, -0.15, 0.24))
    v_ml   = bm_b.verts.new((-0.55,  0.10, 0.14))
    v_mr   = bm_b.verts.new(( 0.55,  0.10, 0.14))
    bm_b.faces.new((v_nose, v_ml, v_tail))
    bm_b.faces.new((v_ml, v_wl, v_tail))
    bm_b.faces.new((v_nose, v_tail, v_mr))
    bm_b.faces.new((v_mr, v_tail, v_wr))
    bmesh_data = bpy.data.meshes.new("DistantSkyBirdMesh")
    bm_b.to_mesh(bmesh_data)
    bm_b.free()
    bmesh_data.materials.append(mat_crane)

    rng = random.Random(9012)
    for bi in range(18):
        bo = bpy.data.objects.new(f"HighSkyBird_{bi:02d}", bmesh_data)
        sc = rng.uniform(0.95, 1.75)
        bo.scale = (sc, sc, sc)
        bo.visible_shadow = False
        _link_obj(bo, col)

        bx0 = rng.uniform(-55.0, 55.0)
        by0 = rng.uniform(45.0, 310.0)
        bz0 = rng.uniform(36.0, 68.0)
        vx = rng.uniform(-0.12, 0.14)
        vy = rng.uniform(0.08, 0.22)
        yaw = math.atan2(vy, vx) - math.pi * 0.5
        for fk in range(1, f_sun_cut + 1, 28):
            bo.location = (bx0 + vx * fk, by0 + vy * fk, bz0 + 1.8 * math.sin(fk * 0.04 + bi))
            bo.rotation_euler = (0.0, 0.18 * math.sin(fk * 0.07 + bi), yaw)
            bo.keyframe_insert(data_path="location", frame=fk)
            bo.keyframe_insert(data_path="rotation_euler", frame=fk)

    return clouds


# ---------------------------------------------------------------------------
# 4. 5 Chinese Pavilions & Multi-Tier Pagodas (亭台楼阁 / 宝塔)
# ---------------------------------------------------------------------------
def _build_pagoda_3tier_prototype(name, mat_red, mat_roof, mat_stone, mat_lantern):
    """Sculpted 3-tier octagonal Chinese Pagoda (宝塔) with crimson pillars, upturned eaves & lanterns."""
    bm = bmesh.new()
    # Material slots: 0=pavilion_red, 1=roof_tile, 2=arch(stone), 3=lantern

    # Carved octagonal stone terrace plinth
    _bm_add_cylinder(bm, 0.0, 0.0, 0.9, radius=4.6, depth=1.8, segs=8, mat_idx=2, r_top=4.2)
    _bm_add_cylinder(bm, 0.0, 0.0, 2.0, radius=4.1, depth=0.45, segs=8, mat_idx=2, r_top=4.0)

    # 3 receding stories with crimson columns, balustrade railings, inner core & curved upturned eaves!
    tier_specs = [
        # (z_floor, story_h, col_r, roof_r_out, roof_r_top, roof_h)
        (2.2, 3.6, 3.2, 5.2, 2.5, 1.9),
        (7.2, 3.0, 2.4, 4.1, 1.85, 1.7),
        (11.5, 2.5, 1.75, 3.2, 0.10, 2.2),
    ]
    for ti, (zf, sh, cr, ro, rt, rh) in enumerate(tier_specs):
        # Inner octagonal wall core (warm wood/red recess)
        _bm_add_cylinder(bm, 0.0, 0.0, zf + sh * 0.5, radius=cr * 0.72, depth=sh, segs=8, mat_idx=0)
        # 8 Exterior crimson pillars
        for s in range(8):
            ang = (s / 8.0) * math.tau
            px, py = math.cos(ang) * cr, math.sin(ang) * cr
            _bm_add_cylinder(bm, px, py, zf + sh * 0.5, radius=0.22 - ti * 0.03, depth=sh, segs=8, mat_idx=0)
            # Corner hanging glowing lantern beneath every other eave corner!
            if s % 2 == 0:
                lx = math.cos(ang) * (ro * 0.88)
                ly = math.sin(ang) * (ro * 0.88)
                prev = set(bm.faces)
                res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.30 - ti * 0.04)
                for v in res["verts"]:
                    v.co.x += lx
                    v.co.y += ly
                    v.co.z = v.co.z * 1.38 + (zf + sh - 0.35)
                for f in set(bm.faces) - prev:
                    f.material_index = 3
        # Crimson perimeter veranda railing
        _bm_add_cylinder(bm, 0.0, 0.0, zf + 0.55, radius=cr * 1.06, depth=0.35, segs=8, mat_idx=0)
        # Upturned dark-tile curved eave roof
        _bm_add_curved_eave_roof(bm, 0.0, 0.0, zf + sh - 0.15, ro, rt, rh, sides=8, mat_idx=1, upturn=0.48)

    # Golden/crimson spire finial (宝顶) atop the 3rd roof
    _bm_add_cylinder(bm, 0.0, 0.0, 17.2, radius=0.18, depth=2.1, segs=8, mat_idx=3, r_top=0.04)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    for m in (mat_red, mat_roof, mat_stone, mat_lantern):
        mesh.materials.append(m)
    return mesh


def _build_pavilion_hex_prototype(name, mat_red, mat_roof, mat_stone, mat_lantern):
    """Graceful 2-eave hexagonal Chinese Viewing Pavilion (六角观景亭) with glowing central lantern."""
    bm = bmesh.new()
    # Stone platform + stairs base
    _bm_add_cylinder(bm, 0.0, 0.0, 0.7, radius=3.5, depth=1.4, segs=6, mat_idx=2, r_top=3.2)
    # 6 Crimson columns + low seating balustrade
    for s in range(6):
        ang = (s / 6.0) * math.tau
        px, py = math.cos(ang) * 2.45, math.sin(ang) * 2.45
        _bm_add_cylinder(bm, px, py, 3.25, radius=0.19, depth=3.7, segs=8, mat_idx=0)
    _bm_add_cylinder(bm, 0.0, 0.0, 1.85, radius=2.55, depth=0.42, segs=6, mat_idx=0)
    # Double upturned dark-tile roofs
    _bm_add_curved_eave_roof(bm, 0.0, 0.0, 4.9, 4.2, 1.7, 1.65, sides=6, mat_idx=1, upturn=0.45)
    _bm_add_curved_eave_roof(bm, 0.0, 0.0, 6.4, 2.7, 0.08, 1.95, sides=6, mat_idx=1, upturn=0.38)
    # Glowing central palace lantern + spire
    prev = set(bm.faces)
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.45)
    for v in res["verts"]:
        v.co.z = v.co.z * 1.35 + 4.15
    for f in set(bm.faces) - prev:
        f.material_index = 3
    _bm_add_cylinder(bm, 0.0, 0.0, 9.2, radius=0.14, depth=1.2, segs=8, mat_idx=3, r_top=0.03)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    for m in (mat_red, mat_roof, mat_stone, mat_lantern):
        mesh.materials.append(m)
    return mesh


def _build_pavilions_and_pagodas(col, mats_dict):
    """Place 5 scenic Chinese Pavilions & Pagodas perched on cliffs & riverbanks (outside ±4.8m corridor)."""
    mat_red = _mat(mats_dict, "pavilion_red", "plum")
    mat_roof = _mat(mats_dict, "roof_tile", "wood")
    mat_stone = _mat(mats_dict, "arch", "ground")
    mat_lan = _mat(mats_dict, "lantern", "ring")

    proto_pagoda = _build_pagoda_3tier_prototype("Proto_Pagoda3Tier", mat_red, mat_roof, mat_stone, mat_lan)
    proto_pav    = _build_pavilion_hex_prototype("Proto_PavilionHex", mat_red, mat_roof, mat_stone, mat_lan)

    placements = [
        # 1. Hero 3-Tier Cliffside Pagoda — Shot 3 Orbit Centerpiece! (y=62, left bank terrace)
        ("Pagoda_01_HeroOrbit", proto_pagoda, river_x(Y_PAGODA1) - 12.2, Y_PAGODA1, None, 0.96, 0.35, 1.8),
        # 2. Riverside Viewing Pavilion — Shot 1 & Shot 2 right bank overlook (y=38)
        ("Pavilion_02_Riverside", proto_pav, river_x(38.0) + 11.4, 38.0, None, 0.92, -0.40, 0.6),
        # 3. Cliffside Waterfall Viewing Pavilion — Shot 4 right cliff beside Waterfall 1 (y=105)
        ("Pavilion_03_Waterfall", proto_pav, river_x(105.0) + 14.0, 105.0, 10.8, 0.95, 0.55, 0.0),
        # 4. Grand 3-Tier Waterside Pagoda — Shot 6a & Shot 6b left bank at Sailboat Cove (y=176)
        ("Pagoda_04_SailCove", proto_pagoda, river_x(176.0) - 13.8, 176.0, None, 0.92, -0.25, 1.0),
        # 5. Twin-Peak Climax Summit Pavilion — Shot 7 right cliff overlook (y=248)
        ("Pavilion_05_ClimaxSummit", proto_pav, river_x(248.0) + 15.8, 248.0, 15.2, 1.05, -0.50, 0.0),
    ]

    objs = []
    for name, proto, x, y, z_override, sc, rz, z_lift in placements:
        z = z_override if z_override is not None else (canyon_ground_z(x, y) + z_lift)
        obj = bpy.data.objects.new(name, proto)
        obj.location = (x, y, z)
        obj.scale = (sc, sc, sc)
        obj.rotation_euler = (0.0, 0.0, rz)
        _link_obj(obj, col)
        objs.append(obj)
    return objs


# ---------------------------------------------------------------------------
# 5. Two Dramatic Cliffside Waterfalls (悬崖瀑布) + Splash Mist Pools
# ---------------------------------------------------------------------------
def _build_cliffside_waterfalls(col, mats_dict, f_sun_cut):
    """
    2 roaring multi-ribbon cliffside waterfalls cascading down rock faces into the river,
    complete with billowing misty splash pools (outside ±5.5m so flight corridor is 100% clear!).
    """
    mat_wf   = _mat(mats_dict, "waterfall", "river")
    mat_mist = _mat(mats_dict, "mist", "snow")

    wf_specs = [
        # (name, y_pos, side, top_lat, bot_lat, top_z, width)
        ("Waterfall_01_HeroCrane", Y_WATERFALL1,  1, 15.5, 6.2, 27.5, 5.2),
        ("Waterfall_02_GrandValley", Y_WATERFALL2, -1, 16.0, 6.4, 29.0, 5.8),
    ]

    objs = []
    for wname, yc, side, top_lat, bot_lat, top_z, width in wf_specs:
        cx = river_x(yc)
        bm = bmesh.new()
        # 3 overlapping sculpted curved cascade ribbons (main wide falls + 2 flanking streams)
        ribbon_cfg = [
            (0.0,  width,       top_z,        0.0),
            (-width * 0.62, width * 0.42, top_z * 0.86, 0.45),
            ( width * 0.62, width * 0.38, top_z * 0.80, -0.35),
        ]
        for r_i, (y_off, rw, hz, curve_jit) in enumerate(ribbon_cfg):
            nu, nv = 8, 18
            grid = []
            for iv in range(nv + 1):
                tv = iv / float(nv)  # 0 = cliff top, 1 = river splash
                # Parabolic waterfall plunge trajectory from cliff edge out toward river edge!
                lat = top_lat + (bot_lat - top_lat) * (tv ** 0.72)
                z = hz * (1.0 - (tv ** 1.48)) - 0.3
                row = []
                for iu in range(nu + 1):
                    tu = (iu / float(nu)) - 0.5
                    yy = yc + y_off + tu * rw * (0.85 + 0.35 * tv)
                    ripple = 0.28 * math.sin(tv * 16.0 + tu * 9.0 + r_i * 1.7)
                    xx = cx + side * (lat + ripple + curve_jit * (1.0 - tv))
                    row.append(bm.verts.new((xx, yy, z)))
                grid.append(row)
            for iv in range(nv):
                for iu in range(nu):
                    bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))

        mesh = bpy.data.meshes.new(wname + "Mesh")
        bm.to_mesh(mesh)
        bm.free()
        _set_mesh_smooth(mesh)
        mesh.materials.append(mat_wf)
        obj = bpy.data.objects.new(wname, mesh)
        obj.visible_shadow = False
        _link_obj(obj, col)
        # Subtle shimmering cascade pulse animation
        for fk in range(1, f_sun_cut + 1, 12):
            obj.location = (0.0, 0.0, 0.12 * math.sin(fk * 0.35))
            obj.keyframe_insert(data_path="location", frame=fk)
        objs.append(obj)

        # Billowing Splash Mist Pool at the base of the waterfall!
        bm_m = bmesh.new()
        rng = random.Random(300 + int(yc))
        for _ in range(9):
            res = bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
            mx = cx + side * rng.uniform(bot_lat - 0.4, bot_lat + 3.2)
            my = yc + rng.uniform(-width * 0.85, width * 0.85)
            mz = rng.uniform(0.3, 2.4)
            sx = rng.uniform(1.8, 3.2)
            sy = rng.uniform(2.2, 4.0)
            sz = rng.uniform(0.9, 1.9)
            for v in res["verts"]:
                v.co.x = v.co.x * sx + mx
                v.co.y = v.co.y * sy + my
                v.co.z = v.co.z * sz + mz
        mmesh = bpy.data.meshes.new(wname + "MistMesh")
        bm_m.to_mesh(mmesh)
        bm_m.free()
        _set_mesh_smooth(mmesh)
        mmesh.materials.append(mat_mist)
        mobj = bpy.data.objects.new(wname + "_SplashMist", mmesh)
        mobj.visible_shadow = False
        _link_obj(mobj, col)
        for fk in range(1, f_sun_cut + 1, 20):
            mobj.location = (0.0, 0.4 * math.sin(fk * 0.08), 0.25 * math.cos(fk * 0.09))
            mobj.keyframe_insert(data_path="location", frame=fk)
        objs.append(mobj)

    return objs


# ---------------------------------------------------------------------------
# 6. Bridges: Snow-Topped Stone Arch Bridge + Vermilion Arched Bridge (朱红拱桥)
# ---------------------------------------------------------------------------
def _build_snow_stone_arch(col, mat_arch, mat_lantern):
    """Grand vaulted Chinese Snow-Topped Stone Arch Bridge spanning directly over the river at Y_ARCH."""
    cx = river_x(Y_ARCH)
    tang = river_tangent(Y_ARCH)
    yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5

    root = bpy.data.objects.new("StoneArch_Root", None)
    root.location = (cx, Y_ARCH, 0.0)
    root.rotation_euler = (0.0, 0.0, yaw)
    _link_obj(root, col)

    bm = bmesh.new()
    mesh = bpy.data.meshes.new("StoneArchMesh")
    arch = bpy.data.objects.new("StoneArchBridge", mesh)
    _link_obj(arch, col)
    arch.parent = root

    inner_rx = 7.2
    inner_rz = 9.2
    outer_rx = 12.0
    half_d = 2.6
    segs = 28

    front_in, front_out, back_in, back_out = [], [], [], []
    for i in range(segs + 1):
        ang = math.pi * (i / float(segs))
        ix = math.cos(ang) * inner_rx
        iz = max(-1.6, math.sin(ang) * inner_rz)
        ox = math.cos(ang) * outer_rx
        oz = 10.6 + 2.0 * math.sin(ang)
        if i == 0 or i == segs:
            oz = 6.2
        front_in.append(bm.verts.new((ix, -half_d, iz)))
        front_out.append(bm.verts.new((ox, -half_d, oz)))
        back_in.append(bm.verts.new((ix, half_d, iz)))
        back_out.append(bm.verts.new((ox, half_d, oz)))

    for i in range(segs):
        bm.faces.new((front_in[i], front_out[i], front_out[i + 1], front_in[i + 1]))
        bm.faces.new((back_in[i + 1], back_out[i + 1], back_out[i], back_in[i]))
        bm.faces.new((front_in[i], front_in[i + 1], back_in[i + 1], back_in[i]))
        bm.faces.new((front_out[i], back_out[i], back_out[i + 1], front_out[i + 1]))

    for p_idx in range(9):
        u = (p_idx + 1) / 10.0
        ang = math.pi * u
        px = math.cos(ang) * outer_rx
        pz = 10.6 + 2.0 * math.sin(ang) + 0.55
        for side_y in (-half_d + 0.25, half_d - 0.25):
            _bm_add_box(bm, px, side_y, pz, 0.42, 0.42, 1.15)

    for side in (-1, 1):
        _bm_add_box(bm, side * 10.4, 0.0, 3.0, 5.8, half_d * 2.2, 9.8)

    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(arch)
    arch.data.materials.append(mat_arch)

    # 4 Glowing Red-Gold Palace Lanterns framing front & back of arch portal
    lan_mesh = _get_or_create_lantern_mesh(mat_lantern)
    for yi, y_off in enumerate((-half_d - 0.18, half_d + 0.18)):
        for side_x in (-5.5, 5.5):
            lan = bpy.data.objects.new(f"ArchLantern_{yi}_{int(side_x > 0)}", lan_mesh)
            lan.location = (side_x, y_off, 6.2)
            lan.scale = (1.1, 1.1, 1.1)
            _link_obj(lan, col)
            lan.parent = root
    return root


def _build_vermilion_arched_bridge(col, mats_dict):
    """
    Graceful traditional Chinese Vermilion Arched Bridge (朱红拱桥) spanning Y_VERMILION = 148m,
    with crimson lacquered timber arch ribs, curved red railings, upturned central rooflet & lanterns.
    Clear inner vault: ±7.4m wide x 9.2m tall (100% clear of ±4.8m flight tunnel!).
    """
    mat_red  = _mat(mats_dict, "pavilion_red", "plum")
    mat_roof = _mat(mats_dict, "roof_tile", "wood")
    mat_arch = _mat(mats_dict, "arch", "ground")
    mat_lan  = _mat(mats_dict, "lantern", "ring")

    cx = river_x(Y_VERMILION)
    tang = river_tangent(Y_VERMILION)
    yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5

    root = bpy.data.objects.new("VermilionBridge_Root", None)
    root.location = (cx, Y_VERMILION, 0.0)
    root.rotation_euler = (0.0, 0.0, yaw)
    _link_obj(root, col)

    bm = bmesh.new()
    # Material indices: 0=pavilion_red, 1=roof_tile, 2=arch(stone), 3=lantern
    span_rx = 8.4
    arch_rz = 9.6
    half_d  = 2.1
    segs    = 26

    # Curved vermilion deck & under-arch timber ribs
    deck_f_bot, deck_f_top, deck_b_bot, deck_b_top = [], [], [], []
    for i in range(segs + 1):
        u = i / float(segs)
        ang = math.pi * u
        x = math.cos(ang) * span_rx
        z_bot = max(-0.8, math.sin(ang) * arch_rz)
        z_top = z_bot + 0.78 + 0.35 * math.sin(ang)
        deck_f_bot.append(bm.verts.new((x, -half_d, z_bot)))
        deck_f_top.append(bm.verts.new((x, -half_d, z_top)))
        deck_b_bot.append(bm.verts.new((x,  half_d, z_bot)))
        deck_b_top.append(bm.verts.new((x,  half_d, z_top)))

    for i in range(segs):
        for quad in (
            (deck_f_bot[i], deck_f_top[i], deck_f_top[i + 1], deck_f_bot[i + 1]),
            (deck_b_bot[i + 1], deck_b_top[i + 1], deck_b_top[i], deck_b_bot[i]),
            (deck_f_bot[i], deck_f_bot[i + 1], deck_b_bot[i + 1], deck_b_bot[i]),
            (deck_f_top[i], deck_b_top[i], deck_b_top[i + 1], deck_f_top[i + 1]),
        ):
            f = bm.faces.new(quad)
            f.material_index = 0

    # Curved vermilion railing posts & top handrail along both edges
    for side_y in (-half_d + 0.16, half_d - 0.16):
        prev_pt = None
        for i in range(0, segs + 1, 2):
            ang = math.pi * (i / float(segs))
            px = math.cos(ang) * span_rx
            pz = max(0.0, math.sin(ang) * arch_rz) + 0.95
            _bm_add_box(bm, px, side_y, pz + 0.55, 0.22, 0.22, 1.35, mat_idx=0)
            cur_pt = Vector((px, side_y, pz + 1.15))
            if prev_pt is not None:
                mid = (prev_pt + cur_pt) * 0.5
                seg_v = cur_pt - prev_pt
                seg_len = seg_v.length
                _bm_add_box(bm, mid.x, mid.y, mid.z, seg_len + 0.1, 0.24, 0.22, mat_idx=0)
            prev_pt = cur_pt

    # Iconic Central Bridge Pavilion Canopy atop the Vermilion Arch!
    z_apex = arch_rz + 1.05
    for sx in (-1.9, 1.9):
        for sy in (-1.75, 1.75):
            _bm_add_cylinder(bm, sx, sy, z_apex + 1.65, radius=0.17, depth=3.3, segs=8, mat_idx=0)
    _bm_add_curved_eave_roof(bm, 0.0, 0.0, z_apex + 3.1, 3.6, 0.45, 1.85, sides=6, mat_idx=1, upturn=0.45)

    # Stone bridge piers anchored cleanly outside the flight corridor
    for side in (-1, 1):
        _bm_add_box(bm, side * 9.8, 0.0, 1.8, 3.8, half_d * 2.4, 5.2, mat_idx=2)

    mesh = bpy.data.meshes.new("VermilionBridgeMesh")
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    for m in (mat_red, mat_roof, mat_arch, mat_lan):
        mesh.materials.append(m)

    bobj = bpy.data.objects.new("VermilionArchedBridge", mesh)
    _link_obj(bobj, col)
    bobj.parent = root

    # 6 Glowing Red-Gold Lanterns lining the vermilion bridge arch
    lan_mesh = _get_or_create_lantern_mesh(mat_lan)
    for yi, sy in enumerate((-half_d - 0.15, half_d + 0.15)):
        for xi, u in enumerate((0.26, 0.50, 0.74)):
            ang = math.pi * u
            lx = math.cos(ang) * span_rx
            lz = math.sin(ang) * arch_rz + 2.35
            lo = bpy.data.objects.new(f"VermilionLantern_{yi}_{xi}", lan_mesh)
            lo.location = (lx, sy, lz)
            lo.scale = (0.95, 0.95, 0.95)
            _link_obj(lo, col)
            lo.parent = root

    return root


# ---------------------------------------------------------------------------
# 7. Flock of 24 Animated White Cranes (鹤群) with Procedural Wing-Flapping!
# ---------------------------------------------------------------------------
def _build_crane_prototypes(mat_crane, mat_dark):
    """Build lightweight instanced Crane Body + Left Wing + Right Wing meshes."""
    # Body + arched neck + pointed beak + trailing legs
    bm_body = bmesh.new()
    # Streamlined ovoid torso
    res = bmesh.ops.create_icosphere(bm_body, subdivisions=2, radius=1.0)
    for v in res["verts"]:
        v.co.x *= 0.28
        v.co.y *= 0.78
        v.co.z *= 0.24
    # Graceful extended forward neck + head + beak
    neck_pts = [(0.0, 0.70, 0.05, 0.11), (0.0, 1.12, 0.14, 0.085), (0.0, 1.48, 0.18, 0.10), (0.0, 1.85, 0.14, 0.025)]
    n_rings = []
    for nx, ny, nz, nr in neck_pts:
        n_rings.append([
            bm_body.verts.new((nx + math.cos(a) * nr, ny, nz + math.sin(a) * nr))
            for a in [k * math.tau / 6 for k in range(6)]
        ])
    for ri in range(len(n_rings) - 1):
        for k in range(6):
            nk = (k + 1) % 6
            bm_body.faces.new((n_rings[ri][k], n_rings[ri][nk], n_rings[ri + 1][nk], n_rings[ri + 1][k]))
    # Tail plume & slender trailing legs
    _bm_add_box(bm_body, 0.0, -0.95, 0.02, 0.26, 0.55, 0.06, mat_idx=1)
    _bm_add_box(bm_body, -0.07, -1.25, -0.04, 0.035, 0.95, 0.035, mat_idx=1)
    _bm_add_box(bm_body,  0.07, -1.25, -0.04, 0.035, 0.95, 0.035, mat_idx=1)

    m_body = bpy.data.meshes.new("CraneBodyProto")
    bm_body.to_mesh(m_body)
    bm_body.free()
    _set_mesh_smooth(m_body)
    m_body.materials.append(mat_crane)
    m_body.materials.append(mat_dark)

    # Curved sweeping wings (side = -1 for Left, +1 for Right), pivot at shoulder x=0!
    def make_wing(wname, side):
        bm_w = bmesh.new()
        span_pts = [
            (0.0,  0.34, -0.34,  0.00),
            (0.65, 0.38, -0.36,  0.14),
            (1.35, 0.26, -0.34,  0.18),
            (2.05, 0.06, -0.28,  0.06),
            (2.55, -0.10, -0.20, -0.06),
        ]
        cols = []
        for dist, y_lead, y_trail, z_arch in span_pts:
            x = side * dist
            cols.append((
                bm_w.verts.new((x, y_lead,  z_arch + 0.03)),
                bm_w.verts.new((x, (y_lead + y_trail) * 0.5, z_arch + 0.05)),
                bm_w.verts.new((x, y_trail, z_arch - 0.02)),
            ))
        for i in range(len(cols) - 1):
            # Dark feather tips on outer 2 wing segments (authentic Chinese red-crowned crane silhouette!)
            mi = 1 if i >= 2 else 0
            f1 = bm_w.faces.new((cols[i][0], cols[i + 1][0], cols[i + 1][1], cols[i][1]))
            f2 = bm_w.faces.new((cols[i][1], cols[i + 1][1], cols[i + 1][2], cols[i][2]))
            f1.material_index = mi
            f2.material_index = mi
        mw = bpy.data.meshes.new(wname)
        bm_w.to_mesh(mw)
        bm_w.free()
        _set_mesh_smooth(mw)
        mw.materials.append(mat_crane)
        mw.materials.append(mat_dark)
        return mw

    return m_body, make_wing("CraneWingLProto", -1.0), make_wing("CraneWingRProto", 1.0)


def _build_crane_flock(col, mats_dict, f_sun_cut):
    """
    Flock of 24 White Cranes soaring across the canyon with smooth wing-flapping animation:
      - 14 Hero Cranes gliding right through Shot 4 (y=80..128, z=8.5..18m) alongside Waterfall 1!
      - 10 Panorama/Climax Cranes soaring gracefully across Shots 6a, 6b & 7 (y=165..295, z=18..42m)!
    """
    mat_crane = _mat(mats_dict, "crane", "snow")
    mat_dark  = _mat(mats_dict, "wood", "drop")
    m_body, m_wl, m_wr = _build_crane_prototypes(mat_crane, mat_dark)

    rng = random.Random(202677)
    cranes = []

    # Group A: 14 Hero Shot-4 Cranes (positioned so at F110 they form a dramatic soaring V-echelon right in front of Waterfall 1!)
    for i in range(14):
        root = bpy.data.objects.new(f"CraneHero_{i:02d}", m_body)
        sc = rng.uniform(0.72, 1.02)
        root.scale = (sc, sc, sc)
        _link_obj(root, col)

        wl = bpy.data.objects.new(f"CraneHero_{i:02d}_WL", m_wl)
        wr = bpy.data.objects.new(f"CraneHero_{i:02d}_WR", m_wr)
        wl.parent = root
        wr.parent = root
        _link_obj(wl, col)
        _link_obj(wr, col)

        # Anchor position right at F110 so composition is guaranteed breathtaking!
        v_rank = i - 6.5
        y_110 = 100.0 + v_rank * 2.15 + rng.uniform(-1.4, 1.4)
        lat_110 = 1.5 + abs(v_rank) * 0.95 * (1.0 if i % 2 == 0 else -0.65) + rng.uniform(-1.5, 1.5)
        z_110 = 11.2 + rng.uniform(-2.6, 5.2)
        speed_y = rng.uniform(0.24, 0.34)
        phase = rng.uniform(0.0, math.tau)
        flap_freq = rng.uniform(0.36, 0.48)

        # Flight path across F70..F160 (active throughout Shot 3 exit, Shot 4, Shot 5 approach)
        for fk in range(70, 165, 5):
            dt = fk - 110
            yy = y_110 + speed_y * dt
            xx = river_x(yy) + lat_110 + 1.2 * math.sin(fk * 0.045 + phase)
            zz = z_110 + 0.65 * math.sin(fk * 0.06 + phase)
            tang = river_tangent(yy)
            yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5
            root.location = (xx, yy, zz)
            root.rotation_euler = (0.04 * math.sin(fk * 0.08 + phase), 0.14 * math.cos(fk * 0.05 + phase), yaw)
            root.keyframe_insert(data_path="location", frame=fk)
            root.keyframe_insert(data_path="rotation_euler", frame=fk)

            flap = math.radians(34.0) * math.sin(fk * flap_freq + phase)
            wl.rotation_euler = (0.0,  flap, 0.0)
            wr.rotation_euler = (0.0, -flap, 0.0)
            wl.keyframe_insert(data_path="rotation_euler", frame=fk)
            wr.keyframe_insert(data_path="rotation_euler", frame=fk)
        cranes.append(root)

    # Group B: 10 High-Valley & Climax Cranes soaring through Shot 6b (F200) & Shot 7 (F255)!
    for i in range(10):
        root = bpy.data.objects.new(f"CraneValley_{i:02d}", m_body)
        sc = rng.uniform(0.95, 1.35)
        root.scale = (sc, sc, sc)
        _link_obj(root, col)

        wl = bpy.data.objects.new(f"CraneValley_{i:02d}_WL", m_wl)
        wr = bpy.data.objects.new(f"CraneValley_{i:02d}_WR", m_wr)
        wl.parent = root
        wr.parent = root
        _link_obj(wl, col)
        _link_obj(wr, col)

        y_start = 182.0 + i * 9.5 + rng.uniform(-3.0, 3.0)
        lat_off = rng.uniform(-14.0, 14.0)
        z_base = rng.uniform(19.0, 35.0)
        speed_y = rng.uniform(0.22, 0.32)
        phase = rng.uniform(0.0, math.tau)
        flap_freq = rng.uniform(0.32, 0.44)

        for fk in range(150, min(f_sun_cut, 330), 6):
            dt = fk - 210
            yy = y_start + speed_y * dt
            xx = river_x(yy) + lat_off + 3.5 * math.sin(fk * 0.035 + phase)
            zz = z_base + 1.4 * math.sin(fk * 0.05 + phase)
            tang = river_tangent(yy)
            yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5
            root.location = (xx, yy, zz)
            root.rotation_euler = (0.03, 0.16 * math.cos(fk * 0.04 + phase), yaw)
            root.keyframe_insert(data_path="location", frame=fk)
            root.keyframe_insert(data_path="rotation_euler", frame=fk)

            flap = math.radians(30.0) * math.sin(fk * flap_freq + phase)
            wl.rotation_euler = (0.0,  flap, 0.0)
            wr.rotation_euler = (0.0, -flap, 0.0)
            wl.keyframe_insert(data_path="rotation_euler", frame=fk)
            wr.keyframe_insert(data_path="rotation_euler", frame=fk)
        cranes.append(root)

    return cranes


# ---------------------------------------------------------------------------
# 8. 4 Traditional Sailed Boats (帆船) + Low River Mist Ribbons + Lantern Strings
# ---------------------------------------------------------------------------
def _get_or_create_lantern_mesh(mat_lantern):
    mname = "SharedPalaceLanternMesh"
    if mname in bpy.data.meshes:
        return bpy.data.meshes[mname]
    bm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.40)
    for v in res["verts"]:
        v.co.x *= 0.86
        v.co.y *= 0.86
        v.co.z *= 1.32
    mesh = bpy.data.meshes.new(mname)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_lantern)
    return mesh


def _build_sailboat_prototype(mat_wood, mat_sail, mat_lantern):
    """Traditional Chinese river junk boat with curved hull, timber mast, tall billowing ribbed sail & bow lantern."""
    bm = bmesh.new()
    # Material slots: 0=wood, 1=sail, 2=lantern

    # Curved boat hull
    rings = []
    for i in range(13):
        u = i / 12.0
        yy = (u - 0.5) * 5.6
        wp = math.sin(u * math.pi) ** 0.72
        w = 0.96 * wp + 0.05
        rock = 0.52 * ((u - 0.48) * 2.0) ** 2
        d = 0.48 * (0.45 + 0.55 * wp)
        pts = [(-w, yy, rock + d), (-w * 0.6, yy, rock), (w * 0.6, yy, rock), (w, yy, rock + d)]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(12):
        for j in range(3):
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))
            f.material_index = 0
    # Deck planks + aft cabin
    _bm_add_box(bm, 0.0, -0.2, 0.48, 1.45, 3.6, 0.10, mat_idx=0)
    _bm_add_box(bm, 0.0, -1.25, 0.86, 1.25, 1.35, 0.72, mat_idx=0)

    # Tall Mast & Horizontal Battens
    _bm_add_cylinder(bm, 0.0, 0.45, 3.65, radius=0.075, depth=6.6, segs=8, mat_idx=0, r_top=0.045)

    # Tall Billowing Curved Chinese Junk Sail (slightly angled for wind-filled silhouette!)
    nu, nv = 6, 10
    s_grid = []
    for iv in range(nv + 1):
        tv = iv / float(nv)
        z = 1.25 + tv * 5.25
        w_sail = 1.85 * (1.0 - 0.28 * tv)
        billow_v = math.sin(tv * math.pi)
        row = []
        for iu in range(nu + 1):
            tu = (iu / float(nu)) - 0.5
            billow = 0.72 * billow_v * (1.0 - (tu * 2.0) ** 2)
            # Ribbed bamboo batten crease
            rib = 0.06 * abs(math.sin(tv * math.pi * 5.0))
            lx = tu * w_sail * 2.0
            ly = 0.52 + billow + rib
            # Slight yaw angle (22 deg) so sail catches light dramatically!
            ang = 0.38
            wx = lx * math.cos(ang) - (ly - 0.45) * math.sin(ang)
            wy = 0.45 + lx * math.sin(ang) + (ly - 0.45) * math.cos(ang)
            row.append(bm.verts.new((wx, wy, z)))
        s_grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((s_grid[iv][iu], s_grid[iv][iu + 1], s_grid[iv + 1][iu + 1], s_grid[iv + 1][iu]))
            f.material_index = 1

    # Warm glowing bow lantern
    prev = set(bm.faces)
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.25)
    for v in res["verts"]:
        v.co.y += 2.35
        v.co.z = v.co.z * 1.30 + 1.48
    for f in set(bm.faces) - prev:
        f.material_index = 2

    mesh = bpy.data.meshes.new("TraditionalSailboatProto")
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    for m in (mat_wood, mat_sail, mat_lantern):
        mesh.materials.append(m)
    return mesh


def _build_sailed_boats(col, mats_dict, f_sun_cut):
    """4 Traditional Sailed Boats along the winding waterway (tucked cleanly outside ±4.8m flight corridor)."""
    mat_wood = _mat(mats_dict, "wood", "ground")
    mat_sail = _mat(mats_dict, "sail", "snow")
    mat_lan  = _mat(mats_dict, "lantern", "ring")

    proto = _build_sailboat_prototype(mat_wood, mat_sail, mat_lan)
    boat_specs = [
        # (y_pos, lateral_offset, scale, extra_yaw)
        ( 42.0,  5.55, 0.92,  0.14),  # Boat 0: Shot 1 & Shot 2 right bank
        (161.0, -5.50, 1.02, -0.16),  # Boat 1: Shot 6a hero sailboat!
        (179.0,  5.45, 0.96,  0.18),  # Boat 2: Shot 6a & Shot 6b paired with Pagoda 4!
        (228.0, -5.50, 1.00, -0.14),  # Boat 3: Shot 6b & Shot 7 near Waterfall 2!
    ]
    boats = []
    for idx, (yb, lat, sc, dyaw) in enumerate(boat_specs):
        cx = river_x(yb) + lat
        tang = river_tangent(yb)
        yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5 + dyaw
        bo = bpy.data.objects.new(f"TraditionalSailboat_{idx}", proto)
        bo.scale = (sc, sc, sc)
        _link_obj(bo, col)
        for fk in range(1, f_sun_cut + 1, 18):
            bob = 0.08 * math.sin(fk * 0.09 + idx * 1.5)
            roll = 0.045 * math.sin(fk * 0.07 + idx * 2.1)
            bo.location = (cx, yb + fk * 0.006, 0.04 + bob)
            bo.rotation_euler = (0.02 * math.cos(fk * 0.08 + idx), roll, yaw)
            bo.keyframe_insert(data_path="location", frame=fk)
            bo.keyframe_insert(data_path="rotation_euler", frame=fk)
        boats.append(bo)
    return boats


def _build_low_river_mist_ribbons(col, mats_dict, f_sun_cut):
    """8 graceful low river mist ribbons drifting smoothly along the winding banks (visible_shadow=False)."""
    mat_mist = _mat(mats_dict, "mist", "snow")
    ribbon_ranges = [
        ( 16.0,  58.0, -6.5, 1.2, 6.2),
        ( 48.0,  94.0,  7.2, 1.6, 6.8),
        ( 86.0, 130.0, -7.0, 1.5, 6.5),
        (142.0, 188.0,  6.8, 1.8, 7.2),
        (170.0, 218.0, -7.4, 2.0, 7.5),
        (206.0, 256.0,  7.5, 2.2, 7.8),
        (242.0, 292.0, -7.8, 2.5, 8.2),
        (278.0, 326.0,  7.0, 2.8, 8.0),
    ]
    ribbons = []
    for idx, (y0, y1, lat, z_h, width) in enumerate(ribbon_ranges):
        bm = bmesh.new()
        steps = 18
        rows = []
        for i in range(steps + 1):
            u = i / float(steps)
            yy = y0 + u * (y1 - y0)
            cx = river_x(yy) + lat + 1.4 * math.sin(u * math.pi * 2.0 + idx)
            taper = math.sin(u * math.pi) ** 0.55
            hw = width * 0.5 * max(0.15, taper)
            zz = z_h + 0.55 * math.sin(u * math.pi * 3.0 + idx)
            rows.append([
                bm.verts.new((cx - hw, yy, zz - 0.15)),
                bm.verts.new((cx,      yy, zz + 0.45)),
                bm.verts.new((cx + hw, yy, zz - 0.15)),
            ])
        for i in range(steps):
            bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
            bm.faces.new((rows[i][1], rows[i][2], rows[i + 1][2], rows[i + 1][1]))
        mesh = bpy.data.meshes.new(f"RiverMistRibbonM_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        _set_mesh_smooth(mesh)
        mesh.materials.append(mat_mist)
        obj = bpy.data.objects.new(f"RiverMistRibbon_{idx}", mesh)
        obj.visible_shadow = False
        _link_obj(obj, col)
        obj.location = (0.0, 0.0, 0.0)
        obj.keyframe_insert(data_path="location", frame=1)
        obj.location = (1.5 if idx % 2 == 0 else -1.5, 5.5, 0.35)
        obj.keyframe_insert(data_path="location", frame=f_sun_cut)
        ribbons.append(obj)
    return ribbons


def _build_hanging_lantern_strings(col, mats_dict):
    """5 catenary strings of glowing red-gold lanterns spanning pavilions & bridges (high above flight tunnel!)."""
    mat_lan  = _mat(mats_dict, "lantern", "ring")
    mat_wood = _mat(mats_dict, "wood", "ground")
    lan_mesh = _get_or_create_lantern_mesh(mat_lan)

    string_specs = [
        # (name, p_start, p_end, sag, num_lanterns)
        ("LanternStr_Pagoda1",
         Vector((river_x(Y_PAGODA1) - 10.5, Y_PAGODA1 - 2.0, 12.2)),
         Vector((river_x(Y_PAGODA1 - 12.0) - 9.5, Y_PAGODA1 - 12.0, 9.8)), 1.4, 5),
        ("LanternStr_ArchApproach",
         Vector((river_x(Y_ARCH - 6.0) - 8.5, Y_ARCH - 6.0, 11.8)),
         Vector((river_x(Y_ARCH - 6.0) + 8.5, Y_ARCH - 6.0, 11.8)), 1.6, 7),
        ("LanternStr_VermilionSpan",
         Vector((river_x(Y_VERMILION + 5.0) - 8.8, Y_VERMILION + 5.0, 12.0)),
         Vector((river_x(Y_VERMILION + 5.0) + 8.8, Y_VERMILION + 5.0, 12.0)), 1.6, 7),
        ("LanternStr_Pagoda4",
         Vector((river_x(176.0) - 11.8, 176.0 + 1.5, 11.5)),
         Vector((river_x(166.0) - 10.2, 166.0, 9.2)), 1.3, 5),
        ("LanternStr_Pavilion5",
         Vector((river_x(248.0) + 13.5, 248.0 - 2.0, 19.5)),
         Vector((river_x(240.0) + 12.5, 240.0, 17.0)), 1.2, 5),
    ]

    for sname, p0, p1, sag, n_lan in string_specs:
        # Thin catenary cord mesh
        bm = bmesh.new()
        segs = 14
        prev_ring = None
        for i in range(segs + 1):
            u = i / float(segs)
            pt = p0.lerp(p1, u)
            pt.z -= sag * 4.0 * u * (1.0 - u)
            ring = [
                bm.verts.new((pt.x + math.cos(a) * 0.045, pt.y + math.sin(a) * 0.045, pt.z))
                for a in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5)
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
            prev_ring = ring
        cmesh = bpy.data.meshes.new(sname + "_CordM")
        bm.to_mesh(cmesh)
        bm.free()
        cmesh.materials.append(mat_wood)
        cobj = bpy.data.objects.new(sname + "_Cord", cmesh)
        cobj.visible_shadow = False
        _link_obj(cobj, col)

        for k in range(n_lan):
            u = (k + 1) / float(n_lan + 1)
            pt = p0.lerp(p1, u)
            pt.z -= sag * 4.0 * u * (1.0 - u) + 0.42
            lo = bpy.data.objects.new(f"{sname}_L{k}", lan_mesh)
            lo.location = pt
            lo.scale = (0.78, 0.78, 0.78)
            lo.visible_shadow = False
            _link_obj(lo, col)


# ---------------------------------------------------------------------------
# 9. Six Winter Tree & Flora Species (Plum, Ginkgo, Pink, Red Maple, Bamboo, Cliffside Pine!)
# ---------------------------------------------------------------------------
def _build_blossom_tree_prototype(name, mat_trunk, mat_canopy, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    segs, levels = 7, 7
    rings = []
    cx, cy = 0.0, 0.0
    for il in range(levels):
        t = il / float(levels - 1)
        z = t * 4.0
        cx += rng.uniform(-0.22, 0.22) * t
        cy += rng.uniform(-0.20, 0.20) * t
        r = 0.25 * (1.0 - 0.72 * t)
        rings.append([
            bm.verts.new((cx + math.cos(a) * r, cy + math.sin(a) * r, z))
            for a in [j * math.tau / segs for j in range(segs)]
        ])
    for il in range(levels - 1):
        for j in range(segs):
            nj = (j + 1) % segs
            f = bm.faces.new((rings[il][j], rings[il][nj], rings[il + 1][nj], rings[il + 1][j]))
            f.material_index = 0

    clusters = [
        (cx,        cy,        4.60, 1.72),
        (cx + 1.20, cy + 0.55, 3.80, 1.38),
        (cx - 1.15, cy + 0.45, 3.95, 1.42),
        (cx + 0.50, cy - 1.15, 3.65, 1.32),
        (cx - 0.68, cy - 0.92, 4.18, 1.28),
        (cx + 0.18, cy + 0.30, 5.35, 1.24),
    ]
    for ox, oy, oz, rad in clusters:
        prev = set(bm.faces)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in res["verts"]:
            nv = noise.noise(Vector((v.co.x * 0.92 + ox, v.co.y * 0.92 + oy, v.co.z * 0.92 + seed)))
            v.co.x = v.co.x * (1.06 + 0.28 * nv) + ox
            v.co.y = v.co.y * (1.06 + 0.28 * nv) + oy
            v.co.z = v.co.z * (0.72 + 0.22 * nv) + oz
        for f in set(bm.faces) - prev:
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_canopy)
    return mesh


def _build_red_maple_prototype(name, mat_trunk, mat_maple, seed=51):
    """Graceful Japanese/Chinese Red Maple (红枫) with wide spreading flattened layered crimson leaf pads."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # Crooked spreading trunk + 3 wide forked branches
    _bm_add_cylinder(bm, 0.0, 0.0, 1.8, radius=0.26, depth=3.6, segs=7, mat_idx=0, r_top=0.14)
    pads = [
        ( 0.0,  0.0,  4.8, 2.35, 1.95, 0.55),
        (-1.75, 0.65, 3.9, 1.85, 1.55, 0.45),
        ( 1.85,-0.55, 4.1, 1.95, 1.65, 0.48),
        ( 0.45, 1.55, 4.3, 1.65, 1.45, 0.44),
        (-0.85,-1.45, 3.6, 1.60, 1.35, 0.42),
        ( 0.25, 0.15, 5.65, 1.55, 1.30, 0.44),
    ]
    for ox, oy, oz, sx, sy, sz in pads:
        prev = set(bm.faces)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            nv = noise.noise(Vector((v.co.x * 1.3 + ox + seed, v.co.y * 1.3 + oy, v.co.z * 1.3)))
            v.co.x = v.co.x * sx * (1.0 + 0.24 * nv) + ox
            v.co.y = v.co.y * sy * (1.0 + 0.24 * nv) + oy
            v.co.z = v.co.z * sz * (1.0 + 0.18 * nv) + oz
        for f in set(bm.faces) - prev:
            f.material_index = 1
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_maple)
    return mesh


def _build_bamboo_grove_prototype(name, mat_bamboo, seed=61):
    """Tight swaying cluster of 9 slender jointed emerald/ink bamboo culms with feathery top fronds."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for s_i in range(9):
        bx = rng.uniform(-1.15, 1.15)
        by = rng.uniform(-1.15, 1.15)
        h = rng.uniform(5.2, 8.8)
        lean_x = rng.uniform(-0.45, 0.45)
        lean_y = rng.uniform(-0.45, 0.45)
        r_base = rng.uniform(0.055, 0.088)
        segs, rings = 6, 7
        ring_v = []
        for ir in range(rings):
            t = ir / float(rings - 1)
            zz = t * h
            cx = bx + lean_x * (t ** 1.5)
            cy = by + lean_y * (t ** 1.5)
            rr = r_base * (1.0 - 0.55 * t) * (1.15 if (ir % 2 == 1) else 1.0)
            ring_v.append([
                bm.verts.new((cx + math.cos(a) * rr, cy + math.sin(a) * rr, zz))
                for a in [j * math.tau / segs for j in range(segs)]
            ])
        for ir in range(rings - 1):
            for j in range(segs):
                nj = (j + 1) % segs
                bm.faces.new((ring_v[ir][j], ring_v[ir][nj], ring_v[ir + 1][nj], ring_v[ir + 1][j]))
        # Wispy feathery bamboo leaf clusters at upper 2 nodes
        for l_z in (0.72, 0.94):
            lx = bx + lean_x * (l_z ** 1.5) + rng.uniform(-0.4, 0.4)
            ly = by + lean_y * (l_z ** 1.5) + rng.uniform(-0.4, 0.4)
            lz = h * l_z
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            for v in res["verts"]:
                v.co.x = v.co.x * 0.85 + lx
                v.co.y = v.co.y * 0.65 + ly
                v.co.z = v.co.z * 0.24 + lz
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_bamboo)
    return mesh


def _build_cliffside_pine_prototype(name, mat_trunk, mat_pine_needle, seed=71):
    """Iconic Huangshan/Shan-Shui Cliffside Twisted Pine (崖上迎客松) leaning dramatically over the gorge."""
    bm = bmesh.new()
    # Curved horizontal-sweeping gnarled trunk (sweeps along +X so we orient it toward the canyon!)
    pts = [
        (0.0,  0.0,  0.0, 0.30),
        (0.9,  0.15, 0.85, 0.25),
        (2.1, -0.10, 1.35, 0.20),
        (3.4,  0.22, 1.55, 0.15),
        (4.5,  0.05, 1.95, 0.10),
    ]
    segs = 6
    rings = []
    for px, py, pz, pr in pts:
        rings.append([
            bm.verts.new((px, py + math.cos(a) * pr, pz + math.sin(a) * pr))
            for a in [j * math.tau / segs for j in range(segs)]
        ])
    for ir in range(len(rings) - 1):
        for j in range(segs):
            nj = (j + 1) % segs
            f = bm.faces.new((rings[ir][j], rings[ir][nj], rings[ir + 1][nj], rings[ir + 1][j]))
            f.material_index = 0

    # Flat layered bonsai pine-needle clouds!
    needle_pads = [
        (1.6,  0.3, 2.05, 1.55, 1.25, 0.34),
        (3.0, -0.4, 2.15, 1.75, 1.35, 0.36),
        (4.3,  0.1, 2.45, 1.65, 1.20, 0.32),
        (2.3,  0.9, 2.55, 1.30, 1.05, 0.30),
        (0.8, -0.4, 1.85, 1.25, 1.00, 0.30),
    ]
    for ox, oy, oz, sx, sy, sz in needle_pads:
        prev = set(bm.faces)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            nv = noise.noise(Vector((v.co.x * 1.4 + ox + seed, v.co.y * 1.4 + oy, v.co.z * 1.4)))
            v.co.x = v.co.x * sx * (1.0 + 0.22 * nv) + ox
            v.co.y = v.co.y * sy * (1.0 + 0.22 * nv) + oy
            v.co.z = v.co.z * sz * (1.0 + 0.16 * nv) + oz
        for f in set(bm.faces) - prev:
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _set_mesh_smooth(mesh)
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_pine_needle)
    return mesh


def _scatter_all_winter_flora(col, mats_dict):
    """
    Scatter 165+ instanced trees & flora across 6 distinct species:
      1. Crimson Plum (plum)
      2. Imperial Gold Ginkgo (ginkgo)
      3. Peach-Pink Blossom (pink)
      4. Red Maple (maple)
      5. Bamboo Groves (bamboo)
      6. Cliffside Twisted Pines (崖上松)
    Strictly clear of ±4.8m flight corridor & bridges!
    """
    mat_wood   = _mat(mats_dict, "wood", "ground")
    mat_plum   = _mat(mats_dict, "plum", "lantern")
    mat_ginkgo = _mat(mats_dict, "ginkgo", "ring")
    mat_pink   = _mat(mats_dict, "pink", "plum")
    mat_maple  = _mat(mats_dict, "maple", "plum")
    mat_bamboo = _mat(mats_dict, "bamboo", "ginkgo")

    plum_p   = [_build_blossom_tree_prototype("Proto_PlumA", mat_wood, mat_plum, seed=11),
                _build_blossom_tree_prototype("Proto_PlumB", mat_wood, mat_plum, seed=17)]
    ginkgo_p = [_build_blossom_tree_prototype("Proto_GinkgoA", mat_wood, mat_ginkgo, seed=23),
                _build_blossom_tree_prototype("Proto_GinkgoB", mat_wood, mat_ginkgo, seed=29)]
    pink_p   = [_build_blossom_tree_prototype("Proto_PinkA", mat_wood, mat_pink, seed=37),
                _build_blossom_tree_prototype("Proto_PinkB", mat_wood, mat_pink, seed=43)]
    maple_p  = [_build_red_maple_prototype("Proto_MapleA", mat_wood, mat_maple, seed=51),
                _build_red_maple_prototype("Proto_MapleB", mat_wood, mat_maple, seed=57)]
    bamboo_p = [_build_bamboo_grove_prototype("Proto_BambooA", mat_bamboo, seed=61),
                _build_bamboo_grove_prototype("Proto_BambooB", mat_bamboo, seed=67)]
    pine_p   = _build_cliffside_pine_prototype("Proto_CliffPine", mat_wood, mat_bamboo, seed=71)

    rng = random.Random(889944)
    count = 0

    groves = [
        # Shot 1 & Shot 2 banks
        (Y_SPLASH + 8.0,  -1, plum_p,    6,  9.0),
        (Y_SPLASH + 10.0,  1, maple_p,   5,  9.0),
        # Shot 3: Hero Pagoda 1 surrounded by blazing Crimson Plums & Red Maples!
        (Y_PAGODA1,       -1, plum_p,    9, 13.0),
        (Y_PAGODA1 + 4.0, -1, maple_p,   8, 12.0),
        (Y_PAGODA1 + 8.0,  1, ginkgo_p,  5, 11.0),
        # Shot 4: Waterfall 1 & Crane canyon framed by Bamboo, Maples & Peach-Pink!
        (Y_WATERFALL1,    -1, bamboo_p,  7, 13.0),
        (Y_WATERFALL1,     1, maple_p,   8, 13.0),
        (Y_WATERFALL1 + 6, 1, bamboo_p,  6, 11.0),
        # Shot 5: Framing Snow Stone Arch & Vermilion Bridge approaches!
        (Y_ARCH - 11.0,   -1, plum_p,    5,  6.5),
        (Y_ARCH - 11.0,    1, ginkgo_p,  5,  6.5),
        (Y_VERMILION + 10,-1, maple_p,   5,  6.5),
        # Shot 6a: Sailboat Cove — Bamboo Groves + Imperial Gold Ginkgo + Pagoda 4!
        (Y_SAIL_COVE,     -1, ginkgo_p, 11, 15.0),
        (Y_SAIL_COVE + 4, -1, bamboo_p,  8, 14.0),
        (Y_SAIL_COVE + 6,  1, bamboo_p,  7, 14.0),
        (Y_SAIL_COVE + 10, 1, maple_p,   6, 12.0),
        # Shot 6b: Grand Valley Tapestry — Peach-Pink, Red Maple & Gold Ginkgo!
        (Y_PINK_MAPLE,     1, pink_p,   12, 16.0),
        (Y_PINK_MAPLE + 4, 1, maple_p,   8, 14.0),
        (Y_PINK_MAPLE,    -1, ginkgo_p,  8, 14.0),
        # Shot 7: Climax Full-Color Forest (all vibrant pigments!)
        (Y_TWIN_PEAKS,    -1, plum_p,    7, 14.0),
        (Y_TWIN_PEAKS,     1, pink_p,    7, 14.0),
        (Y_CLIMAX,        -1, maple_p,   8, 16.0),
        (Y_CLIMAX,         1, ginkgo_p,  8, 16.0),
        (Y_CLIMAX + 10,   -1, bamboo_p,  6, 13.0),
        # Shot 8: Sun Ridge framing groves
        (Y_SUN_RIDGE - 10,-1, pink_p,    5, 11.0),
        (Y_SUN_RIDGE - 10, 1, maple_p,   5, 11.0),
    ]

    for yc, side, tmeshes, num, sp_y in groves:
        for k in range(num):
            y = yc + rng.uniform(-sp_y, sp_y)
            if abs(y - Y_ARCH) < 5.2 or abs(y - Y_VERMILION) < 5.2:
                continue
            s = rng.uniform(0.84, 1.42)
            min_lat = max(8.0, FLIGHT_CLEAR_HALF_W + 2.6 * s)
            lat = rng.uniform(min_lat, min_lat + 8.5) * side
            x = river_x(y) + lat
            z = canyon_ground_z(x, y)
            tmesh = tmeshes[(count + k) % len(tmeshes)]
            o = bpy.data.objects.new(f"WinterFlora_{count:03d}", tmesh)
            o.location = (x, y, z - 0.25)
            o.scale = (s, s, s * rng.uniform(0.92, 1.22))
            lean = -side * rng.uniform(0.02, 0.09)
            o.rotation_euler = (rng.uniform(-0.04, 0.04), lean, rng.uniform(0.0, math.tau))
            _link_obj(o, col)
            count += 1

    # 16 Dramatic Cliffside Twisted Pines (崖上迎客松) jutting out from high cliff ledges!
    cliff_pine_spots = [
        ( 46.0, -1, 12.0), ( 58.0, -1, 14.5), ( 68.0, -1, 11.5),
        ( 88.0,  1, 15.0), (104.0,  1, 18.0), (118.0,  1, 13.5),
        (164.0, -1, 14.0), (186.0,  1, 15.5), (204.0, -1, 16.0),
        (218.0, -1, 19.0), (236.0,  1, 17.5), (252.0, -1, 18.0),
        (266.0,  1, 16.5), (284.0, -1, 17.0), (302.0, -1, 18.5), (304.0, 1, 19.0),
    ]
    for pi, (py, side, pz) in enumerate(cliff_pine_spots):
        px = river_x(py) + side * rng.uniform(13.5, 16.5)
        po = bpy.data.objects.new(f"CliffTwistedPine_{pi:02d}", pine_p)
        sc = rng.uniform(1.0, 1.42)
        po.location = (px, py, max(pz, canyon_ground_z(px, py) + 2.5))
        po.scale = (sc, sc, sc)
        # Orient +X trunk branch gracefully OUTWARD toward the river canyon!
        yaw = (0.0 if side < 0 else math.pi) + rng.uniform(-0.35, 0.35)
        po.rotation_euler = (0.0, rng.uniform(-0.12, 0.12), yaw)
        _link_obj(po, col)
        count += 1

    return count


# ---------------------------------------------------------------------------
# 10. Hero Ink Droplet (High-Altitude Plunge!) + Splash Rings + 9 Explosive Splatters
# ---------------------------------------------------------------------------
def _build_ink_droplet_and_splash(col, f_splash, mat_drop, mat_ring):
    """
    Hero ink droplet plunging dramatically from high panoramic altitude (z=42m -> 0.18m)
    into the frozen river at Y_SPLASH on F_SPLASH, triggering 4 concentric gold shockwave rings!
    """
    bm = bmesh.new()
    mesh = bpy.data.meshes.new("InkDropMesh")
    drop = bpy.data.objects.new("HeroInkDroplet", mesh)
    _link_obj(drop, col)

    segs, rings = 20, 14
    r_verts = []
    for ir in range(1, rings):
        u = ir / float(rings)
        z = (u - 0.32) * 2.25
        rad = 0.72 * math.sin(u * math.pi) * ((1.0 - u) ** 0.42)
        r_verts.append([
            bm.verts.new((math.cos(a) * rad, math.sin(a) * rad, z))
            for a in [j * math.tau / segs for j in range(segs)]
        ])
    bot = bm.verts.new((0.0, 0.0, -0.78))
    top = bm.verts.new((0.0, 0.0, 1.85))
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
    _set_smooth(drop)
    drop.data.materials.append(mat_drop)

    sx = river_x(Y_SPLASH)
    for f in range(1, f_splash + 3):
        u = min(1.0, (f - 1) / max(1.0, float(f_splash - 1)))
        # Starts high at z=41.5m (clearly visible in Shot 1's z>=40m panorama!) and accelerates down to ice!
        z = 41.5 * (1.0 - u ** 1.85) + 0.16
        # Slightly larger at high altitude so silhouette reads clearly in wide 14.5mm Shot 1, tightening near ice
        size_sc = 1.45 - 0.65 * u
        stretch = 1.0 + 0.65 * u
        drop.location = (sx, Y_SPLASH, z)
        drop.scale = (size_sc / math.sqrt(stretch), size_sc / math.sqrt(stretch), size_sc * stretch)
        drop.keyframe_insert(data_path="location", frame=f)
        drop.keyframe_insert(data_path="scale", frame=f)

    drop.hide_render = False
    drop.keyframe_insert(data_path="hide_render", frame=1)
    drop.hide_render = False
    drop.keyframe_insert(data_path="hide_render", frame=f_splash)
    drop.hide_render = True
    drop.keyframe_insert(data_path="hide_render", frame=f_splash + 1)

    # 4 Concentric Expanding 3D Molten-Gold Shockwave Rings erupting right on F32!
    for ri, delay in enumerate((0, 3, 7, 12)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=12, major_radius=1.0, minor_radius=0.075,
            location=(sx, Y_SPLASH, 0.16 + ri * 0.04)
        )
        ring = bpy.context.active_object
        ring.name = f"SplashGoldRing_{ri}"
        _link_obj(ring, col)
        _set_smooth(ring)
        ring.data.materials.append(mat_ring)

        f0 = f_splash + delay
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=1)
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=max(1, f0 - 1))
        ring.hide_render = False
        ring.keyframe_insert(data_path="hide_render", frame=f0)
        ring.hide_render = True
        ring.keyframe_insert(data_path="hide_render", frame=f0 + 36)

        for df, sc, zs in [(0, 0.45, 2.2), (6, 6.2, 1.5), (16, 16.0, 0.85), (34, 30.0, 0.18)]:
            ring.scale = (sc, sc, zs)
            ring.keyframe_insert(data_path="scale", frame=f0 + df)


def _build_explosive_burst_splatters(col, bursts, mats_dict, total_frames):
    """3D explosive pigment & molten-gold splatter droplet bursts erupting radially on all 9 beats."""
    mat_gold = mats_dict.get("ring") or mats_dict.get("lantern")
    mat_drop = mats_dict.get("drop") or mat_gold
    pigment_cycle = [
        mats_dict.get("drop", mat_gold),
        _mat(mats_dict, "maple", "plum"),
        _mat(mats_dict, "waterfall", "river"),
        _mat(mats_dict, "pavilion_red", "lantern"),
        mats_dict.get("ginkgo", mat_gold),
        mats_dict.get("pink", mat_drop),
        _mat(mats_dict, "bamboo", "ginkgo"),
        mats_dict.get("lantern", mat_gold),
        mats_dict.get("ring", mat_gold),
    ]

    rng = random.Random(202699)
    for bi, (pos, f_start, r_fast, _r_slow) in enumerate(bursts):
        shell_mats = [mat_gold, pigment_cycle[bi % len(pigment_cycle)]]
        for si, smat in enumerate(shell_mats):
            bm = bmesh.new()
            n_drops = 30 if bi in (0, 3, 7) else 20
            for _ in range(n_drops):
                theta = rng.uniform(0.0, math.tau)
                phi = rng.uniform(0.06, math.pi * 0.48) if bi == 0 else rng.uniform(-0.22, math.pi * 0.48)
                d_r = rng.uniform(0.45, 1.35) * (1.0 + 0.35 * si)
                dir_v = Vector((
                    math.cos(theta) * math.cos(phi),
                    math.sin(theta) * math.cos(phi),
                    math.sin(phi),
                ))
                rad = rng.uniform(0.045, 0.125) * (1.25 if bi in (0, 3, 7) else 1.0)
                res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
                for v in res["verts"]:
                    proj = v.co.dot(dir_v)
                    v.co = v.co + dir_v * (proj * 0.9) + dir_v * d_r
            mesh = bpy.data.meshes.new(f"BurstSplatterM_{bi}_{si}")
            bm.to_mesh(mesh)
            bm.free()

            obj = bpy.data.objects.new(f"BurstSplatter_{bi}_{si}", mesh)
            obj.location = pos.copy()
            _link_obj(obj, col)
            _set_smooth(obj)
            obj.visible_shadow = False
            if smat is not None:
                obj.data.materials.append(smat)

            f0 = max(1, int(f_start) + si * 2)
            f_end = min(total_frames, f0 + 32)

            obj.hide_render = True
            obj.keyframe_insert(data_path="hide_render", frame=1)
            obj.hide_render = True
            obj.keyframe_insert(data_path="hide_render", frame=max(1, f0 - 1))
            obj.hide_render = False
            obj.keyframe_insert(data_path="hide_render", frame=f0)
            obj.hide_render = True
            obj.keyframe_insert(data_path="hide_render", frame=f_end)

            peak_sc = min(14.5, max(5.2, r_fast * 0.20)) * (1.0 + 0.24 * si)
            spin_dir = 1.0 if (bi + si) % 2 == 0 else -1.0
            for df, sc_frac, z_arc in [
                (0,  0.08,  0.0),
                (4,  0.46,  1.2),
                (10, 0.82,  2.1),
                (20, 1.12,  1.5),
                (31, 1.32, -0.4),
            ]:
                fk = min(total_frames, f0 + df)
                sc = peak_sc * sc_frac
                obj.scale = (sc, sc, sc)
                obj.location = (pos.x, pos.y, pos.z + z_arc)
                obj.rotation_euler = (0.0, 0.0, spin_dir * df * 0.035)
                obj.keyframe_insert(data_path="scale", frame=fk)
                obj.keyframe_insert(data_path="location", frame=fk)
                obj.keyframe_insert(data_path="rotation_euler", frame=fk)


# ---------------------------------------------------------------------------
# 11. 3,600 Crisp 3D Winter Snowflakes (Continuous Z Fall, Zero Z-Wrap!)
# ---------------------------------------------------------------------------
def _build_blizzard_snowfall(col, ctrl_group, f_splash, f_climax, f_sun_cut):
    mat_fl = bpy.data.materials.new("Mat_CanyonSnowflake")
    nt = mat_fl.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ctrl = nt.nodes.new("ShaderNodeGroup")
    ctrl.node_tree = ctrl_group

    c_fl, _ = _mix_color(nt, ctrl.outputs["ColorMask"], (0.34, 0.36, 0.40, 1.0), (1.0, 0.98, 0.95, 1.0))
    c_g, _ = _mix_color(nt, ctrl.outputs["GoldRim"], c_fl, (1.0, 0.84, 0.28, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_g, em.inputs["Color"])
    s_em, _ = _map_r(nt, ctrl.outputs["ColorMask"], 0.0, 1.0, 0.85, 2.5, clamp=True)
    nt.links.new(s_em, em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(202655)
    for li in range(12):
        is_corridor = li >= 9
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"CanyonSnowM_{li:02d}")
        obj = bpy.data.objects.new(f"CanyonSnow_{li:02d}", mesh)
        _link_obj(obj, col)
        for _ in range(300):
            yy = rng.uniform(-6.0, 336.0)
            if is_corridor:
                xx = river_x(yy) + rng.uniform(-6.5, 6.5)
                zz = rng.uniform(0.8, 22.0)
                r = rng.uniform(0.022, 0.056)
            else:
                xx = river_x(yy) + rng.uniform(-34.0, 34.0)
                zz = rng.uniform(1.0, 58.0)
                r = rng.uniform(0.035, 0.088)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            for v in res["verts"]:
                v.co += Vector((xx, yy, zz))
        bm.to_mesh(mesh)
        bm.free()
        obj.visible_shadow = False
        obj.data.materials.append(mat_fl)

        fall_s = rng.uniform(0.028, 0.056) if not is_corridor else rng.uniform(0.020, 0.042)
        wind_x = rng.uniform(0.024, 0.062) * (1.0 if li % 2 == 0 else -0.65)
        phase = rng.uniform(0.0, math.tau)
        za, xa = 0.0, 0.0
        for f in range(1, f_sun_cut + 10, 6):
            mult = 1.75 if f >= f_climax else (1.25 if f >= f_splash else 0.55)
            za -= fall_s * 6.0 * mult
            xa += wind_x * 6.0 * mult
            obj.location = (
                xa + math.sin(f * 0.052 + phase) * 0.85,
                math.cos(f * 0.041 + phase) * 0.65,
                za,
            )
            obj.keyframe_insert(data_path="location", frame=f)


# ---------------------------------------------------------------------------
# 12. Blazing Crimson-Gold Winter Sun + Unclipped 4D Sunburst Flash Veil
# ---------------------------------------------------------------------------
def _build_winter_sun_and_flash(col, cam_obj, sun_pos, f_climax, f_sun_cut, total_frames):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=14.5, location=sun_pos)
    sun_orb = bpy.context.active_object
    sun_orb.name = "HeroWinterSun"
    _link_obj(sun_orb, col)
    _set_smooth(sun_orb)
    sun_orb.visible_shadow = False

    mat_sun = _build_emissive_mat(
        "Mat_HeroSun",
        (1.0, 0.58, 0.14, 1.0),
        [
            (1, 1.5),
            (max(1, f_climax - 10), 2.0),
            (f_climax + 8, 15.0),
            (301, 24.0),
            (326, 12.0),
            (f_sun_cut, 8.2),
            (total_frames, 8.2),
        ],
    )
    _clamp_fcurves_no_overshoot(mat_sun.node_tree)
    sun_orb.data.materials.append(mat_sun)

    for fk, sc in [
        (1, 0.001),
        (max(1, f_climax - 10), 0.001),
        (f_climax + 4, 1.0),
        (301, 1.0),
        (f_sun_cut - 1, 0.58),
        (total_frames, 0.58),
    ]:
        sun_orb.scale = (sc, sc, sc)
        sun_orb.keyframe_insert(data_path="scale", frame=fk)
    _clamp_fcurves_no_overshoot(sun_orb)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=23.5, location=sun_pos)
    halo = bpy.context.active_object
    halo.name = "HeroSunHalo"
    _link_obj(halo, col)
    _set_smooth(halo)
    halo.visible_shadow = False

    for fk, sc in [(1, 1.0), (301, 1.0), (f_sun_cut - 1, 0.58), (total_frames, 0.58)]:
        halo.scale = (sc, sc, sc)
        halo.keyframe_insert(data_path="scale", frame=fk)
    _clamp_fcurves_no_overshoot(halo)

    mat_halo = bpy.data.materials.new("Mat_SunHalo")
    nt = mat_halo.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    inv, _ = _math_op(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], clamp=True)
    soft, _ = _math_op(nt, "POWER", inv, 2.15)
    v_h = nt.nodes.new("ShaderNodeValue")
    _key_val(v_h.outputs[0], [
        (1, 0.0),
        (max(1, f_climax - 4), 0.0),
        (f_climax + 14, 0.65),
        (301, 0.80),
        (326, 0.60),
        (f_sun_cut - 1, 0.48),
        (total_frames, 0.48),
    ])
    _clamp_fcurves_no_overshoot(nt)
    a_h, _ = _math_op(nt, "MULTIPLY", soft, v_h.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.68, 0.22, 1.0)
    em.inputs["Strength"].default_value = 6.8
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_h, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1])
    nt.links.new(em.outputs["Emission"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat_halo, "surface_render_method"):
        mat_halo.surface_render_method = "BLENDED"
    halo.data.materials.append(mat_halo)

    # Camera-parented unclipped animated 4D golden sunburst veil (active ONLY F343..F360!)
    bpy.ops.mesh.primitive_plane_add(size=7.0, location=(0.0, 0.0, -0.52))
    veil = bpy.context.active_object
    veil.name = "SunFlashVeil"
    _link_obj(veil, col)
    veil.parent = cam_obj
    veil.visible_shadow = False

    mat_v = bpy.data.materials.new("Mat_SunFlashVeil")
    ntv = mat_v.node_tree
    ntv.nodes.clear()
    outv = ntv.nodes.new("ShaderNodeOutputMaterial")

    vv = ntv.nodes.new("ShaderNodeValue")
    _key_val(vv.outputs[0], [
        (1, 0.0),
        (f_sun_cut - 6, 0.0),
        (f_sun_cut - 2, 0.55),
        (f_sun_cut, 1.0),
        (f_sun_cut + 1, 0.88),
        (f_sun_cut + 11, 0.0),
        (total_frames, 0.0),
    ])
    vv_clamped, _ = _map_r(ntv, vv.outputs[0], 0.0, 1.0, 0.0, 1.0, clamp=True, interp="LINEAR")

    tc_v = ntv.nodes.new("ShaderNodeTexCoord")
    vw = ntv.nodes.new("ShaderNodeValue")
    _key_val(vw.outputs[0], [
        (1, 0.0),
        (f_sun_cut - 6, 0.0),
        (f_sun_cut + 11, 9.5),
        (total_frames, 9.5),
    ])
    nz_v = ntv.nodes.new("ShaderNodeTexNoise")
    nz_v.noise_dimensions = "4D"
    nz_v.inputs["Scale"].default_value = 14.0
    nz_v.inputs["Detail"].default_value = 8.0
    nz_v.inputs["Roughness"].default_value = 0.72
    nz_v.inputs["Distortion"].default_value = 0.85
    ntv.links.new(tc_v.outputs["Object"], nz_v.inputs["Vector"])
    ntv.links.new(vw.outputs[0], nz_v.inputs["W"])
    _clamp_fcurves_no_overshoot(ntv)

    nz_fac, _ = _map_r(ntv, nz_v.outputs["Fac"], 0.28, 0.72, 0.0, 1.0, clamp=True, interp="SMOOTHSTEP")
    flash_col, _ = _mix_color(ntv, nz_fac, (0.82, 0.38, 0.06, 1.0), (0.98, 0.78, 0.34, 1.0))

    emv = ntv.nodes.new("ShaderNodeEmission")
    ntv.links.new(flash_col, emv.inputs["Color"])
    emv.inputs["Strength"].default_value = 2.05  # Unclipped warm gold under AgX!

    trv = ntv.nodes.new("ShaderNodeBsdfTransparent")
    msv = ntv.nodes.new("ShaderNodeMixShader")
    ntv.links.new(vv_clamped, msv.inputs["Fac"])
    ntv.links.new(trv.outputs["BSDF"], msv.inputs[1])
    ntv.links.new(emv.outputs["Emission"], msv.inputs[2])
    ntv.links.new(msv.outputs["Shader"], outv.inputs["Surface"])
    if hasattr(mat_v, "surface_render_method"):
        mat_v.surface_render_method = "BLENDED"
    veil.data.materials.append(mat_v)


# ---------------------------------------------------------------------------
# 13. ZONE B — Artist's Walnut Desk & Living 3D Scroll Painting Finale (F349..450)
# ---------------------------------------------------------------------------
def _build_desk_scroll_finale(col, mats_dict, f_sun_cut, total_frames):
    """
    Isolated at DESK_ORIGIN = (0, -350, 0):
      - Glare-free DISK key + rim lights
      - Dark walnut desk, silk-brocade scroll, chop seal, jade-capped rosewood rollers
      - Sculpted 3D miniature relief: 10 multi-peak clusters, winding blue river, arch,
        2 miniature crimson pagodas, 2 miniature sailboats, 38 mini trees, rising gold embers
      - Calligraphy brushes, slate inkstone, 3 glowing mineral pigment dishes!
    """
    ox, oy, oz = DESK_ORIGIN.x, DESK_ORIGIN.y, DESK_ORIGIN.z
    root = bpy.data.objects.new("DeskFinale_Root", None)
    root.location = (ox, oy, oz)
    _link_obj(root, col)

    mat_walnut = bpy.data.materials.new("Mat_WalnutDesk")
    nt = mat_walnut.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 9.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value = 3.8
    nw.inputs["Detail"].default_value = 8.0
    nw.inputs["Distortion"].default_value = 1.25
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    rw = nt.nodes.new("ShaderNodeValToRGB")
    rw.color_ramp.elements[0].color = (0.040, 0.019, 0.010, 1.0)
    rw.color_ramp.elements[1].color = (0.135, 0.068, 0.035, 1.0)
    nt.links.new(nw.outputs["Fac"], rw.inputs["Fac"])
    nt.links.new(rw.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35

    mat_paper = bpy.data.materials.new("Mat_ScrollPaper")
    ntp = mat_paper.node_tree
    bsdf_p = ntp.nodes.get("Principled BSDF")
    tcp = ntp.nodes.new("ShaderNodeTexCoord")
    sepp = ntp.nodes.new("ShaderNodeSeparateXYZ")
    ntp.links.new(tcp.outputs["Generated"], sepp.inputs["Vector"])
    np_g = ntp.nodes.new("ShaderNodeTexNoise")
    np_g.inputs["Scale"].default_value = 11.0
    np_g.inputs["Detail"].default_value = 9.0
    np_g.inputs["Roughness"].default_value = 0.80
    ntp.links.new(tcp.outputs["Generated"], np_g.inputs["Vector"])
    rp = ntp.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.14
    rp.color_ramp.elements[0].color = (0.78, 0.72, 0.59, 1.0)
    rp.color_ramp.elements[1].position = 0.92
    rp.color_ramp.elements[1].color = (0.12, 0.24, 0.44, 1.0)
    ep1 = rp.color_ramp.elements.new(0.56)
    ep1.color = (0.86, 0.64, 0.38, 1.0)
    ntp.links.new(sepp.outputs["Y"], rp.inputs["Fac"])
    p_tex, _ = _mix_color(ntp, 0.18, rp.outputs["Color"], np_g.outputs["Color"], blend_type="MULTIPLY")
    ntp.links.new(p_tex, bsdf_p.inputs["Base Color"])
    bsdf_p.inputs["Roughness"].default_value = 0.92

    mat_silk     = _simple_bsdf("Mat_ScrollSilk",     (0.58, 0.47, 0.30, 1.0), rough=0.72)
    mat_roller   = _simple_bsdf("Mat_ScrollRoller",   (0.08, 0.030, 0.012, 1.0), rough=0.22)
    mat_jade     = _simple_bsdf("Mat_ScrollJade",     (0.06, 0.48, 0.38, 1.0), rough=0.14)
    mat_seal     = _simple_bsdf("Mat_RedSealStamp",   (0.78, 0.05, 0.05, 1.0), rough=0.62)
    mat_inkst    = _simple_bsdf("Mat_Inkstone",       (0.028, 0.032, 0.042, 1.0), rough=0.26)
    mat_inkliq   = _simple_bsdf("Mat_LiquidInk",      (0.006, 0.008, 0.012, 1.0), rough=0.02)
    mat_porc     = _simple_bsdf("Mat_PorcelainDish",  (0.88, 0.85, 0.79, 1.0), rough=0.15)
    mat_bamboo   = _simple_bsdf("Mat_BrushBamboo",    (0.44, 0.27, 0.10, 1.0), rough=0.34)
    mat_rest     = _simple_bsdf("Mat_BrushRest",      (0.11, 0.045, 0.020, 1.0), rough=0.30)

    mat_pig_teal = _simple_bsdf("Mat_PigmentTeal", (0.02, 0.56, 0.50, 1.0), rough=0.10, em_col=(0.04, 0.76, 0.68, 1.0), em_s=0.60)
    mat_pig_red  = _simple_bsdf("Mat_PigmentRed",  (0.86, 0.05, 0.07, 1.0), rough=0.10, em_col=(0.98, 0.14, 0.16, 1.0), em_s=0.60)
    mat_pig_gold = _simple_bsdf("Mat_PigmentGold", (0.96, 0.68, 0.08, 1.0), rough=0.08, metal=0.78, em_col=(1.0, 0.76, 0.16, 1.0), em_s=0.80)

    # 1. Walnut Desk Surface (extended back to cleanly occlude distant Zone A canyon at top edge)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 4.0, -0.15))
    desk = bpy.context.active_object
    desk.scale = (28.0, 24.0, 0.30)
    desk.name = "WalnutDesk"
    _link_obj(desk, col)
    desk.parent = root
    desk.data.materials.append(mat_walnut)

    # 2. Silk-Mounted Handscroll + Xuan Paper Canvas + Red Artist Chop Seal + Rollers
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.012))
    silk = bpy.context.active_object
    silk.scale = (4.24, 2.40, 0.024)
    silk.name = "ScrollSilkMount"
    _link_obj(silk, col)
    silk.parent = root
    silk.data.materials.append(mat_silk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.026))
    canvas = bpy.context.active_object
    canvas.scale = (3.58, 1.94, 0.012)
    canvas.name = "ScrollCanvas"
    _link_obj(canvas, col)
    canvas.parent = root
    canvas.data.materials.append(mat_paper)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.56, 0.76, 0.034))
    seal = bpy.context.active_object
    seal.scale = (0.14, 0.14, 0.004)
    seal.name = "ArtistSealStamp"
    _link_obj(seal, col)
    seal.parent = root
    seal.data.materials.append(mat_seal)

    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.084, depth=2.58, location=(side * 2.16, 0.0, 0.084))
        rol = bpy.context.active_object
        rol.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        rol.name = f"ScrollRoller_{int(side > 0)}"
        _link_obj(rol, col)
        rol.parent = root
        _set_smooth(rol)
        rol.data.materials.append(mat_roller)
        for end_y in (-1.36, 1.36):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.066, depth=0.17, location=(side * 2.16, end_y, 0.084))
            cap = bpy.context.active_object
            cap.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
            cap.name = f"ScrollJadeCap_{int(side > 0)}_{int(end_y > 0)}"
            _link_obj(cap, col)
            cap.parent = root
            _set_smooth(cap)
            cap.data.materials.append(mat_jade)

    # 3. Living 3D Sculpted Miniature Canyon Relief on the Scroll!
    mini_mtn_mat   = mats_dict.get("mini_mountain") or mats_dict.get("mountain")
    mini_river_mat = mats_dict.get("mini_river") or mats_dict.get("river")
    mini_wood_mat  = _simple_bsdf("Mat_MiniWood", (0.16, 0.07, 0.03, 1.0), rough=0.82)
    mini_plum_mat  = _simple_bsdf("Mat_MiniPlum", (0.90, 0.05, 0.08, 1.0), rough=0.50)
    mini_gold_mat  = _simple_bsdf("Mat_MiniGold", (0.98, 0.64, 0.04, 1.0), rough=0.42)
    mini_pink_mat  = _simple_bsdf("Mat_MiniPink", (0.94, 0.22, 0.44, 1.0), rough=0.50)
    mini_arch_mat  = _simple_bsdf("Mat_MiniArch", (0.14, 0.48, 0.48, 1.0), rough=0.55)
    mini_red_mat   = _simple_bsdf("Mat_MiniPagodaRed", (0.84, 0.07, 0.06, 1.0), rough=0.38)
    mini_roof_mat  = _simple_bsdf("Mat_MiniRoof", (0.09, 0.14, 0.19, 1.0), rough=0.42)
    mini_sail_mat  = _simple_bsdf("Mat_MiniSail", (0.96, 0.90, 0.74, 1.0), rough=0.55)
    mini_sun_mat   = _build_emissive_mat("Mat_MiniSun", (1.0, 0.56, 0.12, 1.0), 4.2)
    mini_lan_mat   = _build_emissive_mat("Mat_MiniLan", (1.0, 0.72, 0.20, 1.0), 3.2)

    # Winding blue miniature river ribbon
    bm_mr = bmesh.new()
    mrm = bpy.data.meshes.new("MiniRiverMesh")
    mro = bpy.data.objects.new("MiniRiver", mrm)
    _link_obj(mro, col)
    mro.parent = root
    r_pts = []
    for i in range(44):
        u = i / 43.0
        px = -1.64 + u * 3.28
        py = 0.25 * math.sin(u * math.pi * 2.3) - 0.12
        w = 0.18 + 0.045 * math.sin(u * math.pi)
        r_pts.append((bm_mr.verts.new((px, py - w, 0.036)), bm_mr.verts.new((px, py + w, 0.036))))
    for i in range(43):
        bm_mr.faces.new((r_pts[i][0], r_pts[i + 1][0], r_pts[i + 1][1], r_pts[i][1]))
    bm_mr.to_mesh(mrm)
    bm_mr.free()
    _set_smooth(mro)
    if mini_river_mat:
        mro.data.materials.append(mini_river_mat)

    # 10 Sculpted 3D Qinglv/Sapphire Miniature Mountain Clusters
    rng_m = random.Random(5566)
    mini_peak_coords = [
        (-1.32,  0.48, 0.34, 0.36), (-0.80,  0.58, 0.44, 0.40),
        (-0.22,  0.54, 0.38, 0.38), ( 0.38,  0.60, 0.46, 0.42),
        ( 0.96,  0.50, 0.38, 0.36), ( 1.38,  0.42, 0.30, 0.32),
        (-1.24, -0.54, 0.22, 0.30), (-0.48, -0.58, 0.26, 0.32),
        ( 0.28, -0.54, 0.24, 0.30), ( 1.05, -0.52, 0.22, 0.28),
    ]
    for pi, (px, py, ph, pr) in enumerate(mini_peak_coords):
        pm = _create_mountain_spire_mesh(f"MiniPeakM_{pi}", ph * 14.0, pr * 14.0, seed=910 + pi * 13, sub_peaks=3)
        po = bpy.data.objects.new(f"MiniPeak_{pi}", pm)
        po.location = (px, py, 0.032)
        po.scale = (1.0 / 14.0, 1.0 / 14.0, 1.0 / 14.0)
        _link_obj(po, col)
        po.parent = root
        if mini_mtn_mat:
            po.data.materials.append(mini_mtn_mat)

    # Miniature Stone Arch + 2 Miniature Crimson Pagodas + 2 Miniature Sailboats on the Scroll!
    bpy.ops.mesh.primitive_torus_add(
        major_segments=24, minor_segments=8, major_radius=0.22, minor_radius=0.038,
        location=(-0.06, -0.09, 0.040)
    )
    ma = bpy.context.active_object
    ma.rotation_euler = (math.pi * 0.5, 0.0, 0.14)
    ma.scale = (1.0, 0.82, 0.92)
    ma.name = "MiniArch"
    _link_obj(ma, col)
    ma.parent = root
    _set_smooth(ma)
    ma.data.materials.append(mini_arch_mat)

    mini_pag_proto = _build_pagoda_3tier_prototype("MiniPagodaProto", mini_red_mat, mini_roof_mat, mini_arch_mat, mini_lan_mat)
    for mp_i, (mpx, mpy, mps) in enumerate([(-0.92, 0.24, 0.015), (0.64, -0.28, 0.013)]):
        mpo = bpy.data.objects.new(f"MiniPagoda_{mp_i}", mini_pag_proto)
        mpo.location = (mpx, mpy, 0.032)
        mpo.scale = (mps, mps, mps)
        _link_obj(mpo, col)
        mpo.parent = root

    mini_boat_proto = _build_sailboat_prototype(mini_wood_mat, mini_sail_mat, mini_lan_mat)
    for mb_i, (mbx, mby, mbr) in enumerate([(-0.56, 0.05, 1.25), (0.42, -0.24, 1.65)]):
        mbo = bpy.data.objects.new(f"MiniSailboat_{mb_i}", mini_boat_proto)
        mbo.location = (mbx, mby, 0.036)
        mbo.scale = (0.022, 0.022, 0.022)
        mbo.rotation_euler = (0.0, 0.0, mbr)
        _link_obj(mbo, col)
        mbo.parent = root

    # Blazing Miniature Crimson-Gold Sun hovering above the scroll horizon
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.145, location=(1.18, 0.65, 0.24))
    msun = bpy.context.active_object
    msun.scale = (1.0, 0.36, 1.0)
    msun.name = "MiniPaintedSun"
    _link_obj(msun, col)
    msun.parent = root
    _set_smooth(msun)
    msun.data.materials.append(mini_sun_mat)

    # 38 Sculpted Miniature Trees
    mt_plum = _build_blossom_tree_prototype("MiniTreeP_Plum", mini_wood_mat, mini_plum_mat, seed=71)
    mt_gold = _build_blossom_tree_prototype("MiniTreeP_Gold", mini_wood_mat, mini_gold_mat, seed=72)
    mt_pink = _build_blossom_tree_prototype("MiniTreeP_Pink", mini_wood_mat, mini_pink_mat, seed=73)
    mt_protos = [mt_plum, mt_gold, mt_pink]
    for ti in range(38):
        u = rng_m.uniform(0.07, 0.93)
        px = -1.64 + u * 3.28
        py_r = 0.25 * math.sin(u * math.pi * 2.3) - 0.12
        py = py_r + rng_m.choice((-1, 1)) * rng_m.uniform(0.21, 0.44)
        tb = bpy.data.objects.new(f"MiniRealTree_{ti:02d}", mt_protos[ti % 3])
        sc = rng_m.uniform(0.022, 0.038)
        tb.location = (px, py, 0.032)
        tb.scale = (sc, sc, sc * 1.18)
        tb.rotation_euler = (0.0, 0.0, rng_m.uniform(0.0, math.tau))
        _link_obj(tb, col)
        tb.parent = root

    # 110 Delicate Rising Golden Embers lifting off the scroll
    bm_sp = bmesh.new()
    spm = bpy.data.meshes.new("ScrollSparklesMesh")
    spo = bpy.data.objects.new("ScrollSparkles", spm)
    _link_obj(spo, col)
    spo.parent = root
    for _ in range(110):
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=rng_m.uniform(0.005, 0.012))
        pt = Vector((rng_m.uniform(-1.72, 1.72), rng_m.uniform(-0.88, 0.88), rng_m.uniform(0.08, 0.90)))
        for v in res["verts"]:
            v.co += pt
    bm_sp.to_mesh(spm)
    bm_sp.free()
    spo.visible_shadow = False
    spo.data.materials.append(_build_emissive_mat("Mat_ScrollSparkle", (1.0, 0.80, 0.34, 1.0), 3.8))
    spo.location = (0.0, 0.0, -0.04)
    spo.keyframe_insert(data_path="location", frame=f_sun_cut)
    spo.location = (0.12, 0.05, 0.36)
    spo.keyframe_insert(data_path="location", frame=total_frames)

    # 4. Artist Studio Props: Inkstone, Liquid Ink Pool, 3 Pigment Dishes, Brush Rest & 2 Brushes
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.66, 0.50, 0.055))
    inks = bpy.context.active_object
    inks.scale = (0.56, 0.78, 0.11)
    inks.rotation_euler = (0.0, 0.0, -0.14)
    inks.name = "DeskInkstone"
    _link_obj(inks, col)
    inks.parent = root
    inks.modifiers.new("Bevel", "BEVEL").width = 0.02
    inks.data.materials.append(mat_inkst)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.02, location=(2.66, 0.56, 0.112))
    inkp = bpy.context.active_object
    inkp.name = "DeskInkPool"
    _link_obj(inkp, col)
    inkp.parent = root
    _set_smooth(inkp)
    inkp.data.materials.append(mat_inkliq)

    for di, (dx, dy, pmat) in enumerate([
        (2.60, -0.24, mat_pig_teal),
        (3.04, -0.52, mat_pig_red),
        (2.58, -0.82, mat_pig_gold),
    ]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.195, depth=0.068, location=(dx, dy, 0.034))
        dish = bpy.context.active_object
        dish.name = f"PigmentDish_{di}"
        _link_obj(dish, col)
        dish.parent = root
        _set_smooth(dish)
        dish.data.materials.append(mat_porc)

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.155, depth=0.022, location=(dx, dy, 0.064))
        pig = bpy.context.active_object
        pig.name = f"PigmentFill_{di}"
        _link_obj(pig, col)
        pig.parent = root
        _set_smooth(pig)
        pig.data.materials.append(pmat)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.72, -0.62, 0.035))
    brest = bpy.context.active_object
    brest.scale = (0.58, 0.10, 0.07)
    brest.rotation_euler = (0.0, 0.0, 0.12)
    brest.name = "DeskBrushRest"
    _link_obj(brest, col)
    brest.parent = root
    brest.modifiers.new("Bevel", "BEVEL").width = 0.015
    brest.data.materials.append(mat_rest)

    for bi, (bx, by, rot_z, tip_mat) in enumerate([
        (-2.56, -0.26, 0.24, mat_pig_teal),
        (-2.90, -0.06, 0.07, mat_pig_red),
    ]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.036, depth=1.48, location=(bx, by, 0.052))
        handle = bpy.context.active_object
        handle.rotation_euler = (math.pi * 0.5, 0.0, rot_z)
        handle.name = f"BrushHandle_{bi}"
        _link_obj(handle, col)
        handle.parent = root
        _set_smooth(handle)
        handle.data.materials.append(mat_bamboo)

        bpy.ops.mesh.primitive_cone_add(
            vertices=14, radius1=0.046, radius2=0.004, depth=0.33,
            location=(bx - math.sin(rot_z) * 0.88, by + math.cos(rot_z) * 0.88, 0.052)
        )
        tip = bpy.context.active_object
        tip.rotation_euler = (-math.pi * 0.5, 0.0, rot_z)
        tip.name = f"BrushTip_{bi}"
        _link_obj(tip, col)
        tip.parent = root
        _set_smooth(tip)
        tip.data.materials.append(tip_mat)

    # Warm Raking Studio Key + Glare-Free Cool Rim DISK Softboxes
    dl1 = bpy.data.lights.new("DeskKeyLight", type="AREA")
    dl1.shape = "DISK"
    dl1.energy = 145.0
    dl1.color = (1.0, 0.80, 0.54)
    dl1.size = 3.2
    dlo1 = bpy.data.objects.new("DeskKeyLight", dl1)
    dlo1.location = (ox + 2.4, oy - 1.4, oz + 3.2)
    dlo1.rotation_euler = (math.radians(24), math.radians(34), 0.0)
    _link_obj(dlo1, col)

    dl2 = bpy.data.lights.new("DeskRimLight", type="AREA")
    dl2.shape = "DISK"
    dl2.energy = 66.0
    dl2.color = (0.36, 0.72, 1.0)
    dl2.size = 4.2
    dlo2 = bpy.data.objects.new("DeskRimLight", dl2)
    dlo2.location = (ox - 2.8, oy + 2.2, oz + 3.0)
    dlo2.rotation_euler = (math.radians(-30), math.radians(-34), 0.0)
    dlo2.visible_glossy = False
    _link_obj(dlo2, col)


# ---------------------------------------------------------------------------
# 14. Layered Ink-Mist & Sunset-Cloud World Sky + Directional Canyon Lighting
# ---------------------------------------------------------------------------
def _setup_world_and_lights(scene, col, f_splash, f_climax, f_sun_cut, total_frames):
    """
    Rich layered painterly sky (ZERO blank empty patches!):
      - Before bursts (F1..F31): soft Xuan-paper misty horizon + painted pale/mid ink-wash cloud bands
      - Awakening & Climax (F32..F348): glowing golden-crimson & azure-teal sunset cloud bands!
      - Desk Finale (F349..F450, CONSTANT cut on F348): dark cozy warm walnut studio!
    """
    world = bpy.data.worlds.new("EpicWinterWorldV4")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Animated global sky color awakening & studio switch
    v_col = nt.nodes.new("ShaderNodeValue")
    _key_val(v_col.outputs[0], [
        (1, 0.0),
        (max(1, f_splash - 1), 0.0),
        (f_splash + 30, 0.35),
        (127, 0.58),
        (184, 0.78),
        (max(1, f_climax - 2), 0.88),
        (f_climax + 18, 1.0),
        (f_sun_cut - 1, 1.0),
        (f_sun_cut, 1.0),
    ])
    v_desk = nt.nodes.new("ShaderNodeValue")
    _key_val(v_desk.outputs[0], [
        (1, 0.0),
        (f_sun_cut - 1, 0.0),
        (f_sun_cut, 1.0),
        (total_frames, 1.0),
    ])
    v_time = nt.nodes.new("ShaderNodeValue")
    _key_val(v_time.outputs[0], [
        (1, 0.0),
        (f_sun_cut, 3.2),
        (total_frames, 3.2),
    ])
    _set_constant_at_frame(nt, f_sun_cut - 1)

    # Horizontally stretched painterly cloud streaks across the sky dome!
    mp_sky = nt.nodes.new("ShaderNodeMapping")
    mp_sky.inputs["Scale"].default_value = (1.6, 1.6, 7.5)
    nt.links.new(tc.outputs["Generated"], mp_sky.inputs["Vector"])

    nz_cloud1 = nt.nodes.new("ShaderNodeTexNoise")
    nz_cloud1.noise_dimensions = "4D"
    nz_cloud1.inputs["Scale"].default_value = 3.2
    nz_cloud1.inputs["Detail"].default_value = 8.0
    nz_cloud1.inputs["Roughness"].default_value = 0.62
    nz_cloud1.inputs["Distortion"].default_value = 0.75
    nt.links.new(mp_sky.outputs["Vector"], nz_cloud1.inputs["Vector"])
    nt.links.new(v_time.outputs[0], nz_cloud1.inputs["W"])

    nz_cloud2 = nt.nodes.new("ShaderNodeTexNoise")
    nz_cloud2.inputs["Scale"].default_value = 7.5
    nz_cloud2.inputs["Detail"].default_value = 6.0
    nz_cloud2.inputs["Roughness"].default_value = 0.58
    nt.links.new(mp_sky.outputs["Vector"], nz_cloud2.inputs["Vector"])

    # Cloud band mask strongest from horizon up through mid/high sky (Z in 0.01..0.75)
    z_band_lo, _ = _map_r(nt, sep.outputs["Z"], -0.02, 0.06, 0.35, 1.0, clamp=True)
    z_band_hi, _ = _map_r(nt, sep.outputs["Z"], 0.45, 0.92, 1.0, 0.35, clamp=True)
    z_cloud_env, _ = _math_op(nt, "MULTIPLY", z_band_lo, z_band_hi, clamp=True)

    c_mix, _ = _math_op(nt, "ADD",
                        _math_op(nt, "MULTIPLY", nz_cloud1.outputs["Fac"], 0.68)[0],
                        _math_op(nt, "MULTIPLY", nz_cloud2.outputs["Fac"], 0.32)[0])
    cloud_fac_raw, _ = _map_r(nt, c_mix, 0.34, 0.72, 0.0, 1.0, clamp=True)
    cloud_fac, _ = _math_op(nt, "MULTIPLY", cloud_fac_raw, z_cloud_env, clamp=True)

    # 1) Ink-Wash Sky (F1..F31): Soft Xuan-paper misty horizon + painted pale/mid sumi-ink cloud bands!
    ink_r = nt.nodes.new("ShaderNodeValToRGB")
    ink_r.color_ramp.elements[0].position = 0.0
    ink_r.color_ramp.elements[0].color = (0.86, 0.84, 0.78, 1.0)   # Warm misty Xuan horizon
    ink_r.color_ramp.elements[1].position = 0.58
    ink_r.color_ramp.elements[1].color = (0.48, 0.53, 0.59, 1.0)   # Soft blue-grey ink wash zenith
    ie1 = ink_r.color_ramp.elements.new(0.18)
    ie1.color = (0.72, 0.74, 0.75, 1.0)                            # Mid-mist wash
    nt.links.new(sep.outputs["Z"], ink_r.inputs["Fac"])

    ink_cloud_col, _ = _mix_color(nt, sep.outputs["Z"], (0.64, 0.66, 0.68, 1.0), (0.30, 0.34, 0.39, 1.0))
    ink_sky, _ = _mix_color(nt, cloud_fac, ink_r.outputs["Color"], ink_cloud_col)

    # 2) Climax Sunset-Aurora Ink Sky (golden-crimson horizon + peacock azure + painted sunset clouds!)
    twi_r = nt.nodes.new("ShaderNodeValToRGB")
    twi_r.color_ramp.elements[0].position = 0.0
    twi_r.color_ramp.elements[0].color = (0.95, 0.44, 0.16, 1.0)   # Glowing amber-crimson horizon
    twi_r.color_ramp.elements[1].position = 0.56
    twi_r.color_ramp.elements[1].color = (0.020, 0.075, 0.22, 1.0) # Deep ultramarine twilight zenith
    e1 = twi_r.color_ramp.elements.new(0.11)
    e1.color = (0.88, 0.34, 0.24, 1.0)                             # Cinnabar sunset glow band
    e2 = twi_r.color_ramp.elements.new(0.24)
    e2.color = (0.09, 0.38, 0.56, 1.0)                             # Azurite-teal transition
    nt.links.new(sep.outputs["Z"], twi_r.inputs["Fac"])

    # Luminous golden-crimson & rose sunset cloud wisps layered over twilight sky!
    sunset_cloud_col, _ = _mix_color(nt, sep.outputs["Z"], (1.0, 0.64, 0.24, 1.0), (0.78, 0.24, 0.32, 1.0))
    color_sky, _ = _mix_color(nt, cloud_fac, twi_r.outputs["Color"], sunset_cloud_col)

    canyon_sky, _ = _mix_color(nt, v_col.outputs[0], ink_sky, color_sky)
    final_sky, _ = _mix_color(nt, v_desk.outputs[0], canyon_sky, (0.016, 0.013, 0.012, 1.0))

    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(final_sky, bg.inputs["Color"])
    str_c, _ = _map_r(nt, v_desk.outputs[0], 0.0, 1.0, 1.08, 0.24, clamp=True)
    nt.links.new(str_c, bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Raking directional winter sunlight
    sun = bpy.data.lights.new("CanyonSun", type="SUN")
    sun.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("CanyonSun", sun)
    sun_o.rotation_euler = (math.radians(68), math.radians(-14), math.radians(-24))
    _link_obj(sun_o, col)
    for f, e, rgb in [
        (1, 3.0, (0.98, 0.96, 0.92)),
        (f_splash, 3.8, (1.0, 0.88, 0.66)),
        (f_climax, 4.7, (1.0, 0.78, 0.46)),
        (f_sun_cut - 1, 5.0, (1.0, 0.80, 0.48)),
        (f_sun_cut, 0.05, (1.0, 0.85, 0.65)),
    ]:
        sun.energy = e
        sun.color = rgb
        sun.keyframe_insert(data_path="energy", frame=f)
        sun.keyframe_insert(data_path="color", frame=f)
    _set_constant_at_frame(sun, f_sun_cut - 1)

    # Cool azure sky rim light
    rim = bpy.data.lights.new("CanyonRim", type="SUN")
    rim.energy = 1.15
    rim.color = (0.34, 0.72, 1.0)
    rim_o = bpy.data.objects.new("CanyonRim", rim)
    rim_o.rotation_euler = (math.radians(52), math.radians(22), math.radians(150))
    _link_obj(rim_o, col)
    rim.keyframe_insert(data_path="energy", frame=f_sun_cut - 1)
    rim.energy = 0.05
    rim.keyframe_insert(data_path="energy", frame=f_sun_cut)
    _set_constant_at_frame(rim, f_sun_cut - 1)


# ---------------------------------------------------------------------------
# 15. 9-Shot Multi-Camera Hard-Cut Choreography (Synced to beats_v3.json!)
# ---------------------------------------------------------------------------
def _smoothstep(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def _build_multishot_camera(scene, col, sun_pos, beats_data, bursts):
    """
    9-Shot Multi-Camera Hard-Cut Cinematography synced 100% to beats_v3.json:
      - Shot 1  (F1..31):    High-altitude sweeping Panoramic Vista (z=48->40.5m, 14.5-15.5mm)
      - Shot 2  (F32..62):   Low river-skimming FPV through F32 gold/ink splash wave (17-18mm)
      - Shot 3  (F63..94):   Sweeping Orbit Panorama around Crimson Pagoda 1 & maples/plums (16-17.5mm)
      - Shot 4  (F95..126):  Dynamic Lateral Tracking Shot alongside flapping Crane Flock + Waterfall 1 (16.5-18mm)
      - Shot 5  (F127..151): High-speed Banking FPV blasting dead-center through Stone Arch & Vermilion Bridge (16.8-18.2mm)
      - Shot 6a (F152..183): Sweeping Low-to-High Crane Reveal from Sailboats, Bamboo & Ginkgo (16->14.8mm)
      - Shot 6b (F184..214): Grand Full-Valley Panorama showcasing multi-colored canyon tapestry (14.5-15.5mm)
      - Shot 7  (F215..278): Exhilarating Climax Dive + F241 Punch + Banked Soaring Pull-Up (16.5-18mm)
      - Shot 8  (F279..348): Heroic Climb toward Blazing Winter Sun (>=25m outside orb, 17-20.5mm)
      - Shot 9  (F349..450): Artist's Walnut Desk 3D Scroll Finale pull-out (27.5-30mm)

    CONSTANT interpolation set on F31, F62, F94, F126, F151, F183, F214, F278, F348
    for BOTH cam_obj (location, rotation_euler) AND cam_data (lens) via Blender 5.2 layered actions!
    """
    total_frames = int(beats_data.get("total_frames", 450))
    f_s2   = _ev_frame(beats_data, "burst0_splash", 32)       # 32
    f_s3   = _ev_frame(beats_data, "burst1_plum_L", 63)       # 63
    f_s4   = _ev_frame(beats_data, "burst2_peak_R", 95)       # 95
    f_s5   = _ev_frame(beats_data, "burst3_arch", 127)        # 127
    f_s6a  = _ev_frame(beats_data, "burst4_ginkgo_L", 152)    # 152
    f_s6b  = _ev_frame(beats_data, "burst5_pink_R", 184)      # 184
    f_s7   = _ev_frame(beats_data, "burst6_twin_peaks", 215)  # 215
    f_clmx = _ev_frame(beats_data, "burst7_climax_all", 241)  # 241 (energetic punch inside Shot 7)
    f_s8   = _ev_frame(beats_data, "burst8_sun_ridge", 279)   # 279
    f_s9   = _ev_frame(beats_data, "sun_to_desk_cut", 349)    # 349

    shot_starts = {1, f_s2, f_s3, f_s4, f_s5, f_s6a, f_s6b, f_s7, f_s8, f_s9}
    cut_before_frames = sorted({f - 1 for f in shot_starts if f > 1})
    burst_frames = [int(b[1]) for b in bursts]

    cam_data = bpy.data.cameras.new("MultiShotFPVCam")
    cam_data.lens = 16.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 1200.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("MultiShotFPVCam", cam_data)
    cam_obj.rotation_mode = "XYZ"
    _link_obj(cam_obj, col)
    scene.camera = cam_obj

    def look_at_euler_with_roll(eye, target, roll_rad=0.0):
        direction = (target - eye).normalized()
        rot_quat = direction.to_track_quat("-Z", "Y")
        mat = rot_quat.to_matrix().to_4x4()
        roll_mat = Matrix.Rotation(roll_rad, 4, "Z")
        return (mat @ roll_mat).to_euler("XYZ")

    prev_eul = None

    for f in range(1, total_frames + 1):
        # ------------------------------------------------------------------
        # SHOT 1 (F1..31): High-Altitude Sweeping Panoramic Vista (z >= 40m!)
        # ------------------------------------------------------------------
        if f < f_s2:
            u = (f - 1) / max(1.0, float(f_s2 - 2))
            ue = 0.65 * u + 0.35 * _smoothstep(u)
            y_cam = -10.0 + ue * 13.0
            x_cam = river_x(Y_SPLASH) - 10.5 + ue * 11.5
            z_cam = 47.5 - ue * 6.8   # Strictly 47.5m -> 40.7m (>= 40m!)
            eye = Vector((x_cam, y_cam, z_cam))
            # Sweeping down-valley vista showing plunging droplet + vast canyon + 3 receding mountain layers + clouds!
            tgt = Vector((river_x(70.0) - 2.0 + ue * 4.0, 68.0 + ue * 12.0, 17.5 - ue * 4.5))
            roll = math.radians(-3.5 + 7.0 * ue)
            lens = 14.5 + 1.0 * ue

        # ------------------------------------------------------------------
        # SHOT 2 (F32..62): Hard Cut -> Low-Altitude River-Skimming Splash FPV!
        # ------------------------------------------------------------------
        elif f < f_s3:
            u = (f - f_s2) / max(1.0, float(f_s3 - 1 - f_s2))
            y_cam = 8.5 + u * 40.5    # Rips from y=8.5 through Y_SPLASH=22 to y=49!
            z_cam = 1.65 + 0.65 * math.sin(u * math.pi * 1.4) + 0.35 * u
            lat = -0.8 * math.sin(u * math.pi * 1.5)
            eye = Vector((river_x(y_cam) + lat, y_cam, z_cam))
            y_look = y_cam + 15.5
            tgt = Vector((river_x(y_look), y_look, z_cam + 1.55))
            curv = river_d2x_dy2(y_cam)
            roll = max(math.radians(-20.0), min(math.radians(20.0), -curv * 12.0))
            lens = 17.5 + 0.5 * math.sin(u * math.pi)

        # ------------------------------------------------------------------
        # SHOT 3 (F63..94): Hard Cut -> Sweeping Orbit Panorama Around Crimson Pagoda 1!
        # ------------------------------------------------------------------
        elif f < f_s4:
            u = (f - f_s3) / max(1.0, float(f_s4 - 1 - f_s3))
            ue = 0.55 * u + 0.45 * _smoothstep(u)
            pag_center = Vector((river_x(Y_PAGODA1) - 12.2, Y_PAGODA1, 11.8))
            # Sweeps 78° smoothly across open river air facing Pagoda 1!
            ang = math.radians(-58.0 + 78.0 * ue)
            rad = 23.5 + 2.5 * math.sin(ue * math.pi)
            eye = Vector((
                pag_center.x + math.cos(ang) * rad,
                pag_center.y + math.sin(ang) * rad,
                11.8 + 5.8 * ue,
            ))
            tgt = pag_center + Vector((0.0, 0.5 * ue, 1.2 + 0.8 * ue))
            roll = math.radians(-5.0 * math.sin(ue * math.pi))
            lens = 16.0 + 1.4 * ue

        # ------------------------------------------------------------------
        # SHOT 4 (F95..126): Hard Cut -> Lateral Tracking Shot (Crane Flock + Waterfall 1!)
        # ------------------------------------------------------------------
        elif f < f_s5:
            u = (f - f_s4) / max(1.0, float(f_s5 - 1 - f_s4))
            y_cam = 82.0 + u * 31.0   # At F110 (u=0.484): y=97.0 tracking beside cranes & Waterfall 1!
            x_cam = river_x(y_cam) - 8.2 + 1.8 * math.sin(u * math.pi)
            z_cam = 10.6 + 3.4 * u + 0.55 * math.sin(u * math.pi * 2.0)
            eye = Vector((x_cam, y_cam, z_cam))
            # Aim diagonally across canyon through flapping Crane Flock onto roaring Waterfall 1 & Pavilion 3!
            y_tgt = y_cam + 5.5
            tgt = Vector((river_x(y_tgt) + 11.2, y_tgt, 11.4 + 0.9 * u))
            roll = math.radians(6.5 * math.sin(u * math.pi))
            lens = 16.6 + 1.2 * u

        # ------------------------------------------------------------------
        # SHOT 5 (F127..151): Hard Cut -> High-Speed Banking FPV Double-Bridge Run!
        # ------------------------------------------------------------------
        elif f < f_s6a:
            u = (f - f_s5) / max(1.0, float(f_s6a - 1 - f_s5))
            y_cam = 117.5 + u * 39.5  # F130: y=122.4 aiming dead-center through Stone Arch (135) & Vermilion (148)!
            arch_damp = max(
                math.exp(-((y_cam - Y_ARCH) / 8.5) ** 2),
                math.exp(-((y_cam - Y_VERMILION) / 7.5) ** 2),
            )
            z_cam = 2.05 - 0.35 * arch_damp + 0.35 * math.sin(u * math.pi * 2.0)
            lat = 0.85 * math.sin(u * math.pi * 2.0) * (1.0 - 0.92 * arch_damp)
            eye = Vector((river_x(y_cam) + lat, y_cam, z_cam))
            y_look = y_cam + 15.0
            tgt = Vector((river_x(y_look), y_look, 3.65))
            # Exhilarating ±22° bank on approach & exit, leveling cleanly through arches!
            roll = math.radians(22.0) * math.sin(u * math.pi * 2.2) * (1.0 - 0.72 * arch_damp)
            lens = 16.8 + 1.4 * u

        # ------------------------------------------------------------------
        # SHOT 6a (F152..183): Hard Cut -> Sweeping Low-to-High Crane Reveal (Sailboats & Ginkgo!)
        # ------------------------------------------------------------------
        elif f < f_s6b:
            u = (f - f_s6a) / max(1.0, float(f_s6b - 1 - f_s6a))
            ue = 0.50 * u + 0.50 * _smoothstep(u)
            y_cam = 152.5 + ue * 25.0
            x_cam = river_x(y_cam) + 3.2 + ue * 6.5
            z_cam = 3.4 + (ue ** 1.35) * 19.5   # Sweeps smoothly from 3.4m water-skimming up to 22.9m crane!
            eye = Vector((x_cam, y_cam, z_cam))
            tgt = Vector((river_x(176.0) - 7.5 + ue * 6.0, 175.0 + ue * 26.0, 5.2 + ue * 5.0))
            roll = math.radians(-6.0 * math.sin(ue * math.pi))
            lens = 16.0 - 1.2 * ue

        # ------------------------------------------------------------------
        # SHOT 6b (F184..214): Hard Cut -> Grand Full-Valley Panorama (Gate 1 F200!)
        # ------------------------------------------------------------------
        elif f < f_s7:
            u = (f - f_s6b) / max(1.0, float(f_s7 - 1 - f_s6b))
            ue = 0.60 * u + 0.40 * _smoothstep(u)
            y_cam = 165.0 + ue * 31.0           # At F200: y ≈ 181.5m looking down grand multi-color S-curve valley!
            x_cam = river_x(y_cam) + 17.5 - ue * 7.5
            z_cam = 35.5 - ue * 6.5             # Grand 35.5m -> 29.0m high vista!
            eye = Vector((x_cam, y_cam, z_cam))
            # Frames Pagoda 4, Sailboats, Pink/Maple banks, Waterfall 2, Twin Peaks, Cranes, Far Ranges & Clouds!
            tgt = Vector((river_x(235.0) - 2.0 + ue * 4.0, 232.0 + ue * 24.0, 12.0 + ue * 2.5))
            roll = math.radians(4.0 - 7.0 * ue)
            lens = 14.5 + 1.0 * ue

        # ------------------------------------------------------------------
        # SHOT 7 (F215..278): Hard Cut -> Climax Dive + F241 Punch + Banked Soaring Pull-Up (F255!)
        # ------------------------------------------------------------------
        elif f < f_s8:
            u_all = (f - f_s7) / max(1.0, float(f_s8 - 1 - f_s7))
            if f < f_clmx:
                # Exhilarating dive from z=16.5m down to z=4.5m sweeping through Twin Peaks!
                ud = (f - f_s7) / max(1.0, float(f_clmx - f_s7))
                ud_e = 0.5 * ud + 0.5 * _smoothstep(ud)
                y_cam = 206.0 + ud * 42.0
                z_cam = 16.5 - 12.0 * ud_e
                lat = -2.2 * math.sin(ud * math.pi)
                roll = math.radians(-24.0) * math.sin(ud * math.pi)
                y_look = y_cam + 22.0
                z_look = max(5.5, z_cam + 2.0)
            else:
                # F241..278: Blazing 8-color Climax Pull-Up & Sweeping Bank! (F255 right in sweet spot!)
                up = (f - f_clmx) / max(1.0, float(f_s8 - 1 - f_clmx))
                up_e = 0.45 * up + 0.55 * _smoothstep(up)
                y_cam = 248.0 + up * 44.0
                z_cam = 4.5 + 15.5 * (up_e ** 1.15)
                lat = 2.6 * math.sin(up * math.pi)
                roll = math.radians(18.0) * math.sin(up * math.pi)
                y_look = y_cam + 28.0
                z_look = z_cam + 4.8 + 4.5 * up_e
            eye = Vector((river_x(y_cam) + lat, y_cam, z_cam))
            tgt = Vector((river_x(y_look), y_look, z_look))
            lens = 16.5 + 1.5 * u_all

        # ------------------------------------------------------------------
        # SHOT 8 (F279..348): Hard Cut -> Heroic Climb Toward Blazing Winter Sun!
        # ------------------------------------------------------------------
        elif f < f_s9:
            u = (f - f_s8) / max(1.0, float(f_s9 - 1 - f_s8))
            ue = 0.45 * u + 0.55 * _smoothstep(u)
            y_cam = 282.0 + ue * 31.0   # Stops cleanly at y=313.0m -> 35.0m from sun center (>=26m outside orb!)
            x_cam = river_x(y_cam) * (1.0 - ue) + sun_pos.x * ue
            z_cam = 13.0 + ue * 11.5    # Climbs smoothly 13.0m -> 24.5m
            eye = Vector((x_cam, y_cam, z_cam))
            tgt_start = Vector((river_x(316.0), 316.0, 21.5))
            tgt = tgt_start.lerp(sun_pos, 0.35 + 0.65 * ue)
            roll = math.radians(10.0) * math.sin(u * math.pi)
            lens = 17.0 + 3.5 * ue

        # ------------------------------------------------------------------
        # SHOT 9 (F349..450): Hard Cut -> Artist's Walnut Desk 3D Scroll Finale!
        # ------------------------------------------------------------------
        else:
            ud = (f - f_s9) / max(1.0, float(total_frames - f_s9))
            ue = 1.0 - ((1.0 - ud) ** 2.15)
            p0 = DESK_ORIGIN + Vector((0.88,  0.38, 0.72))
            p1 = DESK_ORIGIN + Vector((0.12, -4.55, 3.45))
            t0 = DESK_ORIGIN + Vector((0.28,  0.14, 0.06))
            t1 = DESK_ORIGIN + Vector((0.06, -0.04, 0.06))
            eye = p0.lerp(p1, ue)
            eye.x += 0.22 * math.sin(ud * math.pi)
            tgt = t0.lerp(t1, ue)
            roll = 0.0
            lens = 27.5 + 2.5 * ue

        # Energetic Drum-Hit Impact Jolt + FOV Zoom-Punch on Canyon Burst Beats (Shots 2..8)
        if f_s2 <= f < f_s9:
            for bf in burst_frames:
                dt = f - bf
                if 0 <= dt <= 9:
                    decay = math.exp(-dt * 0.42)
                    amp = (0.34 if bf == f_clmx else 0.20) * decay
                    eye.x += math.sin(dt * 4.7) * amp
                    eye.y += math.cos(dt * 3.9) * amp * 0.40
                    eye.z += math.cos(dt * 5.3) * amp * 0.70
                    roll  += math.sin(dt * 5.9) * math.radians(2.8 if bf == f_clmx else 1.8) * decay
                    punch = math.sin(min(1.0, (dt + 0.5) / 2.2) * math.pi * 0.5) * math.exp(-dt * 0.36)
                    lens -= (2.4 if bf == f_clmx else 1.7) * punch
            lens = max(13.5, lens)

        eul = look_at_euler_with_roll(eye, tgt, roll)
        # Prevent ±2pi Euler angle wrap smears WITHIN a continuous shot!
        if prev_eul is not None and f not in shot_starts:
            eul.make_compatible(prev_eul)
        prev_eul = eul.copy()

        cam_obj.location = eye
        cam_obj.rotation_euler = eul
        cam_data.lens = lens
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        cam_data.keyframe_insert(data_path="lens", frame=f)

    # CRITICAL HARD-CUT MOTION-BLUR RULE:
    # Set CONSTANT interpolation on the frame immediately BEFORE every hard cut
    # (F31, F62, F94, F126, F151, F183, F214, F278, F348) on BOTH cam_obj & cam_data!
    for cf in cut_before_frames:
        _set_constant_at_frame(cam_obj, cf)
        _set_constant_at_frame(cam_data, cf)

    print(f"[world_fpv_module] Configured 9-shot multi-camera with CONSTANT cuts on frames: {cut_before_frames}")
    return cam_obj


# ---------------------------------------------------------------------------
# Master Public Entrypoint
# ---------------------------------------------------------------------------
def build_entire_world_and_camera(scene, mats_dict, ctrl_group, beats_data):
    """
    Build the complete V4 scenic 3D ink-wash & mineral-pigment canyon world:
      - Winding frozen river + snowbanks
      - 40 Near/Mid/Sun-Ridge mountains + 30 Far Mist Mountain silhouettes (3 receding rings)
      - 22 Drifting 3D Ink-Cloud bands + 18 High-Altitude Soaring Birds
      - 5 Chinese Pavilions/Pagodas, 2 Cliffside Waterfalls, Stone Arch + Vermilion Arched Bridge
      - 24 Animated White Cranes, 4 Traditional Sailed Boats, 8 River Mist Ribbons, 5 Lantern Strings
      - 165+ Trees/Flora across 6 species (Plum, Ginkgo, Pink, Red Maple, Bamboo, Cliffside Twisted Pines)
      - Hero Ink Droplet + 9 Explosive Splatters + 3,600 Snowflakes + Unclipped Sun & 4D Veil
      - Zone B Artist's Walnut Desk 3D Scroll Finale
      - 9-Shot Hard-Cut Multi-Camera synced to beats_v3.json
    """
    total_frames = int(beats_data.get("total_frames", 450))
    f_splash  = _ev_frame(beats_data, "burst0_splash", 32)
    f_climax  = _ev_frame(beats_data, "burst7_climax_all", 241)
    f_sun_cut = _ev_frame(beats_data, "sun_to_desk_cut", 349)

    bursts = get_bursts_list(beats_data)

    col_canyon = _ensure_col(scene, "01_CanyonWorld")
    col_mtns   = _ensure_col(scene, "02_LayeredMountainsAndSky")
    col_arch   = _ensure_col(scene, "03_PavilionsBridgesBoats")
    col_flora  = _ensure_col(scene, "04_WinterFloraAndCranes")
    col_fx     = _ensure_col(scene, "05_DropSplatterSnowSun")
    col_desk   = _ensure_col(scene, "06_DeskScrollFinale")
    col_cam    = _ensure_col(scene, "07_CameraAndLights")

    mat_ground  = mats_dict["ground"]
    mat_mtn     = mats_dict["mountain"]
    mat_far_mtn = _mat(mats_dict, "far_mist_mountain", "mountain")
    mat_cloud   = _mat(mats_dict, "sky_cloud", "snow")
    mat_river   = mats_dict["river"]
    mat_arch    = mats_dict["arch"]
    mat_drop    = mats_dict["drop"]
    mat_ring    = mats_dict["ring"]
    mat_lantern = mats_dict["lantern"]
    mat_crane   = _mat(mats_dict, "crane", "snow")

    # 1. Canyon Floor & Winding River
    _build_canyon_floor_and_river(col_canyon, mat_ground, mat_river)

    # 2. Near/Mid/Sun-Ridge Mountains + 3 Receding Rings of Far Ink Mountains + 3D Clouds & Sky Birds
    mtns = _build_layered_mountains(col_mtns, mat_mtn, mat_far_mtn)
    clouds = _build_3d_sky_clouds_and_birds(col_mtns, mat_cloud, mat_crane, f_sun_cut)

    # 3. 5 Chinese Pavilions/Pagodas, 2 Cliffside Waterfalls, 2 Arched Bridges, 4 Sailboats, Mist & Lantern Strings
    pavilions = _build_pavilions_and_pagodas(col_arch, mats_dict)
    waterfalls = _build_cliffside_waterfalls(col_arch, mats_dict, f_sun_cut)
    _build_snow_stone_arch(col_arch, mat_arch, mat_lantern)
    _build_vermilion_arched_bridge(col_arch, mats_dict)
    boats = _build_sailed_boats(col_arch, mats_dict, f_sun_cut)
    _build_low_river_mist_ribbons(col_arch, mats_dict, f_sun_cut)
    _build_hanging_lantern_strings(col_arch, mats_dict)

    # 4. 6 Winter Flora Species (165+ instanced objects) + 24 Animated White Cranes
    flora_count = _scatter_all_winter_flora(col_flora, mats_dict)
    cranes = _build_crane_flock(col_flora, mats_dict, f_sun_cut)

    # 5. Hero Ink Droplet + Splash Rings + 9 Explosive Splatters + 3,600 Snowflakes
    _build_ink_droplet_and_splash(col_fx, f_splash, mat_drop, mat_ring)
    _build_explosive_burst_splatters(col_fx, bursts, mats_dict, total_frames)
    _build_blizzard_snowfall(col_fx, ctrl_group, f_splash, f_climax, f_sun_cut)

    # 6. Zone B Artist's Walnut Desk 3D Scroll Finale
    _build_desk_scroll_finale(col_desk, mats_dict, f_sun_cut, total_frames)

    # 7. Layered Ink-Mist & Sunset-Cloud Sky + Canyon Lights + 9-Shot Multi-Camera + Blazing Sun & Veil
    _setup_world_and_lights(scene, col_cam, f_splash, f_climax, f_sun_cut, total_frames)
    sun_pos = Vector((river_x(332.0), Y_SUN, 36.0))
    cam_obj = _build_multishot_camera(scene, col_cam, sun_pos, beats_data, bursts)
    _build_winter_sun_and_flash(col_fx, cam_obj, sun_pos, f_climax, f_sun_cut, total_frames)

    print(
        f"[world_fpv_module] Built v4 scenic canyon: {len(mtns)} mountains (incl. 3 far rings), "
        f"{len(clouds)} 3D sky clouds, {len(pavilions)} pavilions/pagodas, {len(waterfalls)//2} waterfalls, "
        f"2 arched bridges, {len(boats)} sailboats, {len(cranes)} animated cranes, {flora_count} flora, "
        f"Zone B desk scroll & 9-shot multi-camera!"
    )
    return cam_obj
