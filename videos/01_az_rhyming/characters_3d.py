#!/usr/bin/env python3
"""High-craft procedural 3D character meshes matching Mia, Leo, Pop, and Pip turnaround sheets.

Every character mesh uses Subdivision Surface (level 2) and Principled BSDF
with Subsurface Weight = 0.35 and Roughness = 0.25 for soft clay shading,
plus glossy dark eyes with crisp white specular catchlights and LowerJaw RMS lip-sync.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector


def hex_rgba(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def set_bsdf_input(bsdf, names: tuple[str, ...], value) -> None:
    for key in names:
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = value
            return


def make_clay_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.25,
    subsurface: float = 0.35,
    metallic: float = 0.0,
    specular: float = 0.45,
    coat: float = 0.0,
    emission: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        set_bsdf_input(bsdf, ("Base Color",), rgba)
        set_bsdf_input(bsdf, ("Roughness",), roughness)
        set_bsdf_input(bsdf, ("Metallic",), metallic)
        set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), specular)
        set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
        set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.06)
        if subsurface > 0.0:
            set_bsdf_input(bsdf, ("Subsurface Weight", "Subsurface"), subsurface)
            set_bsdf_input(bsdf, ("Subsurface Scale",), 0.015)
        if emission > 0.0:
            set_bsdf_input(bsdf, ("Emission Color", "Emission"), rgba)
            set_bsdf_input(bsdf, ("Emission Strength",), emission)
    return mat


def make_polka_mat(name: str, bg_hex: str, dot_hex: str, tex_dir: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    tex_path = os.path.join(tex_dir, "mia_polka_tex.png")
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = hex_rgba(bg_hex)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if os.path.exists(tex_path):
        coord = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tex_path, check_existing=True)
        nt.links.new(coord.outputs["UV"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        tex = nt.nodes.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = 9.0
        tex.inputs["Randomness"].default_value = 0.15
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = hex_rgba(dot_hex)
        ramp.color_ramp.elements[1].position = 0.24
        ramp.color_ramp.elements[1].color = hex_rgba(bg_hex)
        nt.links.new(tex.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf_input(bsdf, ("Roughness",), 0.25)
    set_bsdf_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.35)
    set_bsdf_input(bsdf, ("Subsurface Scale",), 0.015)
    return mat


def make_stripe_mat(name: str, col_a_hex: str, col_b_hex: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = hex_rgba(col_b_hex)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 9.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_rgba(col_a_hex)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = hex_rgba(col_b_hex)
    nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf_input(bsdf, ("Roughness",), 0.25)
    set_bsdf_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.35)
    set_bsdf_input(bsdf, ("Subsurface Scale",), 0.015)
    return mat


def _link_obj(obj, parent=None, col=None) -> None:
    if parent is not None:
        obj.parent = parent
    if col is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)


def add_subsurf(obj, levels: int = 2) -> None:
    if obj.type != "MESH":
        return
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_smooth_sphere(
    name: str,
    loc=(0, 0, 0),
    scale=(1, 1, 1),
    rot=(0, 0, 0),
    mat=None,
    parent=None,
    col=None,
    subsurf_levels: int = 2,
    segments: int = 24,
    rings: int = 16,
):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=0.5, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    add_subsurf(obj, subsurf_levels)
    _link_obj(obj, parent, col)
    return obj


def add_capsule(
    name: str,
    loc=(0, 0, 0),
    radius: float = 0.1,
    length: float = 0.3,
    rot=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    parent=None,
    col=None,
    subsurf_levels: int = 2,
):
    """Build a clean quad-capped capsule aligned along local Z."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=radius)
    half_len = max(0.0, length * 0.5 - radius)
    for v in bm.verts:
        if v.co.z > 0.0001:
            v.co.z += half_len
        elif v.co.z < -0.0001:
            v.co.z -= half_len
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    add_subsurf(obj, subsurf_levels)
    _link_obj(obj, parent, col)
    return obj


def add_lathe_mesh(
    name: str,
    profile_rz: list[tuple[float, float]],
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    scale=(1, 1, 1),
    segments: int = 24,
    mat=None,
    parent=None,
    col=None,
    subsurf_levels: int = 2,
    cap_bottom: bool = True,
    cap_top: bool = True,
):
    """Build a smooth UV-mapped surface of revolution from (radius, z) profile points."""
    bm = bmesh.new()
    rings_verts = []
    for rad, z in profile_rz:
        ring = []
        r = max(0.001, rad)
        for si in range(segments):
            ang = 2.0 * math.pi * si / segments
            v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z))
            ring.append(v)
        rings_verts.append(ring)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    n_rings = len(rings_verts)
    for ri in range(n_rings - 1):
        r0 = rings_verts[ri]
        r1 = rings_verts[ri + 1]
        v0_uv = ri / float(max(1, n_rings - 1))
        v1_uv = (ri + 1) / float(max(1, n_rings - 1))
        for si in range(segments):
            sn = (si + 1) % segments
            f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            u0 = si / float(segments)
            u1 = (si + 1) / float(segments)
            f.loops[0][uv_layer].uv = (u0, v0_uv)
            f.loops[1][uv_layer].uv = (u1, v0_uv)
            f.loops[2][uv_layer].uv = (u1, v1_uv)
            f.loops[3][uv_layer].uv = (u0, v1_uv)

    if cap_bottom and len(rings_verts[0]) >= 3:
        c_bot = bm.verts.new((0.0, 0.0, profile_rz[0][1]))
        r0 = rings_verts[0]
        for si in range(segments):
            sn = (si + 1) % segments
            bm.faces.new((c_bot, r0[sn], r0[si]))
    if cap_top and len(rings_verts[-1]) >= 3:
        c_top = bm.verts.new((0.0, 0.0, profile_rz[-1][1]))
        rt = rings_verts[-1]
        for si in range(segments):
            sn = (si + 1) % segments
            bm.faces.new((c_top, rt[si], rt[sn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    add_subsurf(obj, subsurf_levels)
    _link_obj(obj, parent, col)
    return obj


def add_bezier_strand(
    name: str,
    points_rad: list[tuple[tuple[float, float, float], float]],
    bevel_depth: float = 0.055,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    parent=None,
    col=None,
    subsurf_levels: int = 2,
):
    """Create a smooth tapered hair lock, strap, or smile curve converted to mesh."""
    curve_data = bpy.data.curves.new(name=f"{name}_curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 8
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 4
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(points_rad) - 1)
    for i, (co, rad) in enumerate(points_rad):
        spline.points[i].co = (co[0], co[1], co[2], 1.0)
        spline.points[i].radius = rad
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(points_rad))

    curve_obj = bpy.data.objects.new(name, curve_data)
    curve_obj.location = loc
    curve_obj.rotation_euler = rot
    curve_obj.scale = scale
    _link_obj(curve_obj, None, col)

    bpy.context.view_layer.objects.active = curve_obj
    curve_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.active_object
    mesh_obj.name = name
    if mat is not None:
        mesh_obj.data.materials.append(mat)
    add_subsurf(mesh_obj, subsurf_levels)
    if parent is not None:
        mesh_obj.parent = parent
    return mesh_obj


def add_expressive_eyes(
    cid: str,
    head_pivot,
    iris_hex: str,
    brow_hex: str,
    eye_x: float,
    eye_y: float,
    eye_z: float,
    eye_scale: tuple[float, float, float],
    col,
) -> None:
    """Build glossy Pixar-style eyes with sclera, iris, dark pupil, dual catchlights, and curved brows."""
    m_sclera = make_clay_mat(f"{cid}_sclera", (0.98, 0.98, 0.99, 1.0), roughness=0.08, subsurface=0.05, coat=0.8)
    m_iris = make_clay_mat(f"{cid}_iris", hex_rgba(iris_hex), roughness=0.10, subsurface=0.0, coat=0.9)
    m_pupil = make_clay_mat(f"{cid}_pupil", (0.012, 0.012, 0.015, 1.0), roughness=0.03, subsurface=0.0, specular=0.9, coat=1.0)
    m_catch = make_clay_mat(f"{cid}_catchlight", (1.0, 1.0, 1.0, 1.0), roughness=0.02, subsurface=0.0, emission=1.8)
    m_brow = make_clay_mat(f"{cid}_brow", hex_rgba(brow_hex), roughness=0.25, subsurface=0.35)

    ew, ed, eh = eye_scale
    for sign, side in [(-1.0, "L"), (1.0, "R")]:
        ex = sign * eye_x
        add_smooth_sphere(f"{cid}_sclera_{side}", (ex, eye_y, eye_z), (ew, ed, eh), mat=m_sclera, parent=head_pivot, col=col, subsurf_levels=1)
        add_smooth_sphere(f"{cid}_iris_{side}", (ex, eye_y - ed * 0.34, eye_z), (ew * 0.70, ed * 0.52, eh * 0.74), mat=m_iris, parent=head_pivot, col=col, subsurf_levels=1)
        add_smooth_sphere(f"{cid}_pupil_{side}", (ex, eye_y - ed * 0.48, eye_z), (ew * 0.43, ed * 0.42, eh * 0.47), mat=m_pupil, parent=head_pivot, col=col, subsurf_levels=1)
        add_smooth_sphere(
            f"{cid}_catch1_{side}",
            (ex - ew * 0.16, eye_y - ed * 0.65, eye_z + eh * 0.22),
            (ew * 0.20, ed * 0.18, eh * 0.20),
            mat=m_catch,
            parent=head_pivot,
            col=col,
            subsurf_levels=1,
            segments=12,
            rings=8,
        )
        add_smooth_sphere(
            f"{cid}_catch2_{side}",
            (ex + ew * 0.16, eye_y - ed * 0.63, eye_z - eh * 0.15),
            (ew * 0.09, ed * 0.10, eh * 0.09),
            mat=m_catch,
            parent=head_pivot,
            col=col,
            subsurf_levels=1,
            segments=10,
            rings=6,
        )
        pts = [
            ((ex - sign * 0.042, eye_y - 0.005, eye_z + eh * 0.64), 0.7),
            ((ex, eye_y - 0.015, eye_z + eh * 0.78), 1.0),
            ((ex + sign * 0.042, eye_y - 0.005, eye_z + eh * 0.66), 0.65),
        ]
        add_bezier_strand(f"{cid}_brow_{side}", pts, bevel_depth=0.013, mat=m_brow, parent=head_pivot, col=col, subsurf_levels=1)


def add_happy_smile(cid: str, lower_jaw, head_pivot, y_face: float, z_mouth: float, m_smile, m_mouth, m_chin, col) -> None:
    """Create a friendly curved smile line plus LowerJaw animated mouth cavity."""
    # Upper smile curve on head
    add_bezier_strand(
        f"{cid}_smile_line",
        [
            ((-0.052, y_face + 0.010, z_mouth + 0.018), 0.7),
            ((0.0, y_face - 0.004, z_mouth + 0.002), 1.0),
            ((0.052, y_face + 0.010, z_mouth + 0.018), 0.7),
        ],
        bevel_depth=0.0085,
        mat=m_smile,
        parent=head_pivot,
        col=col,
        subsurf_levels=1,
    )
    add_smooth_sphere(f"{cid}_jaw_chin", (0, -0.020, -0.020), (0.10, 0.06, 0.050), mat=m_chin, parent=lower_jaw, col=col, subsurf_levels=1)
    add_smooth_sphere(f"{cid}_jaw_mouth", (0, -0.022, 0.004), (0.072, 0.028, 0.015), mat=m_mouth, parent=lower_jaw, col=col, subsurf_levels=1)


def build_character_rig(cid: str, cfg: dict, col, tex_dir: str) -> dict:
    """Build smooth Subsurf-2 + SSS=0.35 clay rig matching the attached character sheet."""
    colors = cfg["rig_colors"]
    root = bpy.data.objects.new(f"cast_{cid}", None)
    col.objects.link(root)

    pelvis = bpy.data.objects.new(f"{cid}_pelvis", None)
    pelvis.location = (0, 0, 0.38)
    col.objects.link(pelvis)
    pelvis.parent = root

    m_mouth = make_clay_mat(f"{cid}_mouth", (0.58, 0.14, 0.18, 1.0), roughness=0.25, subsurface=0.25)
    m_smile = make_clay_mat(f"{cid}_smile_dark", (0.42, 0.14, 0.14, 1.0), roughness=0.25, subsurface=0.20)
    m_brass = make_clay_mat(f"{cid}_brass", (0.95, 0.74, 0.22, 1.0), roughness=0.18, subsurface=0.0, metallic=0.7)
    m_sole = make_clay_mat(f"{cid}_sole", (0.96, 0.96, 0.97, 1.0), roughness=0.30, subsurface=0.1)

    if cid == "pip":
        # PIP: Fluffy yellow chick with big blue eyes, orange beak & 3-toed feet, red/blue baseball cap
        m_feat = make_clay_mat("pip_feat", hex_rgba(colors["feathers"]), roughness=0.25, subsurface=0.35)
        m_belly = make_clay_mat("pip_belly", hex_rgba(colors["belly"]), roughness=0.25, subsurface=0.35)
        m_beak = make_clay_mat("pip_beak", hex_rgba(colors["beak_feet"]), roughness=0.25, subsurface=0.35)
        m_cap_r = make_clay_mat("pip_cap_r", hex_rgba(colors["cap_crown"]), roughness=0.25, subsurface=0.35)
        m_cap_b = make_clay_mat("pip_cap_b", hex_rgba(colors["cap_visor"]), roughness=0.25, subsurface=0.35)

        pelvis.location = (0, 0, 0.32)
        # Plump pear-shaped chick body
        add_lathe_mesh(
            "pip_body",
            [(0.02, -0.18), (0.19, -0.14), (0.27, -0.02), (0.26, 0.12), (0.19, 0.24), (0.11, 0.29)],
            mat=m_feat,
            parent=pelvis,
            col=col,
        )
        add_smooth_sphere("pip_belly_patch", (0, -0.13, 0.04), (0.33, 0.22, 0.34), mat=m_belly, parent=pelvis, col=col)
        add_smooth_sphere("pip_tail", (0, 0.25, 0.04), (0.15, 0.20, 0.15), rot=(-0.45, 0, 0), mat=m_feat, parent=pelvis, col=col)

        # Chick legs tucked into body + 3-toed webbed orange feet
        leg_l = add_capsule("pip_legL", (-0.10, 0, -0.18), radius=0.028, length=0.24, mat=m_beak, parent=pelvis, col=col)
        leg_r = add_capsule("pip_legR", (0.10, 0, -0.18), radius=0.028, length=0.24, mat=m_beak, parent=pelvis, col=col)
        for leg_obj, side in [(leg_l, "L"), (leg_r, "R")]:
            for ang_deg, ti in [(-28, 0), (0, 1), (28, 2)]:
                ang = math.radians(ang_deg)
                add_capsule(
                    f"pip_toe_{side}_{ti}",
                    (0.045 * math.sin(ang), -0.055 * math.cos(ang), -0.12),
                    radius=0.020,
                    length=0.13,
                    rot=(math.pi / 2, 0, ang),
                    mat=m_beak,
                    parent=leg_obj,
                    col=col,
                    subsurf_levels=1,
                )

        # Chick wings tucked smoothly at sides
        arm_l = add_smooth_sphere("pip_wingL", (-0.24, 0.01, 0.11), (0.15, 0.22, 0.28), rot=(0, 0.25, 0.15), mat=m_feat, parent=pelvis, col=col)
        arm_r = add_smooth_sphere("pip_wingR", (0.24, 0.01, 0.11), (0.15, 0.22, 0.28), rot=(0, -0.25, -0.15), mat=m_feat, parent=pelvis, col=col)

        head_pivot = bpy.data.objects.new("pip_head_pivot", None)
        head_pivot.location = (0, 0, 0.44)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis

        add_smooth_sphere("pip_head", (0, 0, 0.02), (0.54, 0.50, 0.50), mat=m_feat, parent=head_pivot, col=col)
        # Soft blended cheek contour (flush yellow-cream, not protruding balls)
        add_smooth_sphere("pip_cheekL", (-0.13, -0.175, -0.05), (0.14, 0.08, 0.10), mat=m_feat, parent=head_pivot, col=col)
        add_smooth_sphere("pip_cheekR", (0.13, -0.175, -0.05), (0.14, 0.08, 0.10), mat=m_feat, parent=head_pivot, col=col)

        # Red baseball cap + blue curved visor
        add_lathe_mesh(
            "pip_cap_crown",
            [(0.255, 0.05), (0.245, 0.13), (0.195, 0.21), (0.10, 0.25), (0.02, 0.26)],
            loc=(0, 0.02, 0.07),
            rot=(0.14, 0, 0),
            mat=m_cap_r,
            parent=head_pivot,
            col=col,
        )
        add_smooth_sphere("pip_cap_btn", (0, 0.06, 0.33), (0.05, 0.05, 0.03), mat=m_cap_b, parent=head_pivot, col=col, subsurf_levels=1)
        add_smooth_sphere("pip_cap_visor", (0, -0.21, 0.14), (0.41, 0.27, 0.05), rot=(0.24, 0, 0), mat=m_cap_b, parent=head_pivot, col=col)

        add_expressive_eyes("pip", head_pivot, colors["eyes"], "#D98E2B", 0.115, -0.215, 0.04, (0.115, 0.07, 0.13), col)

        add_smooth_sphere("pip_upper_beak", (0, -0.255, -0.04), (0.13, 0.13, 0.07), rot=(0.18, 0, 0), mat=m_beak, parent=head_pivot, col=col)
        lower_jaw = bpy.data.objects.new("pip_LowerJaw", None)
        lower_jaw.location = (0, -0.20, -0.075)
        col.objects.link(lower_jaw)
        lower_jaw.parent = head_pivot
        add_smooth_sphere("pip_lower_beak", (0, -0.05, -0.008), (0.10, 0.10, 0.045), mat=m_beak, parent=lower_jaw, col=col)
        add_smooth_sphere("pip_beak_in", (0, -0.03, 0.005), (0.065, 0.055, 0.022), mat=m_mouth, parent=lower_jaw, col=col, subsurf_levels=1)

        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}

    if cid == "pop":
        # POP: Caramel teddy bear cub in cream shirt & blue denim overalls + teacher pointer
        m_fur = make_clay_mat("pop_fur", hex_rgba(colors["fur"]), roughness=0.25, subsurface=0.35)
        m_muz = make_clay_mat("pop_muz", hex_rgba(colors["muzzle"]), roughness=0.25, subsurface=0.35)
        m_cheek = make_clay_mat("pop_cheek", hex_rgba(colors["cheeks"]), roughness=0.25, subsurface=0.35)
        m_shirt = make_clay_mat("pop_shirt", hex_rgba(colors["shirt"]), roughness=0.25, subsurface=0.35)
        m_over = make_clay_mat("pop_over", hex_rgba(colors["overalls"]), roughness=0.25, subsurface=0.35)
        m_over_dark = make_clay_mat("pop_over_dk", hex_rgba("#4A6E96"), roughness=0.25, subsurface=0.35)
        m_nose = make_clay_mat("pop_nose", hex_rgba(colors["nose"]), roughness=0.14, subsurface=0.0, coat=0.7)
        m_ptr = make_clay_mat("pop_pointer", (0.58, 0.34, 0.12, 1.0), roughness=0.25, subsurface=0.0)
        m_star_tip = make_clay_mat("pop_ptr_star", (1.0, 0.86, 0.18, 1.0), roughness=0.15, emission=0.8)

        pelvis.location = (0, 0, 0.39)
        # Continuous overalls torso extending smoothly to hips (-0.12)
        add_lathe_mesh(
            "pop_overalls_torso",
            [(0.02, -0.12), (0.21, -0.09), (0.26, 0.04), (0.25, 0.19), (0.19, 0.29), (0.04, 0.32)],
            mat=m_over,
            parent=pelvis,
            col=col,
        )
        add_smooth_sphere("pop_shirt_chest", (0, 0.0, 0.27), (0.43, 0.35, 0.24), mat=m_shirt, parent=pelvis, col=col)
        # Flush bib & stitched pocket
        add_smooth_sphere("pop_bib", (0, -0.165, 0.21), (0.22, 0.06, 0.20), mat=m_over, parent=pelvis, col=col)
        add_smooth_sphere("pop_pocket", (0, -0.192, 0.18), (0.11, 0.02, 0.08), mat=m_over_dark, parent=pelvis, col=col, subsurf_levels=1)
        for sx, side in [(-0.095, "L"), (0.095, "R")]:
            add_bezier_strand(
                f"pop_strap_{side}",
                [((sx, -0.16, 0.29), 0.9), ((sx * 1.1, -0.03, 0.38), 1.0), ((sx, 0.13, 0.29), 0.9)],
                bevel_depth=0.026,
                mat=m_over,
                parent=pelvis,
                col=col,
                subsurf_levels=1,
            )
            add_smooth_sphere(f"pop_btn_{side}", (sx, -0.198, 0.29), (0.030, 0.018, 0.030), mat=m_brass, parent=pelvis, col=col, subsurf_levels=1)

        add_smooth_sphere("pop_tail", (0, 0.24, -0.02), (0.14, 0.14, 0.14), mat=m_fur, parent=pelvis, col=col)

        # Legs tucked seamlessly into hip sockets, feet tucked into cuffs
        leg_l = add_capsule("pop_legL", (-0.115, 0, -0.13), radius=0.086, length=0.34, mat=m_over, parent=pelvis, col=col)
        leg_r = add_capsule("pop_legR", (0.115, 0, -0.13), radius=0.086, length=0.34, mat=m_over, parent=pelvis, col=col)
        for leg_obj, side in [(leg_l, "L"), (leg_r, "R")]:
            add_smooth_sphere(f"pop_cuff_{side}", (0, 0, -0.14), (0.185, 0.185, 0.06), mat=m_over_dark, parent=leg_obj, col=col, subsurf_levels=1)
            add_smooth_sphere(f"pop_foot_{side}", (0, -0.035, -0.20), (0.145, 0.21, 0.10), mat=m_fur, parent=leg_obj, col=col)

        # Arms tucked smoothly into shoulder sockets
        arm_l = add_capsule("pop_armL", (-0.23, 0, 0.20), radius=0.065, length=0.33, mat=m_fur, parent=pelvis, col=col)
        arm_r = add_capsule("pop_armR", (0.23, 0, 0.20), radius=0.065, length=0.33, mat=m_fur, parent=pelvis, col=col)
        add_smooth_sphere("pop_slL", (0, 0, 0.11), (0.15, 0.15, 0.15), mat=m_shirt, parent=arm_l, col=col)
        add_smooth_sphere("pop_slR", (0, 0, 0.11), (0.15, 0.15, 0.15), mat=m_shirt, parent=arm_r, col=col)
        add_smooth_sphere("pop_pawL", (0, 0, -0.155), (0.135, 0.135, 0.135), mat=m_fur, parent=arm_l, col=col)
        add_smooth_sphere("pop_pawR", (0, 0, -0.155), (0.135, 0.135, 0.135), mat=m_fur, parent=arm_r, col=col)

        # Wooden teacher pointer extending cleanly outward-upward toward the Magic Board
        ptr = add_capsule("pop_pointer_stick", (0.06, -0.12, -0.26), radius=0.013, length=0.58, rot=(math.radians(-45), 0, math.radians(26)), mat=m_ptr, parent=arm_r, col=col, subsurf_levels=1)
        add_smooth_sphere("pop_pointer_tip", (0, 0, -0.30), (0.068, 0.068, 0.068), mat=m_star_tip, parent=ptr, col=col, subsurf_levels=1)

        head_pivot = bpy.data.objects.new("pop_head_pivot", None)
        head_pivot.location = (0, 0, 0.57)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis

        add_smooth_sphere("pop_head", (0, 0, 0.02), (0.58, 0.52, 0.53), mat=m_fur, parent=head_pivot, col=col)
        for ex, side in [(-0.22, "L"), (0.22, "R")]:
            add_smooth_sphere(f"pop_ear_{side}", (ex, 0.02, 0.24), (0.19, 0.12, 0.19), rot=(0, -0.25 if ex < 0 else 0.25, 0), mat=m_fur, parent=head_pivot, col=col)
            add_smooth_sphere(f"pop_ear_in_{side}", (ex, -0.025, 0.235), (0.11, 0.07, 0.11), rot=(0, -0.25 if ex < 0 else 0.25, 0), mat=m_muz, parent=head_pivot, col=col, subsurf_levels=1)

        add_smooth_sphere("pop_muzzle", (0, -0.215, -0.055), (0.24, 0.15, 0.15), mat=m_muz, parent=head_pivot, col=col)
        add_smooth_sphere("pop_nose", (0, -0.292, -0.015), (0.085, 0.055, 0.055), mat=m_nose, parent=head_pivot, col=col)
        # Flush soft rosy cheeks
        add_smooth_sphere("pop_cheekL", (-0.175, -0.175, -0.045), (0.085, 0.025, 0.065), mat=m_cheek, parent=head_pivot, col=col, subsurf_levels=1)
        add_smooth_sphere("pop_cheekR", (0.175, -0.175, -0.045), (0.085, 0.025, 0.065), mat=m_cheek, parent=head_pivot, col=col, subsurf_levels=1)

        add_expressive_eyes("pop", head_pivot, "#3B2316", "#6A4227", 0.115, -0.22, 0.065, (0.10, 0.065, 0.115), col)

        lower_jaw = bpy.data.objects.new("pop_LowerJaw", None)
        lower_jaw.location = (0, -0.21, -0.095)
        col.objects.link(lower_jaw)
        lower_jaw.parent = head_pivot
        add_happy_smile("pop", lower_jaw, head_pivot, -0.285, -0.092, m_smile, m_mouth, m_muz, col)

        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}

    # Human Toddlers: MIA and LEO
    m_skin = make_clay_mat(f"{cid}_skin", hex_rgba(colors["skin"]), roughness=0.25, subsurface=0.35)
    m_hair = make_clay_mat(f"{cid}_hair", hex_rgba(colors["hair"]), roughness=0.25, subsurface=0.35)
    m_cheek = make_clay_mat(f"{cid}_cheek", hex_rgba("#E57F7B"), roughness=0.25, subsurface=0.35)

    if cid == "mia":
        m_dress = make_polka_mat("mia_polka", colors["dress"], colors["polka_dots"], tex_dir)
        m_dress_solid = make_clay_mat("mia_dress_solid", hex_rgba(colors["dress"]), roughness=0.25, subsurface=0.35)
        m_socks = make_clay_mat("mia_socks", hex_rgba(colors["socks"]), roughness=0.25, subsurface=0.35)
        m_shoe = make_clay_mat("mia_shoe", hex_rgba(colors["shoes"]), roughness=0.22, subsurface=0.35, coat=0.3)
        m_band = make_clay_mat("mia_band", hex_rgba(colors["hair_ties"]), roughness=0.25, subsurface=0.35)

        add_lathe_mesh(
            "mia_dress",
            [
                (0.28, -0.13),
                (0.26, -0.06),
                (0.22, 0.06),
                (0.18, 0.18),
                (0.19, 0.28),
                (0.13, 0.34),
                (0.05, 0.35),
            ],
            mat=m_dress,
            parent=pelvis,
            col=col,
        )
        add_capsule("mia_neck", (0, 0, 0.38), radius=0.065, length=0.14, mat=m_skin, parent=pelvis, col=col, subsurf_levels=1)

        leg_l = add_capsule("mia_legL", (-0.095, 0, -0.14), radius=0.056, length=0.34, mat=m_skin, parent=pelvis, col=col)
        leg_r = add_capsule("mia_legR", (0.095, 0, -0.14), radius=0.056, length=0.34, mat=m_skin, parent=pelvis, col=col)
        for leg_obj, side in [(leg_l, "L"), (leg_r, "R")]:
            add_capsule(f"mia_sock_{side}", (0, 0, -0.13), radius=0.062, length=0.11, mat=m_socks, parent=leg_obj, col=col, subsurf_levels=1)
            add_smooth_sphere(f"mia_shoe_{side}", (0, -0.035, -0.19), (0.125, 0.195, 0.085), mat=m_shoe, parent=leg_obj, col=col)
            add_smooth_sphere(f"mia_sole_{side}", (0, -0.035, -0.225), (0.13, 0.20, 0.028), mat=m_sole, parent=leg_obj, col=col, subsurf_levels=1)
            add_smooth_sphere(f"mia_strap_{side}", (0, -0.015, -0.16), (0.115, 0.04, 0.03), mat=m_shoe, parent=leg_obj, col=col, subsurf_levels=1)
        m_sleeve = m_dress_solid
    else:
        # LEO: Blue-white horizontal striped t-shirt, mustard-yellow overalls, blue sneakers
        m_shirt = make_stripe_mat("boy_stripe", colors["shirt_a"], colors["shirt_b"])
        m_over = make_clay_mat("boy_over", hex_rgba(colors["overalls"]), roughness=0.25, subsurface=0.35)
        m_over_dark = make_clay_mat("boy_over_dk", hex_rgba("#D49B26"), roughness=0.25, subsurface=0.35)
        m_shoe = make_clay_mat("boy_shoe", hex_rgba(colors["shoes"]), roughness=0.22, subsurface=0.35, coat=0.25)

        add_lathe_mesh(
            "boy_overalls_torso",
            [(0.02, -0.11), (0.19, -0.08), (0.22, 0.04), (0.21, 0.17), (0.17, 0.26), (0.04, 0.29)],
            mat=m_over,
            parent=pelvis,
            col=col,
        )
        add_smooth_sphere("boy_shirt_top", (0, 0, 0.27), (0.39, 0.32, 0.24), mat=m_shirt, parent=pelvis, col=col)
        add_capsule("boy_neck", (0, 0, 0.38), radius=0.065, length=0.14, mat=m_skin, parent=pelvis, col=col, subsurf_levels=1)
        add_smooth_sphere("boy_bib", (0, -0.155, 0.22), (0.20, 0.055, 0.18), mat=m_over, parent=pelvis, col=col)
        add_smooth_sphere("boy_pocket", (0, -0.178, 0.19), (0.11, 0.018, 0.075), mat=m_over_dark, parent=pelvis, col=col, subsurf_levels=1)
        for sx, side in [(-0.085, "L"), (0.085, "R")]:
            add_bezier_strand(
                f"boy_strap_{side}",
                [((sx, -0.145, 0.29), 0.9), ((sx * 1.1, -0.03, 0.37), 1.0), ((sx, 0.125, 0.28), 0.9)],
                bevel_depth=0.023,
                mat=m_over,
                parent=pelvis,
                col=col,
                subsurf_levels=1,
            )
            add_smooth_sphere(f"boy_btn_{side}", (sx, -0.184, 0.29), (0.026, 0.016, 0.026), mat=m_brass, parent=pelvis, col=col, subsurf_levels=1)

        leg_l = add_capsule("boy_legL", (-0.10, 0, -0.13), radius=0.072, length=0.33, mat=m_over, parent=pelvis, col=col)
        leg_r = add_capsule("boy_legR", (0.10, 0, -0.13), radius=0.072, length=0.33, mat=m_over, parent=pelvis, col=col)
        for leg_obj, side in [(leg_l, "L"), (leg_r, "R")]:
            add_smooth_sphere(f"boy_cuff_{side}", (0, 0, -0.135), (0.155, 0.155, 0.05), mat=m_over_dark, parent=leg_obj, col=col, subsurf_levels=1)
            add_smooth_sphere(f"boy_shoe_{side}", (0, -0.038, -0.195), (0.135, 0.21, 0.09), mat=m_shoe, parent=leg_obj, col=col)
            add_smooth_sphere(f"boy_sole_{side}", (0, -0.038, -0.232), (0.14, 0.215, 0.03), mat=m_sole, parent=leg_obj, col=col, subsurf_levels=1)
            add_smooth_sphere(f"boy_lace_{side}", (0, -0.07, -0.16), (0.07, 0.07, 0.022), mat=m_over, parent=leg_obj, col=col, subsurf_levels=1)
        m_sleeve = m_shirt

    # Arms tucked into shoulder sockets (no gaps!)
    arm_l = add_capsule(f"{cid}_armL", (-0.195, 0, 0.21), radius=0.048, length=0.29, mat=m_skin, parent=pelvis, col=col)
    arm_r = add_capsule(f"{cid}_armR", (0.195, 0, 0.21), radius=0.048, length=0.29, mat=m_skin, parent=pelvis, col=col)
    add_smooth_sphere(f"{cid}_slL", (0, 0, 0.105), (0.13, 0.13, 0.14), mat=m_sleeve, parent=arm_l, col=col)
    add_smooth_sphere(f"{cid}_slR", (0, 0, 0.105), (0.13, 0.13, 0.14), mat=m_sleeve, parent=arm_r, col=col)
    add_smooth_sphere(f"{cid}_handL", (0, 0, -0.145), (0.10, 0.10, 0.105), mat=m_skin, parent=arm_l, col=col)
    add_smooth_sphere(f"{cid}_handR", (0, 0, -0.145), (0.10, 0.10, 0.105), mat=m_skin, parent=arm_r, col=col)

    head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
    head_pivot.location = (0, 0, 0.59)
    col.objects.link(head_pivot)
    head_pivot.parent = pelvis

    add_smooth_sphere(f"{cid}_head", (0, 0, 0.02), (0.51, 0.47, 0.50), mat=m_skin, parent=head_pivot, col=col)
    add_smooth_sphere(f"{cid}_earL", (-0.242, 0.01, 0.00), (0.075, 0.075, 0.10), mat=m_skin, parent=head_pivot, col=col, subsurf_levels=1)
    add_smooth_sphere(f"{cid}_earR", (0.242, 0.01, 0.00), (0.075, 0.075, 0.10), mat=m_skin, parent=head_pivot, col=col, subsurf_levels=1)
    add_smooth_sphere(f"{cid}_nose", (0, -0.242, -0.025), (0.052, 0.048, 0.045), mat=m_skin, parent=head_pivot, col=col)
    # Flush soft rosy cheeks
    add_smooth_sphere(f"{cid}_cheekL", (-0.145, -0.175, -0.045), (0.08, 0.025, 0.06), mat=m_cheek, parent=head_pivot, col=col, subsurf_levels=1)
    add_smooth_sphere(f"{cid}_cheekR", (0.145, -0.175, -0.045), (0.08, 0.025, 0.06), mat=m_cheek, parent=head_pivot, col=col, subsurf_levels=1)

    add_smooth_sphere(f"{cid}_hair_cap", (0, 0.03, 0.075), (0.53, 0.49, 0.46), mat=m_hair, parent=head_pivot, col=col)

    if cid == "mia":
        # Smooth sculpted full front bangs (overlapping curved tufts tight to forehead) + swept pigtails
        bang_specs = [
            (-0.15, -0.15, 0.15, (0.14, 0.12, 0.13)),
            (-0.07, -0.18, 0.17, (0.16, 0.12, 0.13)),
            (0.02, -0.18, 0.17, (0.17, 0.12, 0.13)),
            (0.11, -0.17, 0.16, (0.15, 0.12, 0.13)),
            (0.17, -0.13, 0.14, (0.12, 0.12, 0.13)),
        ]
        for bi, (bx, by, bz, bsc) in enumerate(bang_specs):
            add_smooth_sphere(f"mia_bang_{bi}", (bx, by, bz), bsc, rot=(0.25, 0, 0), mat=m_hair, parent=head_pivot, col=col, subsurf_levels=1)

        for sign, side in [(-1.0, "L"), (1.0, "R")]:
            add_smooth_sphere(f"mia_tie_{side}", (sign * 0.22, 0.02, 0.19), (0.085, 0.085, 0.085), mat=m_band, parent=head_pivot, col=col, subsurf_levels=1)
            add_bezier_strand(
                f"mia_pigtailA_{side}",
                [
                    ((sign * 0.22, 0.02, 0.19), 0.65),
                    ((sign * 0.31, 0.04, 0.25), 1.10),
                    ((sign * 0.39, 0.05, 0.16), 0.92),
                    ((sign * 0.36, 0.06, 0.02), 0.42),
                ],
                bevel_depth=0.072,
                mat=m_hair,
                parent=head_pivot,
                col=col,
            )
            add_bezier_strand(
                f"mia_pigtailB_{side}",
                [
                    ((sign * 0.23, 0.03, 0.18), 0.55),
                    ((sign * 0.34, 0.02, 0.21), 0.90),
                    ((sign * 0.42, 0.04, 0.09), 0.68),
                    ((sign * 0.39, 0.05, -0.02), 0.30),
                ],
                bevel_depth=0.055,
                mat=m_hair,
                parent=head_pivot,
                col=col,
            )
    else:
        # Leo's sculpted tousled wavy curls nested tightly onto the hair crown
        tuft_specs = [
            ((-0.14, -0.14, 0.19), (0.18, 0.16, 0.14), (0.2, 0.2, 0.3)),
            ((-0.04, -0.16, 0.21), (0.20, 0.17, 0.15), (0.3, 0.0, -0.2)),
            ((0.08, -0.15, 0.20), (0.21, 0.17, 0.15), (0.25, -0.15, 0.2)),
            ((0.17, -0.11, 0.17), (0.16, 0.15, 0.14), (0.15, -0.3, 0.1)),
            ((-0.12, 0.01, 0.24), (0.22, 0.22, 0.16), (0.0, 0.15, 0.0)),
            ((0.02, 0.03, 0.26), (0.24, 0.24, 0.17), (-0.1, 0.0, 0.2)),
            ((0.14, 0.00, 0.23), (0.21, 0.21, 0.16), (0.0, -0.15, 0.0)),
            ((0.00, -0.07, 0.24), (0.22, 0.20, 0.15), (0.1, 0.0, 0.0)),
        ]
        for ci, (loc, sc, rt) in enumerate(tuft_specs):
            add_smooth_sphere(f"boy_tuft_{ci}", loc, sc, rot=rt, mat=m_hair, parent=head_pivot, col=col, subsurf_levels=1)

    add_expressive_eyes(cid, head_pivot, colors["eyes"], colors["hair"], 0.10, -0.205, 0.025, (0.095, 0.06, 0.11), col)

    lower_jaw = bpy.data.objects.new(f"{cid}_LowerJaw", None)
    lower_jaw.location = (0, -0.18, -0.092)
    col.objects.link(lower_jaw)
    lower_jaw.parent = head_pivot
    add_happy_smile(cid, lower_jaw, head_pivot, -0.228, -0.092, m_smile, m_mouth, m_skin, col)

    return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}
