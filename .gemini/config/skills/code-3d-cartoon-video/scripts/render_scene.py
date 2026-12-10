#!/usr/bin/env python3
"""Headless Blender 4.0+ 3D renderer pulling the saved Mia, Boy (Leo), Pop, and Pip channel assets."""

import argparse
import ctypes.util
import json
import math
import os
import sys
import bpy
from mathutils import Euler, Vector


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_rgba(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.55, subsurface: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if subsurface > 0.0:
            for key in ("Subsurface Weight", "Subsurface"):
                if key in bsdf.inputs:
                    bsdf.inputs[key].default_value = subsurface
    return mat


def make_polka_mat(name: str, bg_rgba, dot_rgba):
    """Procedural pink-with-white-polka-dots shader matching Mia's dress."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexVoronoi")
    tex.inputs["Scale"].default_value = 9.0
    tex.inputs["Randomness"].default_value = 0.15
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = dot_rgba
    ramp.color_ramp.elements[1].position = 0.25
    ramp.color_ramp.elements[1].color = bg_rgba
    nt.links.new(tex.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    return mat


def make_stripe_mat(name: str, col_a, col_b):
    """Procedural horizontal striped shader matching Leo's blue-white t-shirt."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 7.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = col_b
    nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.65
    return mat


def add_prim(kind: str, name: str, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), mat=None, parent=None, col=None):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.5, radius2=0.28, depth=1.0, location=loc, rotation=rot)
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
    if parent is not None:
        obj.parent = parent
    if col is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
    return obj


def attach_toothbrush(arm_obj, prefix: str, col) -> None:
    m_handle = make_mat(f"{prefix}_tb_h", (0.12, 0.68, 0.96, 1.0), roughness=0.3)
    m_bristle = make_mat(f"{prefix}_tb_b", (0.98, 0.98, 0.98, 1.0), roughness=0.5)
    add_prim("cube", f"{prefix}_tb_handle", (0.0, -0.14, -0.22), (0.04, 0.28, 0.03), mat=m_handle, parent=arm_obj, col=col)
    add_prim("cube", f"{prefix}_tb_head", (0.0, -0.26, -0.20), (0.045, 0.08, 0.04), mat=m_bristle, parent=arm_obj, col=col)


def build_channel_rig(cid: str, cfg: dict, col) -> dict:
    """Build exact 3D procedural character rig matching Mia, Boy (Leo), Pop, or Pip sheet."""
    colors = cfg["rig_colors"]
    root = bpy.data.objects.new(f"cast_{cid}", None)
    col.objects.link(root)

    pelvis = bpy.data.objects.new(f"{cid}_pelvis", None)
    pelvis.location = (0, 0, 0.62)
    col.objects.link(pelvis)
    pelvis.parent = root

    m_white = make_mat(f"{cid}_white", (0.95, 0.95, 0.95, 1.0), roughness=0.25)
    m_black = make_mat(f"{cid}_black", (0.015, 0.015, 0.015, 1.0), roughness=0.15)
    m_mouth = make_mat(f"{cid}_mouth", (0.45, 0.06, 0.08, 1.0), roughness=0.4)

    if cid == "pip":
        m_feather = make_mat(f"{cid}_feat", hex_rgba(colors["feathers"]), roughness=0.75, subsurface=0.18)
        m_beak = make_mat(f"{cid}_beak", hex_rgba(colors["beak_feet"]), roughness=0.4)
        m_eye_iris = make_mat(f"{cid}_iris", hex_rgba(colors["eyes"]), roughness=0.15)
        m_cap_r = make_mat(f"{cid}_cap_r", hex_rgba(colors["cap_crown"]), roughness=0.65)
        m_cap_b = make_mat(f"{cid}_cap_b", hex_rgba(colors["cap_visor"]), roughness=0.65)

        add_prim("sphere", f"{cid}_body", (0, 0, 0.08), (0.56, 0.52, 0.56), mat=m_feather, parent=pelvis, col=col)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.12, 0, -0.26), (0.06, 0.06, 0.24), mat=m_beak, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.12, 0, -0.26), (0.06, 0.06, 0.24), mat=m_beak, parent=pelvis, col=col)
        arm_l = add_prim("sphere", f"{cid}_wingL", (-0.30, 0, 0.12), (0.16, 0.22, 0.28), mat=m_feather, parent=pelvis, col=col)
        arm_r = add_prim("sphere", f"{cid}_wingR", (0.30, 0, 0.12), (0.16, 0.22, 0.28), mat=m_feather, parent=pelvis, col=col)
        attach_toothbrush(arm_r, cid, col)

        head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
        head_pivot.location = (0, 0, 0.52)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis
        add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.54, 0.50, 0.52), mat=m_feather, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_cap", (0, 0.02, 0.20), (0.52, 0.50, 0.26), mat=m_cap_r, parent=head_pivot, col=col)
        add_prim("cylinder", f"{cid}_visor", (0, -0.22, 0.12), (0.44, 0.26, 0.04), mat=m_cap_b, parent=head_pivot, col=col)
        for ex, side in [(-0.12, "L"), (0.12, "R")]:
            add_prim("sphere", f"{cid}_ew{side}", (ex, -0.23, 0.02), (0.11, 0.05, 0.12), mat=m_white, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_ir{side}", (ex, -0.25, 0.02), (0.075, 0.04, 0.085), mat=m_eye_iris, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_pu{side}", (ex, -0.26, 0.02), (0.045, 0.03, 0.05), mat=m_black, parent=head_pivot, col=col)
        mouth = add_prim("cone", f"{cid}_beak", (0, -0.26, -0.07), (0.14, 0.14, 0.12), rot=(-math.pi / 2, 0, 0), mat=m_beak, parent=head_pivot, col=col)
        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "mouth": mouth}

    if cid == "pop":
        m_fur = make_mat(f"{cid}_fur", hex_rgba(colors["fur"]), roughness=0.82, subsurface=0.14)
        m_muz = make_mat(f"{cid}_muz", hex_rgba(colors["muzzle"]), roughness=0.75)
        m_shirt = make_mat(f"{cid}_shirt", hex_rgba(colors["shirt"]), roughness=0.7)
        m_over = make_mat(f"{cid}_over", hex_rgba(colors["overalls"]), roughness=0.72)

        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.13, 0, -0.24), (0.18, 0.18, 0.34), mat=m_over, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.13, 0, -0.24), (0.18, 0.18, 0.34), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_torso", (0, 0, 0.12), (0.50, 0.42, 0.50), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shirt_top", (0, 0, 0.25), (0.44, 0.36, 0.22), mat=m_shirt, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_tail", (0, 0.22, -0.02), (0.14, 0.14, 0.14), mat=m_fur, parent=pelvis, col=col)
        arm_l = add_prim("cylinder", f"{cid}_armL", (-0.30, 0, 0.16), (0.14, 0.14, 0.36), mat=m_fur, parent=pelvis, col=col)
        arm_r = add_prim("cylinder", f"{cid}_armR", (0.30, 0, 0.16), (0.14, 0.14, 0.36), mat=m_fur, parent=pelvis, col=col)
        attach_toothbrush(arm_r, cid, col)

        head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
        head_pivot.location = (0, 0, 0.58)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis
        add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.56, 0.50, 0.52), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_earL", (-0.22, 0, 0.22), (0.18, 0.12, 0.18), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_earR", (0.22, 0, 0.22), (0.18, 0.12, 0.18), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_muzzle", (0, -0.22, -0.06), (0.22, 0.16, 0.16), mat=m_muz, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_nose", (0, -0.29, -0.02), (0.08, 0.06, 0.06), mat=m_black, parent=head_pivot, col=col)
        for ex, side in [(-0.11, "L"), (0.11, "R")]:
            add_prim("sphere", f"{cid}_ew{side}", (ex, -0.23, 0.05), (0.09, 0.05, 0.10), mat=m_white, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_pu{side}", (ex, -0.25, 0.05), (0.06, 0.04, 0.07), mat=m_black, parent=head_pivot, col=col)
        mouth = add_prim("sphere", f"{cid}_mouth", (0, -0.27, -0.11), (0.11, 0.05, 0.03), mat=m_mouth, parent=head_pivot, col=col)
        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "mouth": mouth}

    # Human toddlers: Mia & Boy (Leo)
    m_skin = make_mat(f"{cid}_skin", hex_rgba(colors["skin"]), roughness=0.45, subsurface=0.22)
    m_hair = make_mat(f"{cid}_hair", hex_rgba(colors["hair"]), roughness=0.75)
    m_iris = make_mat(f"{cid}_iris", hex_rgba(colors["eyes"]), roughness=0.15)

    if cid == "mia":
        m_body = make_polka_mat("mia_polka", hex_rgba(colors["dress"]), (0.98, 0.98, 0.98, 1.0))
        m_shoe = make_mat("mia_shoe", hex_rgba(colors["shoes"]), roughness=0.35)
        m_band = make_mat("mia_band", hex_rgba(colors["hair_ties"]), roughness=0.4)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.10, 0, -0.26), (0.11, 0.11, 0.36), mat=m_skin, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.10, 0, -0.26), (0.11, 0.11, 0.36), mat=m_skin, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shoeL", (0, -0.03, -0.18), (0.13, 0.19, 0.09), mat=m_shoe, parent=leg_l, col=col)
        add_prim("sphere", f"{cid}_shoeR", (0, -0.03, -0.18), (0.13, 0.19, 0.09), mat=m_shoe, parent=leg_r, col=col)
        add_prim("cone", f"{cid}_dress", (0, 0, 0.12), (0.50, 0.44, 0.52), mat=m_body, parent=pelvis, col=col)
        m_sleeve = make_mat("mia_sl", hex_rgba(colors["dress"]), roughness=0.55)
    else:
        m_shirt = make_stripe_mat("boy_stripe", hex_rgba(colors["shirt_a"]), hex_rgba(colors["shirt_b"]))
        m_over = make_mat("boy_over", hex_rgba(colors["overalls"]), roughness=0.65)
        m_shoe = make_mat("boy_shoe", hex_rgba(colors["shoes"]), roughness=0.4)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.11, 0, -0.26), (0.15, 0.15, 0.36), mat=m_over, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.11, 0, -0.26), (0.15, 0.15, 0.36), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shoeL", (0, -0.03, -0.18), (0.15, 0.21, 0.10), mat=m_shoe, parent=leg_l, col=col)
        add_prim("sphere", f"{cid}_shoeR", (0, -0.03, -0.18), (0.15, 0.21, 0.10), mat=m_shoe, parent=leg_r, col=col)
        add_prim("cylinder", f"{cid}_overalls", (0, 0, 0.08), (0.40, 0.32, 0.42), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shirt", (0, 0, 0.24), (0.42, 0.34, 0.26), mat=m_shirt, parent=pelvis, col=col)
        m_sleeve = m_shirt

    arm_l = add_prim("cylinder", f"{cid}_armL", (-0.25, 0, 0.18), (0.10, 0.10, 0.34), mat=m_skin, parent=pelvis, col=col)
    arm_r = add_prim("cylinder", f"{cid}_armR", (0.25, 0, 0.18), (0.10, 0.10, 0.34), mat=m_skin, parent=pelvis, col=col)
    add_prim("sphere", f"{cid}_slL", (0, 0, 0.13), (0.13, 0.13, 0.13), mat=m_sleeve, parent=arm_l, col=col)
    add_prim("sphere", f"{cid}_slR", (0, 0, 0.13), (0.13, 0.13, 0.13), mat=m_sleeve, parent=arm_r, col=col)
    attach_toothbrush(arm_r, cid, col)

    head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
    head_pivot.location = (0, 0, 0.60)
    col.objects.link(head_pivot)
    head_pivot.parent = pelvis
    add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.50, 0.46, 0.50), mat=m_skin, parent=head_pivot, col=col)
    add_prim("sphere", f"{cid}_hair_cap", (0, 0.03, 0.08), (0.52, 0.48, 0.44), mat=m_hair, parent=head_pivot, col=col)
    if cid == "mia":
        for hx, side in [(-0.28, "L"), (0.28, "R")]:
            add_prim("sphere", f"{cid}_tie{side}", (hx * 0.85, 0.02, 0.18), (0.08, 0.08, 0.08), mat=m_band, parent=head_pivot, col=col)
            add_prim("cone", f"{cid}_tail{side}", (hx * 1.12, 0.03, 0.16), (0.18, 0.16, 0.26), rot=(0, math.radians(-40 if hx < 0 else 40), 0), mat=m_hair, parent=head_pivot, col=col)
    else:
        for cx, cz in [(-0.10, 0.26), (0.0, 0.28), (0.12, 0.25)]:
            add_prim("sphere", f"{cid}_curl_{cx}", (cx, -0.02, cz), (0.20, 0.20, 0.16), mat=m_hair, parent=head_pivot, col=col)

    for ex, side in [(-0.10, "L"), (0.10, "R")]:
        add_prim("sphere", f"{cid}_ew{side}", (ex, -0.21, 0.02), (0.09, 0.05, 0.10), mat=m_white, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_ir{side}", (ex, -0.23, 0.02), (0.06, 0.04, 0.07), mat=m_iris, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_pu{side}", (ex, -0.24, 0.02), (0.035, 0.03, 0.04), mat=m_black, parent=head_pivot, col=col)
    mouth = add_prim("sphere", f"{cid}_mouth", (0, -0.23, -0.10), (0.10, 0.04, 0.035), mat=m_mouth, parent=head_pivot, col=col)
    return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "mouth": mouth}


def build_sheet_plane_rig(cid: str, pose_path: str, col) -> dict:
    """Pull extracted PNG character pose from the saved channel sheet onto a 3D plane."""
    mat = bpy.data.materials.new(name=f"plane_mat_{cid}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(pose_path)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.6

    plane = add_prim("plane", f"sheet_plane_{cid}", (0, 0, 0.68), (1.05, 1.32, 1.0), rot=(math.pi / 2, 0, 0), mat=mat, col=col)
    return {"root": plane, "pelvis": plane}


def build_bathroom_stage(col) -> None:
    m_floor = make_mat("tile_floor", (0.78, 0.90, 0.98, 1.0), roughness=0.35)
    m_wall = make_mat("tile_wall", (0.98, 0.95, 0.84, 1.0), roughness=0.45)
    m_sink = make_mat("porcelain", (0.98, 0.99, 1.0, 1.0), roughness=0.15)
    m_mirror = make_mat("mirror_frame", (0.35, 0.72, 0.96, 1.0), roughness=0.3)
    add_prim("plane", "floor", (0, 0, 0), (16, 16, 1), mat=m_floor, col=col)
    add_prim("cube", "back_wall", (0, 2.2, 2.0), (12, 0.2, 4.2), mat=m_wall, col=col)
    add_prim("cube", "sink_counter", (0, 1.55, 0.42), (4.6, 0.8, 0.84), mat=m_sink, col=col)
    add_prim("cube", "mirror", (0, 2.05, 1.75), (3.8, 0.08, 1.4), mat=m_mirror, col=col)

    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.68, 0.86, 1.0, 1.0)
        bg.inputs[1].default_value = 0.9

    bpy.ops.object.light_add(type="SUN", location=(2, -5, 7), rotation=(math.radians(50), 0, math.radians(15)))
    bpy.context.active_object.data.energy = 3.2
    bpy.ops.object.light_add(type="AREA", location=(-3, -4, 3), rotation=(math.radians(65), 0, math.radians(-25)))
    fill = bpy.context.active_object
    fill.data.energy = 160.0
    fill.data.size = 4.0


def configure_render(scene, width: int, height: int, samples: int, engine_choice: str) -> None:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"
    use_eevee = engine_choice == "eevee" or (engine_choice == "auto" and ctypes.util.find_library("EGL") is not None)
    if use_eevee:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = samples
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.04
        scene.cycles.use_denoising = bool(getattr(bpy.app.build_options, "cycles_openimagedenoise", False))


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 3D cartoon video using saved channel character assets.")
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--mode", choices=["3d_rigs", "sheet_planes"], default="3d_rigs")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--engine", choices=["auto", "eevee", "cycles"], default="auto")
    parser.add_argument("--max-frames", type=int, default=0)
    args = parser.parse_args(argv)

    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(skill_dir, "assets", "characters.json"), "r", encoding="utf-8") as f:
        cast_manifest = json.load(f)["cast"]
    with open(args.timeline, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    clear_scene()
    scene = bpy.context.scene
    fps = int(timeline["fps"])
    bpm = float(timeline.get("bpm", 125.0))
    total_frames = int(timeline["total_frames"])
    if args.max_frames > 0:
        total_frames = min(total_frames, args.max_frames)

    col = scene.collection
    build_bathroom_stage(col)

    cast_ids = timeline.get("cast", ["mia", "boy", "pop", "pip"])
    slots = [(-1.55, 0.0), (-0.52, 0.25), (0.52, 0.25), (1.55, 0.0)]
    rigs = {}
    for idx, cid in enumerate(cast_ids):
        if cid not in cast_manifest:
            continue
        if args.mode == "sheet_planes":
            pose_png = os.path.join(skill_dir, cast_manifest[cid]["poses_dir"], "waving.png")
            rig = build_sheet_plane_rig(cid, pose_png, col)
        else:
            rig = build_channel_rig(cid, cast_manifest[cid], col)
        px, py = slots[idx % len(slots)]
        rig["base_pos"] = (px, py, 0.0 if args.mode == "3d_rigs" else 0.68)
        rig["root"].location = Vector(rig["base_pos"])
        rigs[cid] = rig

    bpy.ops.object.camera_add(location=(0.0, -4.6, 1.35))
    cam = bpy.context.active_object
    cam.rotation_euler = (Vector((0, 0.2, 0.85)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42.0
    scene.camera = cam

    configure_render(scene, args.width, args.height, args.samples, args.engine)

    # Map active speaker per frame
    speaker_at_frame = {}
    for ln in timeline["lines"]:
        for f in range(ln["start_frame"], ln["end_frame"] + 1):
            speaker_at_frame[f] = ln["speaker"]

    beat_hz = bpm / 60.0
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        phase = 2.0 * math.pi * beat_hz * t
        active_spk = speaker_at_frame.get(f)

        for idx, (cid, rig) in enumerate(rigs.items()):
            bx, by, bz = rig["base_pos"]
            # Sine-wave hop & kick choreography synced to 125 BPM
            hop = abs(0.10 * math.sin(phase + idx * 0.5))
            rig["root"].location = Vector((bx, by, bz + hop))
            if args.mode == "3d_rigs":
                rig["leg_l"].rotation_euler = (math.radians(24 * math.sin(phase + idx)), 0, 0)
                rig["leg_r"].rotation_euler = (math.radians(-24 * math.sin(phase + idx)), 0, 0)
                brush_swing = math.radians(-68 + 22 * math.sin(phase * 2.0))
                rig["arm_r"].rotation_euler = (brush_swing, 0, math.radians(-18))
                rig["arm_l"].rotation_euler = (math.radians(-15 + 12 * math.cos(phase)), 0, math.radians(15))
                rig["head"].rotation_euler = (math.radians(4 * math.sin(phase)), 0, math.radians(6 * math.cos(phase * 0.5)))
                mouth_open = 0.075 if active_spk == cid and (f % 4 < 2) else 0.025
                rig["mouth"].scale = (0.10, 0.04, mouth_open)

        scene.render.filepath = os.path.join(args.out_dir, f"frame_{f:05d}.png")
        bpy.ops.render.render(write_still=True)

    print(f"Rendered {total_frames} frames ({args.mode}) into {args.out_dir}")


if __name__ == "__main__":
    main()
