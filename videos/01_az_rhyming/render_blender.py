#!/usr/bin/env python3
"""Headless Blender 4.0+ CYCLES (CUDA GPU + OpenImageDenoise) 1080p 3D renderer for Pip & Pop Learn A to Z."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector

import characters_3d
import props_3d


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_rgba(hex_str: str) -> tuple[float, float, float, float]:
    return characters_3d.hex_rgba(hex_str)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.25, subsurface: float = 0.0, coat: float = 0.0, emission: float = 0.0):
    return characters_3d.make_clay_mat(
        name=name,
        rgba=rgba,
        roughness=roughness,
        subsurface=subsurface,
        coat=coat,
        emission=emission,
    )


def make_checker_floor_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new(name="classroom_checker_floor")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 16.0
    chk.inputs["Color1"].default_value = hex_rgba("#FFF9ED")
    chk.inputs["Color2"].default_value = hex_rgba("#F3E3C5")
    nt.links.new(coord.outputs["Generated"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    characters_3d.set_bsdf_input(bsdf, ("Roughness",), 0.34)
    characters_3d.set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.18)
    return mat


def make_card_face_mat(card_png_path: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(name="magic_card_face")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(card_png_path, check_existing=True)
    tex.extension = "CLIP"
    nt.links.new(coord.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    characters_3d.set_bsdf_input(bsdf, ("Roughness",), 0.24)
    characters_3d.set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.32)
    characters_3d.set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    # Bright self-illumination keeps 2D card artwork crisp and vibrant
    characters_3d.set_bsdf_input(bsdf, ("Emission Color", "Emission"), (1.0, 1.0, 1.0, 1.0))
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    elif "Emission" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission"])
    characters_3d.set_bsdf_input(bsdf, ("Emission Strength",), 0.52)
    return mat


def add_prim(kind: str, name: str, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), mat=None, parent=None, col=None, subsurf: int = 0):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.5, radius2=0.22, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif kind == "plane":
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    if subsurf > 0:
        characters_3d.add_subsurf(obj, subsurf)
    if parent is not None:
        obj.parent = parent
    if col is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
    return obj


def add_beveled_box(name: str, loc=(0, 0, 0), size=(1.0, 0.1, 1.0), bevel_width: float = 0.04, mat=None, parent=None, col=None):
    """Create a smooth beveled rounded box mesh."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_width, segments=4, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if col is not None:
        col.objects.link(obj)
    return obj


def build_curved_cyclorama(col, mat) -> bpy.types.Object:
    """Build a seamless curved pastel classroom backdrop arc."""
    bm = bmesh.new()
    radius = 8.8
    height = 7.5
    segs = 36
    rings = 8
    grid = []
    for ri in range(rings + 1):
        z = -0.2 + (ri / float(rings)) * height
        row = []
        for si in range(segs + 1):
            ang = math.radians(-115.0 + (si / float(segs)) * 230.0)
            x = radius * math.sin(ang)
            y = 1.6 + radius * math.cos(ang) - 5.2
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            bm.faces.new((grid[ri][si], grid[ri][si + 1], grid[ri + 1][si + 1], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("curved_cyclorama")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("curved_cyclorama", mesh)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    characters_3d.add_subsurf(obj, 1)
    col.objects.link(obj)
    return obj


def build_magic_board_card(card_png_path: str, col) -> bpy.types.Object:
    """Build a glossy 3D beveled Magic Board card with clean [0..1] front UV mapping."""
    root = bpy.data.objects.new("magic_board_card_root", None)
    col.objects.link(root)

    m_frame = make_mat("card_gold_frame", hex_rgba("#FFD65A"), roughness=0.18, subsurface=0.1, coat=0.8)
    m_back = make_mat("card_back_white", hex_rgba("#FFFDF7"), roughness=0.22, subsurface=0.15)
    m_face = make_card_face_mat(card_png_path)

    # Glossy beveled backing body
    add_beveled_box("card_backing", loc=(0, 0.015, 0), size=(1.52, 0.065, 1.52), bevel_width=0.028, mat=m_frame, parent=root, col=col)
    add_beveled_box("card_rim", loc=(0, 0.0, 0), size=(1.44, 0.072, 1.44), bevel_width=0.022, mat=m_back, parent=root, col=col)

    # Crisp UV-mapped front illustration plane slightly proud of backing
    bm = bmesh.new()
    hw, hh = 0.68, 0.68
    v0 = bm.verts.new((-hw, -0.039, -hh))
    v1 = bm.verts.new((hw, -0.039, -hh))
    v2 = bm.verts.new((hw, -0.039, hh))
    v3 = bm.verts.new((-hw, -0.039, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    f.loops[0][uv_layer].uv = (0.0, 0.0)
    f.loops[1][uv_layer].uv = (1.0, 0.0)
    f.loops[2][uv_layer].uv = (1.0, 1.0)
    f.loops[3][uv_layer].uv = (0.0, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("card_front_mesh")
    bm.to_mesh(mesh)
    bm.free()
    front = bpy.data.objects.new("card_front", mesh)
    front.data.materials.append(m_face)
    front.parent = root
    col.objects.link(front)

    return root


def build_classroom_props(col) -> None:
    """Add soft rounded classroom desks, pencil cups, ABC blocks, books, and bunting on the sides."""
    m_desk_l = make_mat("side_desk_l", hex_rgba("#A7E8BD"), roughness=0.28, subsurface=0.25)
    m_desk_r = make_mat("side_desk_r", hex_rgba("#FBCFE8"), roughness=0.28, subsurface=0.25)
    m_leg = make_mat("desk_wood", hex_rgba("#E0AF75"), roughness=0.35, subsurface=0.1)
    m_rug_out = make_mat("rug_out", hex_rgba("#DDD6FE"), roughness=0.55, subsurface=0.2)
    m_rug_in = make_mat("rug_in", hex_rgba("#FEF3C7"), roughness=0.55, subsurface=0.2)
    m_cup = make_mat("cup_sky", hex_rgba("#60A5FA"), roughness=0.22, subsurface=0.25)
    m_pot = make_mat("pot_terra", hex_rgba("#FDBA74"), roughness=0.32, subsurface=0.2)
    m_leaf = make_mat("plant_green", hex_rgba("#4ADE80"), roughness=0.28, subsurface=0.35)

    # Soft pastel circular classroom rug beneath the cast
    add_prim("cylinder", "classroom_rug_outer", (0.0, 0.05, 0.004), (4.5, 2.7, 0.008), mat=m_rug_out, col=col)
    add_prim("cylinder", "classroom_rug_inner", (0.0, 0.05, 0.007), (4.1, 2.3, 0.008), mat=m_rug_in, col=col)

    # Left & Right rounded side tables with rounded props (kept clear of character silhouettes)
    for side, dx, dy, dmat in [("L", -2.75, 0.95, m_desk_l), ("R", 2.75, 0.95, m_desk_r)]:
        add_beveled_box(f"side_table_{side}", (dx, dy, 0.56), (1.05, 0.68, 0.08), bevel_width=0.03, mat=dmat, col=col)
        for lx, ly in [(-0.38, -0.22), (0.38, -0.22), (-0.38, 0.22), (0.38, 0.22)]:
            add_prim("cylinder", f"table_leg_{side}_{lx}_{ly}", (dx + lx, dy + ly, 0.27), (0.065, 0.065, 0.54), mat=m_leg, col=col)

    # Left table: rounded pencil cup + pastel pencils + stacked books
    add_prim("cylinder", "pencil_cup", (-2.60, 0.88, 0.68), (0.14, 0.14, 0.18), mat=m_cup, col=col, subsurf=1)
    for pi, (px, pcol) in enumerate([(-2.63, "#F43F5E"), (-2.57, "#FACC15"), (-2.60, "#22C55E")]):
        add_prim("cylinder", f"cup_pencil_{pi}", (px, 0.88, 0.79), (0.025, 0.025, 0.16), rot=(0.12 * (pi - 1), 0.15 * (pi - 1), 0), mat=make_mat(f"penc_{pi}", hex_rgba(pcol), 0.25, 0.2), col=col)
    for bi, (bz, bw, bcol) in enumerate([(0.635, 0.36, "#FB7185"), (0.695, 0.32, "#38BDF8"), (0.750, 0.28, "#FACC15")]):
        add_beveled_box(f"book_{bi}", (-2.95, 0.96, bz), (bw, 0.26, 0.055), bevel_width=0.014, mat=make_mat(f"book_m_{bi}", hex_rgba(bcol), 0.28, 0.2), col=col)

    # Right table: rounded ABC toy blocks + cute potted plant
    for bi, (bx, bz, bcol) in enumerate([(2.55, 0.68, "#F472B6"), (2.76, 0.68, "#60A5FA"), (2.65, 0.84, "#FACC15")]):
        add_beveled_box(f"abc_block_{bi}", (bx, 0.88, bz), (0.16, 0.16, 0.16), bevel_width=0.024, mat=make_mat(f"blk_m_{bi}", hex_rgba(bcol), 0.25, 0.3), col=col)
    add_prim("cylinder", "plant_pot", (3.00, 0.98, 0.69), (0.18, 0.18, 0.20), mat=m_pot, col=col, subsurf=1)
    for li, (lx, ly, lz) in enumerate([(0, 0, 0.86), (-0.07, -0.04, 0.83), (0.07, 0.03, 0.84), (0.0, 0.06, 0.82)]):
        add_prim("sphere", f"plant_leaf_{li}", (3.00 + lx, 0.98 + ly, lz), (0.14, 0.14, 0.12), mat=m_leaf, col=col, subsurf=1)

    # Pastel bunting garland high above the Magic Board
    bunting_cols = ["#FB7185", "#FACC15", "#4ADE80", "#38BDF8", "#A78BFA", "#FB923C", "#F472B6", "#34D399", "#FBBF24"]
    for i, bcol in enumerate(bunting_cols):
        u = (i - (len(bunting_cols) - 1) * 0.5) * 0.54
        z_sag = 3.65 - 0.18 * (1.0 - (u / 2.6) ** 2)
        add_prim(
            "cone",
            f"bunting_{i}",
            (u, 2.02, z_sag),
            (0.24, 0.06, 0.28),
            rot=(math.pi, 0, 0),
            mat=make_mat(f"bunt_m_{i}", hex_rgba(bcol), 0.28, 0.25),
            col=col,
            subsurf=1,
        )


def build_classroom_stage(col, active_letter: str, card_png_path: str) -> dict:
    """Build curved pastel classroom backdrop, glowing Magic Board, 3D extruded letter, beveled card, and 3-pt warm studio lighting."""
    m_floor = make_checker_floor_mat()
    m_wall = make_mat("sky_cyclorama", hex_rgba("#B2DFFF"), roughness=0.62, subsurface=0.0)
    m_trim = make_mat("wall_baseboard", hex_rgba("#FFF4DB"), roughness=0.40, subsurface=0.1)
    m_board = make_mat("magic_board", hex_rgba("#16523C"), roughness=0.35, subsurface=0.0, emission=0.06)
    m_frame = make_mat("board_frame", hex_rgba("#D69854"), roughness=0.32, subsurface=0.05)
    m_glow_rim = make_mat("board_glow_rim", hex_rgba("#FFE875"), roughness=0.15, emission=1.15)
    m_letter = make_mat("board_letter", hex_rgba("#FFE135"), roughness=0.16, subsurface=0.05, coat=0.7, emission=0.45)

    # Checkered warm cream floor
    add_prim("plane", "classroom_floor", (0, 0, 0), (26, 26, 1), mat=m_floor, col=col)

    # Curved pastel sky-blue cyclorama backdrop
    build_curved_cyclorama(col, m_wall)
    # Soft pastel wall wainscoting/baseboard band
    add_prim("cube", "wall_trim_back", (0, 3.65, 0.35), (14.0, 0.20, 0.72), mat=m_trim, col=col)

    # Glowing Magic Board with rounded beveled wooden frame
    add_beveled_box("board_frame", (0.0, 2.15, 2.08), (4.85, 0.16, 2.38), bevel_width=0.045, mat=m_frame, col=col)
    add_beveled_box("board_glow_strip", (0.0, 2.09, 2.08), (4.54, 0.08, 2.08), bevel_width=0.02, mat=m_glow_rim, col=col)
    add_beveled_box("board_surface", (0.0, 2.06, 2.08), (4.42, 0.06, 1.96), bevel_width=0.015, mat=m_board, col=col)
    add_beveled_box("board_tray", (0.0, 1.98, 0.90), (4.50, 0.24, 0.08), bevel_width=0.02, mat=m_frame, col=col)

    # Colorful chalk sticks on tray
    for cx, ccol in [(-0.8, "#FFFFFF"), (-0.55, "#FDE047"), (0.6, "#F472B6"), (0.85, "#38BDF8")]:
        add_prim("cylinder", f"chalk_{cx}", (cx, 1.94, 0.955), (0.032, 0.032, 0.14), rot=(0, math.pi / 2, 0.15), mat=make_mat(f"chk_{cx}", hex_rgba(ccol), 0.5), col=col)

    build_classroom_props(col)

    # 3D Extruded active letter on the left side of the Magic Board
    bpy.ops.object.text_add(location=(-0.98, 1.88, 1.65), rotation=(math.pi / 2, 0, 0))
    txt = bpy.context.active_object
    txt.name = "board_active_letter"
    txt.data.body = active_letter
    txt.data.size = 1.28 if len(active_letter) == 1 else 0.85
    txt.data.extrude = 0.08
    txt.data.bevel_depth = 0.024
    txt.data.bevel_resolution = 3
    txt.data.align_x = "CENTER"
    txt.data.materials.append(m_letter)
    for c in list(txt.users_collection):
        c.objects.unlink(txt)
    col.objects.link(txt)

    # Glossy 3D beveled Magic Board Card on the right side of the Magic Board
    card_obj = build_magic_board_card(card_png_path, col)
    card_obj.location = Vector((0.76, 1.86, 2.08))

    # World sky ambiance
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.82, 0.92, 1.0, 1.0)
        bg.inputs[1].default_value = 0.72

    # Soft 3-point warm studio lighting:
    # 1) 45-degree warm SUN key light
    bpy.ops.object.light_add(type="SUN", location=(3.5, -5.0, 7.2), rotation=(math.radians(45), 0, math.radians(24)))
    key_light = bpy.context.active_object
    key_light.name = "key_sun_45"
    key_light.data.energy = 2.8
    key_light.data.color = (1.0, 0.97, 0.92)
    key_light.data.angle = math.radians(12.0)

    # 2) Warm fill AREA light
    bpy.ops.object.light_add(type="AREA", location=(-4.2, -4.6, 3.0), rotation=(math.radians(66), 0, math.radians(-36)))
    warm_fill = bpy.context.active_object
    warm_fill.name = "warm_fill_area"
    warm_fill.data.energy = 130.0
    warm_fill.data.size = 5.0
    warm_fill.data.color = (1.0, 0.91, 0.80)
    warm_fill.data.use_shadow = False

    # 3) Bright pastel rim AREA light
    bpy.ops.object.light_add(type="AREA", location=(0.4, 3.6, 4.4), rotation=(math.radians(-56), 0, 0))
    pastel_rim = bpy.context.active_object
    pastel_rim.name = "pastel_rim_area"
    pastel_rim.data.energy = 220.0
    pastel_rim.data.size = 5.5
    pastel_rim.data.color = (0.74, 0.92, 1.0)
    pastel_rim.data.use_shadow = False

    # Soft front bounce fill so faces & eyes are bright and crisp
    bpy.ops.object.light_add(type="AREA", location=(0.0, -5.2, 1.3), rotation=(math.radians(82), 0, 0))
    front_bounce = bpy.context.active_object
    front_bounce.name = "front_bounce_area"
    front_bounce.data.energy = 40.0
    front_bounce.data.size = 4.5
    front_bounce.data.color = (1.0, 0.98, 0.95)
    front_bounce.data.use_shadow = False

    return {"letter_obj": txt, "card_obj": card_obj}


def build_sparkle_burst(col) -> list[bpy.types.Object]:
    m_sp = make_mat("golden_sparkle", hex_rgba("#FFE135"), roughness=0.12, subsurface=0.0, emission=2.2)
    sparkles = []
    for i in range(10):
        sp = add_prim("sphere", f"sparkle_{i}", (0.0, 1.65, 2.08), (0.0, 0.0, 0.0), mat=m_sp, col=col)
        sparkles.append(sp)
    return sparkles


def configure_cycles_cuda(scene, samples: int) -> None:
    """Configure CYCLES on NVIDIA CUDA GPU with OpenImageDenoise (falls back safely to CPU if no CUDA GPU)."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    avail_types = [item.identifier for item in prefs.bl_rna.properties["compute_device_type"].enum_items]

    used_gpu = False
    if "CUDA" in avail_types:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        gpu_names = []
        for dev in prefs.devices:
            if dev.type == "CUDA":
                dev.use = True
                gpu_names.append(dev.name)
            else:
                dev.use = False
        if gpu_names:
            scene.cycles.device = "GPU"
            used_gpu = True
            print(f"CYCLES CUDA GPU enabled: {', '.join(gpu_names)}", flush=True)

    if not used_gpu:
        scene.cycles.device = "CPU"
        print("CYCLES CUDA GPU not found in this environment; using CPU fallback.", flush=True)

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = 4.0

    denoiser_items = [item.identifier for item in scene.cycles.bl_rna.properties["denoiser"].enum_items]
    if "OPENIMAGEDENOISE" in denoiser_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        scene.cycles.use_denoising = bool(getattr(bpy.app.build_options, "cycles_openimagedenoise", False))


def configure_render(scene, width: int, height: int, fps: int, samples: int, engine_choice: str) -> None:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15

    # Vibrant Pixar pastel color management
    try:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
        scene.view_settings.exposure = 0.05
    except Exception:
        pass

    if engine_choice == "eevee":
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except Exception:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        ee = scene.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = samples
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = True
        if hasattr(ee, "gtao_distance"):
            ee.gtao_distance = 0.35
        if hasattr(ee, "use_soft_shadows"):
            ee.use_soft_shadows = True
        if hasattr(ee, "use_bloom"):
            ee.use_bloom = True
            ee.bloom_intensity = 0.045
            ee.bloom_threshold = 1.05
            ee.bloom_radius = 5.5
    else:
        configure_cycles_cuda(scene, samples)


def resolve_scene(scenes: list[dict], selector: str) -> dict:
    sel = selector.strip()
    if sel.isdigit():
        sid = int(sel)
        for sc in scenes:
            if int(sc["id"]) == sid:
                return sc
    for sc in scenes:
        if sc["scene_key"].lower() == sel.lower() or sc["letter"].lower() == sel.lower():
            return sc
    raise ValueError(f"Unknown scene selector '{selector}'. Use intro, A..Z, finale, or 0..27.")


def resolve_card_path(sc: dict, cards_dir: str) -> str:
    skey = sc["scene_key"]
    if len(skey) == 1 and skey.isalpha():
        cand = os.path.join(cards_dir, f"card_{skey.upper()}.png")
        if os.path.exists(cand):
            return cand
    return os.path.join(cards_dir, "card_AZ.png")


def render_single_scene(sc: dict, data: dict, timeline: dict, args) -> str:
    chunk_mp4 = os.path.join(args.out_dir, sc["chunk_filename"])
    if args.skip_existing and os.path.exists(chunk_mp4) and os.path.getsize(chunk_mp4) > 10240:
        print(f"Skipping existing {sc['chunk_filename']} -> {chunk_mp4}", flush=True)
        return chunk_mp4

    cards_dir = os.path.join(SCRIPT_DIR, "assets", "cards")
    if not os.path.exists(os.path.join(cards_dir, "card_A.png")):
        subprocess.run(["python3", os.path.join(SCRIPT_DIR, "generate_cards.py")], check=True)

    clear_scene()
    scene = bpy.context.scene
    col = scene.collection

    meta = data["meta"]
    fps = int(args.fps or meta.get("fps", 24))
    bpm = float(meta.get("bpm", 125.0))
    beat_hz = bpm / 60.0

    sid = int(sc["id"])
    start_sec = float(sc["start_sec"])
    dur_sec = float(sc["duration_sec"])
    target_frames = int(round(dur_sec * fps))
    if int(args.chunk_frames) > 0:
        num_frames = min(target_frames, int(args.chunk_frames))
    else:
        # Short 2-to-3s seamless character loops (48 frames for A-Z, 72 frames for intro/finale)
        num_frames = 72 if sc["scene_key"] in ("intro", "finale") else 48
        num_frames = min(target_frames, num_frames)
    if args.max_frames > 0:
        num_frames = min(num_frames, args.max_frames)

    timeline_fps = int(timeline.get("fps", 24))
    global_start_tl = int(round(start_sec * timeline_fps))
    global_end_tl = int(round((start_sec + dur_sec) * timeline_fps))

    card_png = resolve_card_path(sc, cards_dir)
    stage = build_classroom_stage(col, sc["hud"], card_png)
    letter_obj = stage["letter_obj"]
    card_obj = stage["card_obj"]

    # Build all 4 Subsurf-2 clay-shaded cast characters from the attached character sheets
    tex_dir = os.path.join(SCRIPT_DIR, "assets", "textures")
    cast_cfg = data["cast"]
    rigs = {}
    base_positions = {
        "pop": (-1.62, 0.72, 0.0),
        "boy": (-0.72, -0.38, 0.0),
        "mia": (0.28, -0.45, 0.0),
        "pip": (1.32, -0.35, 0.0),
    }
    base_yaw = {
        "pop": math.radians(-14.0),
        "boy": math.radians(-8.0),
        "mia": math.radians(2.0),
        "pip": math.radians(12.0),
    }
    if sc["scene_key"] == "finale":
        base_positions = {
            "pop": (-1.50, 0.15, 0.0),
            "boy": (-0.52, -0.25, 0.0),
            "mia": (0.48, -0.25, 0.0),
            "pip": (1.45, 0.05, 0.0),
        }

    for cid in ("pop", "boy", "mia", "pip"):
        rig = characters_3d.build_character_rig(cid, cast_cfg[cid], col, tex_dir)
        rig["base_pos"] = base_positions[cid]
        rig["root"].location = Vector(base_positions[cid])
        rig["root"].rotation_euler = (0.0, 0.0, base_yaw[cid])
        rigs[cid] = rig

    sparkles = build_sparkle_burst(col)
    finale_items = props_3d.build_finale_confetti_and_letters(col) if sc["scene_key"] == "finale" else []

    # Camera setup (frames Magic Board card + 3D letter above, full characters cleanly above caption zone)
    bpy.ops.object.camera_add(location=(0.0, -5.25, 1.52))
    cam = bpy.context.active_object
    cam.data.lens = 36.0
    scene.camera = cam

    configure_render(scene, args.width, args.height, fps, args.samples, args.engine)

    scene_frames_dir = os.path.join(args.frames_dir, f"scene_{sid:02d}")
    os.makedirs(scene_frames_dir, exist_ok=True)

    lipsync = timeline.get("lipsync", {})
    total_lip_frames = len(lipsync.get("pop", []))

    pop_beat_frame = 2
    pop_scale_frames = 10
    intro_frames = min(12, max(4, num_frames // 4))
    loop_len = max(1, num_frames - intro_frames)

    if args.preview_frame > 0:
        frame_indices = [args.preview_frame]
    else:
        frame_indices = list(range(1, num_frames + 1))

    for lf in frame_indices:
        t = (lf - 1) / float(fps)
        # Periodic phase over loop_len starting at 0 on lf == intro_frames + 1 for a seamless loop
        phase = 2.0 * math.pi * ((lf - intro_frames - 1) / float(loop_len))
        prog = min(1.0, (lf - 1) / float(max(1, intro_frames - 1)))

        gf_tl = global_start_tl + int(round(((lf - 1) / float(max(1, num_frames - 1))) * max(1, global_end_tl - global_start_tl - 1)))

        # 1) Smooth Camera Blocking (always keeps Magic Board card + letter + full characters cleanly framed)
        cam_mode = sc["cam"]
        s_blend = prog * prog * (3.0 - 2.0 * prog)
        if cam_mode == "wide_classroom":
            cam_loc = Vector((0.0, -5.35 + 0.16 * math.sin(phase), 1.54))
            cam_tgt = Vector((0.0, 0.45, 1.24))
        elif cam_mode == "wide_pullback":
            cam_loc = Vector((0.0, -4.85 - 0.65 * s_blend, 1.44 + 0.14 * s_blend))
            cam_tgt = Vector((0.0, 0.45, 1.24))
        elif cam_mode == "board_to_boy":
            cam_loc = Vector((0.0, -5.25, 1.54)).lerp(Vector((-0.45, -4.75, 1.44)), s_blend)
            cam_tgt = Vector((0.0, 0.55, 1.32)).lerp(Vector((-0.25, 0.25, 1.20)), s_blend)
        elif cam_mode == "board_to_girl":
            cam_loc = Vector((0.0, -5.25, 1.54)).lerp(Vector((0.20, -4.65, 1.44)), s_blend)
            cam_tgt = Vector((0.0, 0.55, 1.32)).lerp(Vector((0.15, 0.25, 1.20)), s_blend)
        elif cam_mode == "board_to_hen":
            cam_loc = Vector((0.0, -5.25, 1.54)).lerp(Vector((0.65, -4.75, 1.42)), s_blend)
            cam_tgt = Vector((0.0, 0.55, 1.32)).lerp(Vector((0.40, 0.25, 1.20)), s_blend)
        else:  # board_to_trio
            cam_loc = Vector((0.0, -5.25, 1.54)).lerp(Vector((0.0, -5.05, 1.48)), s_blend)
            cam_tgt = Vector((0.0, 0.55, 1.32)).lerp(Vector((0.0, 0.35, 1.22)), s_blend)

        cam.location = cam_loc
        cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

        # 2) Cast Dance, Point, Bounce & RMS Lip-Sync Animation (synced to 125 BPM)
        anim_tag = sc["anim"]
        for idx, (cid, rig) in enumerate(rigs.items()):
            bx, by, bz = rig["base_pos"]
            hop = abs(0.08 * math.sin(phase + idx * 0.45))
            if "group_jump_wave" in anim_tag:
                hop = abs(0.18 * math.sin(phase + idx * 0.35))
            elif "student_stomp_sync" in anim_tag and cid != "pop":
                hop = abs(0.11 * math.sin(phase * 2.0))
            elif "hen_hop_in_nest" in anim_tag and cid == "pip":
                hop = abs(0.15 * math.sin(phase * 2.0))
            elif "gallop_bounce" in anim_tag and cid != "pop":
                hop = abs(0.13 * math.sin(phase * 2.0 + idx * 0.3))

            rig["root"].location = Vector((bx, by, bz + hop))
            rig["head"].rotation_euler = (math.radians(4.5 * math.sin(phase)), 0, math.radians(6.5 * math.cos(phase)))

            # Playful leg bounce/march
            leg_sw = math.radians(16.0 * math.sin(phase + idx * 0.6))
            rig["leg_l"].rotation_euler = (leg_sw, 0.0, 0.0)
            rig["leg_r"].rotation_euler = (-leg_sw, 0.0, 0.0)

            if cid == "pop":
                # Teacher Pop points wand excitedly up-right toward the Magic Board & waves other paw
                if lf < 28:
                    tap = math.radians(-115 + 14 * math.sin(lf * 0.45))
                    rig["arm_r"].rotation_euler = (tap, math.radians(12), math.radians(34))
                else:
                    rig["arm_r"].rotation_euler = (math.radians(-105 + 10 * math.sin(phase)), math.radians(10), math.radians(30))
                rig["arm_l"].rotation_euler = (math.radians(-20 + 14 * math.cos(phase)), 0, math.radians(-18))
            else:
                if "student_raise_hand" in anim_tag or "group_jump_wave" in anim_tag or "student_cheer" in anim_tag:
                    rig["arm_r"].rotation_euler = (math.radians(-128 + 20 * math.sin(phase * 2.0)), 0, math.radians(-18))
                    rig["arm_l"].rotation_euler = (math.radians(-118 + 20 * math.cos(phase * 2.0)), 0, math.radians(18))
                elif "student_clap" in anim_tag:
                    clap = math.radians(22 * abs(math.sin(phase * 2.0)))
                    rig["arm_r"].rotation_euler = (math.radians(-65), clap, math.radians(-32))
                    rig["arm_l"].rotation_euler = (math.radians(-65), -clap, math.radians(32))
                elif "robot_dance_sync" in anim_tag and cid == "boy":
                    rig["arm_r"].rotation_euler = (math.radians(-92 if int(t * 2.1) % 2 == 0 else -32), 0, math.radians(-12))
                    rig["arm_l"].rotation_euler = (math.radians(-32 if int(t * 2.1) % 2 == 0 else -92), 0, math.radians(12))
                elif "hen_wing_drum" in anim_tag and cid == "pip":
                    rig["arm_l"].rotation_euler = (math.radians(-50 + 30 * math.sin(phase * 3.0)), 0, math.radians(25))
                    rig["arm_r"].rotation_euler = (math.radians(-50 - 30 * math.sin(phase * 3.0)), 0, math.radians(-25))
                elif "royal_wave" in anim_tag and cid == "mia":
                    rig["arm_r"].rotation_euler = (math.radians(-125), 0, math.radians(-24 + 16 * math.sin(phase * 2.0)))
                    rig["arm_l"].rotation_euler = (math.radians(-24), 0, math.radians(16))
                else:
                    rig["arm_r"].rotation_euler = (math.radians(-32 + 16 * math.sin(phase)), 0, math.radians(-16))
                    rig["arm_l"].rotation_euler = (math.radians(-32 + 16 * math.cos(phase)), 0, math.radians(16))

            # Audio-Driven Lip Sync: LowerJaw rotation from RMS envelope (0.0 when silent)
            rms = 0.0
            if cid in lipsync and 0 <= gf_tl < total_lip_frames:
                rms = float(lipsync[cid][gf_tl])
            rig["lower_jaw"].rotation_euler = (math.radians(26.0 * rms), 0.0, 0.0)

        # 3) Magic Board Card & 3D Extruded Letter Pop-Forward Physics
        if lf < pop_beat_frame:
            pop_sc = 0.01
            pop_fwd = 0.0
        elif lf < pop_beat_frame + pop_scale_frames:
            u = (lf - pop_beat_frame) / float(pop_scale_frames)
            pop_sc = (1.16 * (u / 0.6)) if u < 0.6 else (1.16 - 0.16 * ((u - 0.6) / 0.4))
            pop_fwd = 0.36 * u
        else:
            pop_sc = 1.0 + 0.03 * math.sin(phase)
            pop_fwd = 0.36 + 0.04 * math.sin(phase)

        bob_z = 0.045 * math.sin(phase)
        tilt_z = math.radians(3.5 * math.sin(phase))

        letter_obj.location = Vector((-1.02, 1.88 - pop_fwd, 1.66 + bob_z))
        letter_obj.scale = (pop_sc, pop_sc, pop_sc)
        letter_obj.rotation_euler = (math.pi / 2, 0.0, -tilt_z * 0.7)

        card_obj.location = Vector((0.76, 1.86 - pop_fwd, 2.10 + bob_z))
        card_obj.scale = (pop_sc, pop_sc, pop_sc)
        card_obj.rotation_euler = (math.radians(-4.0), 0.0, tilt_z)

        # Golden sparkles burst around the card when it pops forward
        for si, sp in enumerate(sparkles):
            if pop_beat_frame <= lf < pop_beat_frame + 16:
                u = (lf - pop_beat_frame) / 16.0
                ang = si * (2.0 * math.pi / len(sparkles))
                r = 0.35 + 1.05 * u
                sp.location = Vector((0.76 + r * math.cos(ang), 1.50, 2.10 + r * math.sin(ang)))
                s_sc = 0.13 * (1.0 - u)
                sp.scale = (s_sc, s_sc, s_sc)
            else:
                sp.scale = (0.0, 0.0, 0.0)

        # Finale falling 3D A-Z letters & confetti (periodic over loop_len)
        for fi in finale_items:
            u_f = ((lf - intro_frames - 1) % loop_len) / float(loop_len)
            z_cur = fi["z0"] - (u_f * 5.2)
            while z_cur < 0.15:
                z_cur += 5.2
            fi["obj"].location = Vector((fi["x0"], fi["y0"], z_cur))
            fi["obj"].rotation_euler = (math.pi / 2, 0.0, 2.0 * math.pi * u_f * (1 if fi["spin"] >= 0 else -1))
            bs = fi["base_scale"]
            fi["obj"].scale = (bs, bs, bs)

        frame_path = os.path.join(scene_frames_dir, f"frame_{lf:04d}.png")
        if args.skip_existing and os.path.exists(frame_path) and os.path.getsize(frame_path) > 10240:
            print(f"[{sc['scene_key']}] frame {lf}/{num_frames} (cached)", flush=True)
            continue
        print(f"[{sc['scene_key']}] rendering frame {lf}/{num_frames} -> {frame_path}", flush=True)
        scene.render.filepath = frame_path
        bpy.ops.render.render(write_still=True)

    # If previewing 1 frame only (--preview-out), copy that frame and return without encoding video
    if args.preview_out:
        src_idx = args.preview_frame if args.preview_frame > 0 else 1
        first_frame = os.path.join(scene_frames_dir, f"frame_{src_idx:04d}.png")
        if os.path.exists(first_frame):
            os.makedirs(os.path.dirname(os.path.abspath(args.preview_out)), exist_ok=True)
            shutil.copyfile(first_frame, args.preview_out)
            print(f"Saved preview frame -> {args.preview_out}", flush=True)
        return args.preview_out

    # Encode the 2-3s (48-72 frame) clip seg_XX.mp4; assemble_video.py loops it to full scene audio length
    os.makedirs(args.out_dir, exist_ok=True)
    seq_txt = os.path.join(scene_frames_dir, "frames_seq.txt")
    frame_dur = 1.0 / float(fps)
    seq_indices = list(range(1, num_frames + 1))

    with open(seq_txt, "w", encoding="utf-8") as sf:
        for f_idx in seq_indices:
            fp = os.path.abspath(os.path.join(scene_frames_dir, f"frame_{f_idx:04d}.png"))
            sf.write(f"file '{fp}'\n")
            sf.write(f"duration {frame_dur:.6f}\n")
        last_fp = os.path.abspath(os.path.join(scene_frames_dir, f"frame_{seq_indices[-1]:04d}.png"))
        sf.write(f"file '{last_fp}'\n")

    ff_cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", seq_txt,
        "-vsync", "cfr", "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
        chunk_mp4,
    ]
    subprocess.run(ff_cmd, check=True)
    shutil.rmtree(scene_frames_dir, ignore_errors=True)
    print(f"Rendered {sc['chunk_filename']} ({num_frames} unique frames @ {fps}fps) -> {chunk_mp4}", flush=True)
    return chunk_mp4


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="1080p Blender CYCLES CUDA renderer for Pip & Pop A-Z.")
    parser.add_argument("--data", default=os.path.join(SCRIPT_DIR, "alphabet_data.json"))
    parser.add_argument("--timeline", default=os.path.join(SCRIPT_DIR, "output/audio/timeline.json"))
    parser.add_argument("--scene", required=True, help="Scene key: intro, A..Z, finale, 0..27, or all")
    parser.add_argument("--out-dir", default=os.path.join(SCRIPT_DIR, "output/chunks"))
    parser.add_argument("--frames-dir", default=os.path.join(SCRIPT_DIR, "output/frames"))
    parser.add_argument("--audio-dir", default=os.path.join(SCRIPT_DIR, "output/audio/scenes"))
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--chunk-frames", type=int, default=0, help="0 uses 48 frames (2s) for A-Z and 72 frames (3s) for intro/finale")
    parser.add_argument("--engine", choices=["cycles", "eevee"], default="cycles")
    parser.add_argument("--max-frames", type=int, default=0)
    parser.add_argument("--preview-frame", type=int, default=0, help="Render a single specific frame index (e.g. 18)")
    parser.add_argument("--preview-out", default="")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args(argv)

    with open(args.data, "r", encoding="utf-8") as f:
        data = json.load(f)
    if os.path.exists(args.timeline):
        with open(args.timeline, "r", encoding="utf-8") as f:
            timeline = json.load(f)
    else:
        timeline = {"phrases": [], "lipsync": {}}

    scenes = data["scenes"]
    targets = scenes if args.scene.lower() == "all" else [resolve_scene(scenes, args.scene)]
    for sc in targets:
        render_single_scene(sc, data, timeline, args)


if __name__ == "__main__":
    main()
