#!/usr/bin/env python3
"""Headless Blender 4.0+ BLENDER_EEVEE 3D renderer for Pip & Pop Learn A to Z (chunked per scene)."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Vector

import props_3d


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_rgba(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.25, subsurface: float = 0.0, emission: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if subsurface > 0.0:
            for key in ("Subsurface Weight", "Subsurface"):
                if key in bsdf.inputs:
                    bsdf.inputs[key].default_value = subsurface
        if emission > 0.0:
            for key in ("Emission Color", "Emission"):
                if key in bsdf.inputs:
                    bsdf.inputs[key].default_value = rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def make_polka_mat(name: str, bg_rgba, dot_rgba):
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
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = bg_rgba
    nt.links.new(tex.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.25
    for key in ("Subsurface Weight", "Subsurface"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.35
    return mat


def make_stripe_mat(name: str, col_a, col_b):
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
    bsdf.inputs["Roughness"].default_value = 0.25
    for key in ("Subsurface Weight", "Subsurface"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.35
    return mat


def make_checker_floor_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new(name="classroom_checker_floor")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 14.0
    chk.inputs["Color1"].default_value = hex_rgba("#FFF7E6")
    chk.inputs["Color2"].default_value = hex_rgba("#F2DFBA")
    nt.links.new(coord.outputs["Generated"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    return mat


def add_prim(kind: str, name: str, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), mat=None, parent=None, col=None):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.5, radius2=0.26, depth=1.0, location=loc, rotation=rot)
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


def build_character_rig(cid: str, cfg: dict, col) -> dict:
    """Build procedural 3D preschool clay-style rig (SSS=0.35, Roughness=0.25) with LowerJaw pivot."""
    colors = cfg["rig_colors"]
    root = bpy.data.objects.new(f"cast_{cid}", None)
    col.objects.link(root)

    pelvis = bpy.data.objects.new(f"{cid}_pelvis", None)
    pelvis.location = (0, 0, 0.62)
    col.objects.link(pelvis)
    pelvis.parent = root

    m_white = make_mat(f"{cid}_white", (0.96, 0.96, 0.96, 1.0), roughness=0.20, subsurface=0.10)
    m_black = make_mat(f"{cid}_black", (0.015, 0.015, 0.015, 1.0), roughness=0.15, subsurface=0.0)
    m_mouth = make_mat(f"{cid}_mouth", (0.55, 0.08, 0.12, 1.0), roughness=0.30, subsurface=0.20)

    if cid == "pip":
        m_feat = make_mat(f"{cid}_feat", hex_rgba(colors["feathers"]), roughness=0.25, subsurface=0.35)
        m_belly = make_mat(f"{cid}_belly", hex_rgba(colors["belly"]), roughness=0.25, subsurface=0.35)
        m_beak = make_mat(f"{cid}_beak", hex_rgba(colors["beak_feet"]), roughness=0.25, subsurface=0.35)
        m_iris = make_mat(f"{cid}_iris", hex_rgba(colors["eyes"]), roughness=0.15, subsurface=0.0)
        m_cap_r = make_mat(f"{cid}_cap_r", hex_rgba(colors["cap_crown"]), roughness=0.25, subsurface=0.35)
        m_cap_b = make_mat(f"{cid}_cap_b", hex_rgba(colors["cap_visor"]), roughness=0.25, subsurface=0.35)

        add_prim("sphere", f"{cid}_body", (0, 0, 0.08), (0.56, 0.52, 0.56), mat=m_feat, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_belly_patch", (0, -0.18, 0.06), (0.34, 0.22, 0.34), mat=m_belly, parent=pelvis, col=col)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.12, 0, -0.26), (0.06, 0.06, 0.24), mat=m_beak, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.12, 0, -0.26), (0.06, 0.06, 0.24), mat=m_beak, parent=pelvis, col=col)
        arm_l = add_prim("sphere", f"{cid}_wingL", (-0.31, 0, 0.12), (0.16, 0.22, 0.28), mat=m_feat, parent=pelvis, col=col)
        arm_r = add_prim("sphere", f"{cid}_wingR", (0.31, 0, 0.12), (0.16, 0.22, 0.28), mat=m_feat, parent=pelvis, col=col)

        head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
        head_pivot.location = (0, 0, 0.52)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis

        add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.54, 0.50, 0.52), mat=m_feat, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_cap", (0, 0.02, 0.20), (0.52, 0.50, 0.26), mat=m_cap_r, parent=head_pivot, col=col)
        add_prim("cylinder", f"{cid}_visor", (0, -0.22, 0.12), (0.44, 0.26, 0.04), mat=m_cap_b, parent=head_pivot, col=col)
        for ex, side in [(-0.12, "L"), (0.12, "R")]:
            add_prim("sphere", f"{cid}_ew{side}", (ex, -0.23, 0.03), (0.11, 0.05, 0.12), mat=m_white, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_ir{side}", (ex, -0.25, 0.03), (0.075, 0.04, 0.085), mat=m_iris, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_pu{side}", (ex, -0.26, 0.03), (0.045, 0.03, 0.05), mat=m_black, parent=head_pivot, col=col)

        # Upper beak + LowerJaw pivot for RMS lip-sync
        add_prim("cone", f"{cid}_upper_beak", (0, -0.27, -0.05), (0.14, 0.08, 0.12), rot=(-math.pi / 2, 0, 0), mat=m_beak, parent=head_pivot, col=col)
        lower_jaw = bpy.data.objects.new(f"{cid}_LowerJaw", None)
        lower_jaw.location = (0, -0.22, -0.08)
        col.objects.link(lower_jaw)
        lower_jaw.parent = head_pivot
        add_prim("cone", f"{cid}_lower_beak", (0, -0.05, -0.01), (0.11, 0.06, 0.10), rot=(-math.pi / 2, 0, 0), mat=m_beak, parent=lower_jaw, col=col)

        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}

    if cid == "pop":
        m_fur = make_mat(f"{cid}_fur", hex_rgba(colors["fur"]), roughness=0.25, subsurface=0.35)
        m_muz = make_mat(f"{cid}_muz", hex_rgba(colors["muzzle"]), roughness=0.25, subsurface=0.35)
        m_cheek = make_mat(f"{cid}_cheek", hex_rgba(colors["cheeks"]), roughness=0.25, subsurface=0.35)
        m_shirt = make_mat(f"{cid}_shirt", hex_rgba(colors["shirt"]), roughness=0.25, subsurface=0.35)
        m_over = make_mat(f"{cid}_over", hex_rgba(colors["overalls"]), roughness=0.25, subsurface=0.35)
        m_ptr = make_mat(f"{cid}_pointer", (0.58, 0.34, 0.12, 1.0), roughness=0.35, subsurface=0.0)

        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.13, 0, -0.26), (0.18, 0.18, 0.36), mat=m_over, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.13, 0, -0.26), (0.18, 0.18, 0.36), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_torso", (0, 0, 0.12), (0.52, 0.44, 0.52), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shirt_top", (0, 0, 0.25), (0.46, 0.38, 0.24), mat=m_shirt, parent=pelvis, col=col)
        arm_l = add_prim("cylinder", f"{cid}_armL", (-0.27, 0, 0.16), (0.13, 0.13, 0.36), mat=m_fur, parent=pelvis, col=col)
        arm_r = add_prim("cylinder", f"{cid}_armR", (0.27, 0, 0.16), (0.13, 0.13, 0.36), mat=m_fur, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_handL", (0, 0, -0.18), (0.14, 0.14, 0.14), mat=m_fur, parent=arm_l, col=col)
        add_prim("sphere", f"{cid}_handR", (0, 0, -0.18), (0.14, 0.14, 0.14), mat=m_fur, parent=arm_r, col=col)
        # Wooden teacher pointer attached to Pop's right hand
        add_prim("cylinder", f"{cid}_pointer_stick", (0.04, -0.22, -0.22), (0.025, 0.025, 0.65), rot=(1.1, 0, -0.2), mat=m_ptr, parent=arm_r, col=col)

        head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
        head_pivot.location = (0, 0, 0.60)
        col.objects.link(head_pivot)
        head_pivot.parent = pelvis
        add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.58, 0.52, 0.54), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_earL", (-0.23, 0, 0.23), (0.19, 0.12, 0.19), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_earR", (0.23, 0, 0.23), (0.19, 0.12, 0.19), mat=m_fur, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_muzzle", (0, -0.22, -0.05), (0.24, 0.16, 0.14), mat=m_muz, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_nose", (0, -0.30, -0.01), (0.08, 0.06, 0.06), mat=m_black, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_cheekL", (-0.17, -0.20, -0.04), (0.09, 0.04, 0.07), mat=m_cheek, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_cheekR", (0.17, -0.20, -0.04), (0.09, 0.04, 0.07), mat=m_cheek, parent=head_pivot, col=col)
        for ex, side in [(-0.11, "L"), (0.11, "R")]:
            add_prim("sphere", f"{cid}_ew{side}", (ex, -0.23, 0.06), (0.09, 0.05, 0.10), mat=m_white, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_pu{side}", (ex, -0.25, 0.06), (0.06, 0.04, 0.07), mat=m_black, parent=head_pivot, col=col)

        lower_jaw = bpy.data.objects.new(f"{cid}_LowerJaw", None)
        lower_jaw.location = (0, -0.21, -0.10)
        col.objects.link(lower_jaw)
        lower_jaw.parent = head_pivot
        add_prim("sphere", f"{cid}_jaw_chin", (0, -0.04, -0.02), (0.14, 0.10, 0.06), mat=m_muz, parent=lower_jaw, col=col)
        add_prim("sphere", f"{cid}_jaw_mouth", (0, -0.08, 0.0), (0.10, 0.04, 0.03), mat=m_mouth, parent=lower_jaw, col=col)

        return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}

    # Human toddlers: Leo (boy) and Mia (girl)
    m_skin = make_mat(f"{cid}_skin", hex_rgba(colors["skin"]), roughness=0.25, subsurface=0.35)
    m_hair = make_mat(f"{cid}_hair", hex_rgba(colors["hair"]), roughness=0.25, subsurface=0.35)
    m_iris = make_mat(f"{cid}_iris", hex_rgba(colors["eyes"]), roughness=0.15, subsurface=0.0)

    if cid == "mia":
        m_body = make_polka_mat("mia_polka", hex_rgba(colors["dress"]), (0.98, 0.98, 0.98, 1.0))
        m_shoe = make_mat("mia_shoe", hex_rgba(colors["shoes"]), roughness=0.25, subsurface=0.35)
        m_band = make_mat("mia_band", hex_rgba(colors["hair_ties"]), roughness=0.25, subsurface=0.35)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.10, 0, -0.26), (0.11, 0.11, 0.36), mat=m_skin, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.10, 0, -0.26), (0.11, 0.11, 0.36), mat=m_skin, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shoeL", (0, -0.03, -0.18), (0.13, 0.19, 0.09), mat=m_shoe, parent=leg_l, col=col)
        add_prim("sphere", f"{cid}_shoeR", (0, -0.03, -0.18), (0.13, 0.19, 0.09), mat=m_shoe, parent=leg_r, col=col)
        add_prim("cone", f"{cid}_dress", (0, 0, 0.12), (0.50, 0.44, 0.52), mat=m_body, parent=pelvis, col=col)
        m_sleeve = make_mat("mia_sl", hex_rgba(colors["dress"]), roughness=0.25, subsurface=0.35)
    else:
        m_shirt = make_stripe_mat("boy_stripe", hex_rgba(colors["shirt_a"]), hex_rgba(colors["shirt_b"]))
        m_over = make_mat("boy_over", hex_rgba(colors["overalls"]), roughness=0.25, subsurface=0.35)
        m_shoe = make_mat("boy_shoe", hex_rgba(colors["shoes"]), roughness=0.25, subsurface=0.35)
        leg_l = add_prim("cylinder", f"{cid}_legL", (-0.11, 0, -0.26), (0.15, 0.15, 0.36), mat=m_over, parent=pelvis, col=col)
        leg_r = add_prim("cylinder", f"{cid}_legR", (0.11, 0, -0.26), (0.15, 0.15, 0.36), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shoeL", (0, -0.03, -0.18), (0.15, 0.21, 0.10), mat=m_shoe, parent=leg_l, col=col)
        add_prim("sphere", f"{cid}_shoeR", (0, -0.03, -0.18), (0.15, 0.21, 0.10), mat=m_shoe, parent=leg_r, col=col)
        add_prim("cylinder", f"{cid}_overalls", (0, 0, 0.08), (0.40, 0.32, 0.42), mat=m_over, parent=pelvis, col=col)
        add_prim("sphere", f"{cid}_shirt", (0, 0, 0.24), (0.42, 0.34, 0.26), mat=m_shirt, parent=pelvis, col=col)
        m_sleeve = m_shirt

    arm_l = add_prim("cylinder", f"{cid}_armL", (-0.23, 0, 0.18), (0.10, 0.10, 0.32), mat=m_skin, parent=pelvis, col=col)
    arm_r = add_prim("cylinder", f"{cid}_armR", (0.23, 0, 0.18), (0.10, 0.10, 0.32), mat=m_skin, parent=pelvis, col=col)
    add_prim("sphere", f"{cid}_handL", (0, 0, -0.16), (0.11, 0.11, 0.11), mat=m_skin, parent=arm_l, col=col)
    add_prim("sphere", f"{cid}_handR", (0, 0, -0.16), (0.11, 0.11, 0.11), mat=m_skin, parent=arm_r, col=col)
    add_prim("sphere", f"{cid}_slL", (0, 0, 0.13), (0.13, 0.13, 0.13), mat=m_sleeve, parent=arm_l, col=col)
    add_prim("sphere", f"{cid}_slR", (0, 0, 0.13), (0.13, 0.13, 0.13), mat=m_sleeve, parent=arm_r, col=col)

    head_pivot = bpy.data.objects.new(f"{cid}_head_pivot", None)
    head_pivot.location = (0, 0, 0.60)
    col.objects.link(head_pivot)
    head_pivot.parent = pelvis
    add_prim("sphere", f"{cid}_head", (0, 0, 0), (0.50, 0.46, 0.50), mat=m_skin, parent=head_pivot, col=col)
    add_prim("sphere", f"{cid}_hair_cap", (0, 0.03, 0.08), (0.52, 0.48, 0.44), mat=m_hair, parent=head_pivot, col=col)

    if cid == "mia":
        for hx, side in [(-0.27, "L"), (0.27, "R")]:
            add_prim("sphere", f"{cid}_tie{side}", (hx * 0.85, 0.02, 0.18), (0.08, 0.08, 0.08), mat=m_band, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_tailA{side}", (hx * 1.06, 0.03, 0.21), (0.16, 0.15, 0.18), mat=m_hair, parent=head_pivot, col=col)
            add_prim("sphere", f"{cid}_tailB{side}", (hx * 1.24, 0.04, 0.13), (0.14, 0.13, 0.16), mat=m_hair, parent=head_pivot, col=col)
    else:
        for cx, cz in [(-0.10, 0.26), (0.0, 0.28), (0.12, 0.25)]:
            add_prim("sphere", f"{cid}_curl_{cx}", (cx, -0.02, cz), (0.20, 0.20, 0.16), mat=m_hair, parent=head_pivot, col=col)

    for ex, side in [(-0.10, "L"), (0.10, "R")]:
        add_prim("sphere", f"{cid}_ew{side}", (ex, -0.21, 0.02), (0.09, 0.05, 0.10), mat=m_white, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_ir{side}", (ex, -0.23, 0.02), (0.06, 0.04, 0.07), mat=m_iris, parent=head_pivot, col=col)
        add_prim("sphere", f"{cid}_pu{side}", (ex, -0.24, 0.02), (0.035, 0.03, 0.04), mat=m_black, parent=head_pivot, col=col)

    lower_jaw = bpy.data.objects.new(f"{cid}_LowerJaw", None)
    lower_jaw.location = (0, -0.18, -0.10)
    col.objects.link(lower_jaw)
    lower_jaw.parent = head_pivot
    add_prim("sphere", f"{cid}_jaw_chin", (0, -0.03, -0.02), (0.13, 0.08, 0.06), mat=m_skin, parent=lower_jaw, col=col)
    add_prim("sphere", f"{cid}_jaw_mouth", (0, -0.06, 0.0), (0.10, 0.04, 0.035), mat=m_mouth, parent=lower_jaw, col=col)

    return {"root": root, "pelvis": pelvis, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "head": head_pivot, "lower_jaw": lower_jaw}


def build_classroom_stage(col, active_letter: str) -> dict:
    """Build curved pastel sky-blue cyclorama, checkered floor, 3 pastel desks, Magic Chalkboard, and 3-pt lighting."""
    m_floor = make_checker_floor_mat()
    m_wall = make_mat("sky_cyclorama", hex_rgba("#BEE6FF"), roughness=0.65, subsurface=0.0)
    m_board = make_mat("magic_board", hex_rgba("#1A5E3A"), roughness=0.45, subsurface=0.0, emission=0.08)
    m_frame = make_mat("board_frame", hex_rgba("#C88A4B"), roughness=0.42, subsurface=0.0)
    m_letter = make_mat("board_letter", hex_rgba("#FFE135"), roughness=0.18, subsurface=0.0, emission=1.6)
    m_wood_leg = make_mat("desk_leg", hex_rgba("#E2B37D"), roughness=0.45, subsurface=0.0)

    # Checkered warm-cream floor
    add_prim("plane", "classroom_floor", (0, 0, 0), (22, 22, 1), mat=m_floor, col=col)

    # Curved pastel sky-blue wall cyclorama (wide seamless backdrop)
    add_prim("cube", "wall_back", (0, 4.4, 3.2), (24.0, 0.25, 8.0), mat=m_wall, col=col)
    add_prim("cube", "wall_left", (-9.5, 1.5, 3.2), (0.25, 10.0, 8.0), rot=(0, 0, math.radians(-22)), mat=m_wall, col=col)
    add_prim("cube", "wall_right", (9.5, 1.5, 3.2), (0.25, 10.0, 8.0), rot=(0, 0, math.radians(22)), mat=m_wall, col=col)

    # Large green-framed Magic Chalkboard
    add_prim("cube", "board_frame", (0.15, 2.40, 1.95), (4.60, 0.14, 2.20), mat=m_frame, col=col)
    add_prim("cube", "board_surface", (0.15, 2.33, 1.95), (4.30, 0.06, 1.92), mat=m_board, col=col)
    add_prim("cube", "board_tray", (0.15, 2.25, 0.88), (4.35, 0.22, 0.08), mat=m_frame, col=col)

    # Glowing 3D active letter on the Magic Chalkboard
    bpy.ops.object.text_add(location=(0.15, 2.26, 1.62), rotation=(math.pi / 2, 0, 0))
    txt = bpy.context.active_object
    txt.name = "board_active_letter"
    txt.data.body = active_letter
    txt.data.size = 1.15 if len(active_letter) == 1 else 0.88
    txt.data.extrude = 0.05
    txt.data.align_x = "CENTER"
    txt.data.materials.append(m_letter)
    for c in list(txt.users_collection):
        c.objects.unlink(txt)
    col.objects.link(txt)

    # Three rounded pastel desks facing camera/board
    desk_specs = [
        ("boy", (-1.65, -1.05, 0.0), hex_rgba("#A7E8BD")),
        ("girl", (0.00, -0.88, 0.0), hex_rgba("#FBCFE8")),
        ("hen", (1.65, -1.05, 0.0), hex_rgba("#FDE68A")),
    ]
    sockets = {}
    for key, (dx, dy, _), rgba in desk_specs:
        m_top = make_mat(f"desk_top_{key}", rgba, roughness=0.35, subsurface=0.1)
        add_prim("cylinder", f"desk_{key}_top", (dx, dy, 0.50), (0.98, 0.64, 0.07), mat=m_top, col=col)
        for lx, ly in [(-0.32, -0.18), (0.32, -0.18), (-0.32, 0.18), (0.32, 0.18)]:
            add_prim("cylinder", f"desk_{key}_leg_{lx}_{ly}", (dx + lx, dy + ly, 0.24), (0.06, 0.06, 0.48), mat=m_wood_leg, col=col)
        sockets[key] = Vector((dx, dy, 0.54))

    # World sky ambiance
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.76, 0.90, 1.0, 1.0)
        bg.inputs[1].default_value = 0.85

    # Soft 3-point studio lighting (45-deg Sun key, warm fill, cyan rim light)
    bpy.ops.object.light_add(type="SUN", location=(3.0, -5.0, 7.0), rotation=(math.radians(45), 0, math.radians(25)))
    key_light = bpy.context.active_object
    key_light.data.energy = 3.0
    key_light.data.color = (1.0, 0.98, 0.94)

    bpy.ops.object.light_add(type="AREA", location=(-4.0, -4.5, 3.2), rotation=(math.radians(65), 0, math.radians(-35)))
    warm_fill = bpy.context.active_object
    warm_fill.data.energy = 180.0
    warm_fill.data.size = 4.5
    warm_fill.data.color = (1.0, 0.90, 0.78)
    warm_fill.data.use_shadow = False

    bpy.ops.object.light_add(type="AREA", location=(0.5, 3.5, 4.2), rotation=(math.radians(-55), 0, 0))
    cyan_rim = bpy.context.active_object
    cyan_rim.data.energy = 210.0
    cyan_rim.data.size = 5.0
    cyan_rim.data.color = (0.65, 0.92, 1.0)
    cyan_rim.data.use_shadow = False

    return sockets


def build_sparkle_burst(col) -> list[bpy.types.Object]:
    m_sp = make_mat("golden_sparkle", hex_rgba("#FFE135"), roughness=0.15, subsurface=0.0, emission=2.4)
    sparkles = []
    for i in range(8):
        sp = add_prim("sphere", f"sparkle_{i}", (0.15, 2.1, 1.75), (0.0, 0.0, 0.0), mat=m_sp, col=col)
        sparkles.append(sp)
    return sparkles


def bezier_point(p0: Vector, p1: Vector, p2: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (u * u) * p0 + (2.0 * u * t) * p1 + (t * t) * p2


def configure_render(scene, width: int, height: int, fps: int, samples: int, engine_choice: str) -> None:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    if engine_choice == "workbench":
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
    elif engine_choice == "eevee":
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = samples
        scene.eevee.use_volumetric_lights = False
        scene.eevee.use_shadows = False
        scene.eevee.use_soft_shadows = False
        scene.eevee.use_bloom = False
        scene.eevee.use_gtao = False
        scene.eevee.use_ssr = False
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = min(samples, 8)
        scene.cycles.max_bounces = 2
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.05
        scene.cycles.use_denoising = bool(getattr(bpy.app.build_options, "cycles_openimagedenoise", False))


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


def render_single_scene(sc: dict, data: dict, timeline: dict, args) -> str:
    chunk_mp4 = os.path.join(args.out_dir, sc["chunk_filename"])
    if args.skip_existing and os.path.exists(chunk_mp4) and os.path.getsize(chunk_mp4) > 10240:
        print(f"Skipping existing {sc['chunk_filename']} -> {chunk_mp4}")
        return chunk_mp4
    clear_scene()
    scene = bpy.context.scene
    col = scene.collection

    meta = data["meta"]
    fps = int(args.fps or 12)
    bpm = float(meta["bpm"])
    beat_hz = bpm / 60.0

    sid = int(sc["id"])
    start_sec = float(sc["start_sec"])
    dur_sec = float(sc["duration_sec"])
    target_frames = int(round(dur_sec * fps))
    num_frames = int(args.chunk_frames)
    if args.max_frames > 0:
        num_frames = min(num_frames, args.max_frames)
    timeline_fps = int(timeline.get("fps", 24))
    global_start_tl = int(round(start_sec * timeline_fps))
    global_end_tl = int(round((start_sec + dur_sec) * timeline_fps))

    # Build stage + glowing active letter on Magic Chalkboard
    sockets = build_classroom_stage(col, sc["hud"])

    # Build all 4 cast characters in classroom positions
    cast_cfg = data["cast"]
    rigs = {}
    base_positions = {
        "pop": (-1.80, 1.45, 0.0),
        "boy": (-1.65, -0.50, 0.0),
        "mia": (0.00, -0.35, 0.0),
        "pip": (1.65, -0.50, 0.0),
    }
    if sc["scene_key"] == "finale":
        # Grand Finale: All cast stand together in front of Magic Board!
        base_positions = {
            "pop": (-1.65, 0.35, 0.0),
            "boy": (-0.55, 0.25, 0.0),
            "mia": (0.55, 0.25, 0.0),
            "pip": (1.65, 0.35, 0.0),
        }

    for cid in ("pop", "boy", "mia", "pip"):
        rig = build_character_rig(cid, cast_cfg[cid], col)
        rig["base_pos"] = base_positions[cid]
        rig["root"].location = Vector(base_positions[cid])
        rigs[cid] = rig

    # STRICT PROP VISIBILITY: Build all 26 prop meshes, reset ALL 26 to scale = (0, 0, 0)
    prop_prototypes = {}
    for pid in props_3d.ALL_PROP_IDS:
        p_obj = props_3d.build_prop_mesh(pid, "proto", col)
        p_obj.scale = (0.0, 0.0, 0.0)
        p_obj.location = (0.15, 2.25, 1.75)
        prop_prototypes[pid] = p_obj

    # Determine active scene prop copies per deterministic recipient logic
    active_prop_id = sc["prop_id"]
    recipient = sc["recipient"]
    recipient_keys = ["boy", "girl", "hen"] if recipient == "all" else [recipient]

    active_props = []
    if active_prop_id in prop_prototypes:
        for idx, rkey in enumerate(recipient_keys):
            # Reuse prototype 0 for first copy, instantiate extra copies if x3 needed
            if idx == 0:
                p_obj = prop_prototypes[active_prop_id]
            else:
                p_obj = props_3d.build_prop_mesh(active_prop_id, f"copy{idx}", col)
            p_obj.scale = (0.0, 0.0, 0.0)
            p_obj.location = Vector((0.15, 2.25, 1.75))
            target_pos = sockets[rkey].copy()
            # Special landing sockets for wearable/held props
            if active_prop_id in ("sun_hat_pink", "gold_crown") and rkey == "girl":
                target_pos = Vector((0.0, -0.35, 1.48))
            elif active_prop_id == "rainbow_umbrella" and rkey == "girl":
                target_pos = Vector((0.28, -0.55, 0.92))
            elif active_prop_id == "giant_pencil" and rkey == "girl":
                target_pos = Vector((0.26, -0.55, 0.80))
            elif active_prop_id in ("rainbow_kite", "mini_violin") and rkey == "hen":
                target_pos = Vector((1.65, -0.68, 1.38 if active_prop_id == "rainbow_kite" else 0.86))
            elif active_prop_id in ("toy_jet_red", "yoyo_toy") and rkey == "boy":
                target_pos = Vector((-1.38, -0.70, 0.95))

            active_props.append({"obj": p_obj, "rkey": rkey, "target": target_pos})

    sparkles = build_sparkle_burst(col)
    finale_items = props_3d.build_finale_confetti_and_letters(col) if sc["scene_key"] == "finale" else []

    # Camera setup
    bpy.ops.object.camera_add(location=(0.0, -4.85, 1.72))
    cam = bpy.context.active_object
    cam.data.lens = 38.0
    scene.camera = cam

    configure_render(scene, args.width, args.height, fps, args.samples, args.engine)
    if args.fast_materials:
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        for key in ("Subsurface Weight", "Subsurface"):
                            if key in n.inputs:
                                n.inputs[key].default_value = 0.0

    scene_frames_dir = os.path.join(args.frames_dir, f"scene_{sid:02d}")
    os.makedirs(scene_frames_dir, exist_ok=True)

    lipsync = timeline.get("lipsync", {})
    total_lip_frames = len(lipsync.get("pop", []))

    p0 = Vector((0.15, 2.22, 1.78))
    intro_frames = min(14, max(6, num_frames // 2))
    loop_len = max(1, num_frames - intro_frames)
    pop_beat_frame = 2
    scale_frames = 4
    fly_frames = max(4, intro_frames - pop_beat_frame - scale_frames)

    for lf in range(1, num_frames + 1):
        if lf <= intro_frames:
            t = (lf - 1) / float(fps)
            prog = (lf - 1) / float(max(1, intro_frames - 1))
            loop_phase = 0.0
        else:
            u_loop = (lf - intro_frames - 1) / float(loop_len)
            t = (intro_frames - 1) / float(fps) + u_loop * (loop_len / float(fps))
            prog = 1.0
            loop_phase = 2.0 * math.pi * u_loop

        gf_tl = global_start_tl + int(round(((lf - 1) / float(max(1, num_frames - 1))) * max(1, global_end_tl - global_start_tl - 1)))
        phase = loop_phase if lf > intro_frames else (2.0 * math.pi * (lf - 1) / float(max(1, intro_frames)))

        # 1) Camera Blocking per `cam` tag
        cam_mode = sc["cam"]
        if cam_mode == "wide_classroom":
            cam_loc = Vector((0.0, -5.0 + 0.4 * math.sin(loop_phase * 0.5 if lf > intro_frames else prog), 1.82))
            cam_tgt = Vector((0.0, 0.4, 1.15))
        elif cam_mode == "wide_pullback":
            cam_loc = Vector((0.0, -4.1 - 1.1 * prog, 1.50 + 0.28 * prog))
            cam_tgt = Vector((0.0, 0.6, 1.15))
        elif cam_mode == "board_to_boy":
            s_blend = prog * prog * (3.0 - 2.0 * prog)
            cam_loc = Vector((0.0, -4.65, 1.82)).lerp(Vector((-1.55, -3.75, 1.45)), s_blend)
            cam_tgt = Vector((0.0, 1.2, 1.38)).lerp(Vector((-1.60, -0.70, 0.90)), s_blend)
        elif cam_mode == "board_to_girl":
            s_blend = prog * prog * (3.0 - 2.0 * prog)
            cam_loc = Vector((0.0, -4.65, 1.82)).lerp(Vector((0.0, -3.55, 1.45)), s_blend)
            cam_tgt = Vector((0.0, 1.2, 1.38)).lerp(Vector((0.0, -0.55, 0.92)), s_blend)
        elif cam_mode == "board_to_hen":
            s_blend = prog * prog * (3.0 - 2.0 * prog)
            cam_loc = Vector((0.0, -4.65, 1.82)).lerp(Vector((1.55, -3.75, 1.45)), s_blend)
            cam_tgt = Vector((0.0, 1.2, 1.38)).lerp(Vector((1.60, -0.70, 0.90)), s_blend)
        else:  # board_to_trio
            s_blend = prog * prog * (3.0 - 2.0 * prog)
            cam_loc = Vector((0.0, -4.75, 1.82)).lerp(Vector((0.0, -4.65, 1.62)), s_blend)
            cam_tgt = Vector((0.0, 1.2, 1.38)).lerp(Vector((0.0, -0.45, 0.96)), s_blend)

        cam.location = cam_loc
        cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

        # 2) Cast Animation + Audio-Driven LowerJaw Lip Sync
        anim_tag = sc["anim"]
        for idx, (cid, rig) in enumerate(rigs.items()):
            bx, by, bz = rig["base_pos"]
            hop = abs(0.07 * math.sin(phase + idx * 0.4))
            if "group_jump_wave" in anim_tag:
                hop = abs(0.22 * math.sin(phase + idx * 0.35))
            elif "student_stomp_sync" in anim_tag and cid != "pop":
                hop = abs(0.11 * math.sin(phase * 1.5))
            elif "hen_hop_in_nest" in anim_tag and cid == "pip":
                hop = abs(0.16 * math.sin(phase * 2.0))
            elif "gallop_bounce" in anim_tag and cid != "pop":
                hop = abs(0.14 * math.sin(phase * 2.0 + idx * 0.3))

            rig["root"].location = Vector((bx, by, bz + hop))
            rig["head"].rotation_euler = (math.radians(4 * math.sin(phase)), 0, math.radians(6 * math.cos(phase * 0.5)))

            if cid == "pop":
                # Pop taps Magic Board around pop_beat_frame, waves otherwise
                if lf < pop_beat_frame + 12:
                    tap = math.radians(-85 + 25 * math.sin(lf * 0.4))
                    rig["arm_r"].rotation_euler = (tap, 0, math.radians(-25))
                else:
                    rig["arm_r"].rotation_euler = (math.radians(-45 + 18 * math.sin(phase)), 0, math.radians(-18))
                rig["arm_l"].rotation_euler = (math.radians(-18 + 15 * math.cos(phase)), 0, math.radians(18))
            else:
                # Students animations
                if "student_raise_hand" in anim_tag or "group_jump_wave" in anim_tag or "student_cheer" in anim_tag:
                    rig["arm_r"].rotation_euler = (math.radians(-135 + 20 * math.sin(phase * 2.0)), 0, math.radians(-15))
                    rig["arm_l"].rotation_euler = (math.radians(-120 + 20 * math.cos(phase * 2.0)), 0, math.radians(15))
                elif "student_clap" in anim_tag:
                    clap = math.radians(22 * abs(math.sin(phase * 2.0)))
                    rig["arm_r"].rotation_euler = (math.radians(-65), clap, math.radians(-30))
                    rig["arm_l"].rotation_euler = (math.radians(-65), -clap, math.radians(30))
                elif "robot_dance_sync" in anim_tag and cid == "boy":
                    rig["arm_r"].rotation_euler = (math.radians(-90 if int(t * 2) % 2 == 0 else -30), 0, math.radians(-10))
                    rig["arm_l"].rotation_euler = (math.radians(-30 if int(t * 2) % 2 == 0 else -90), 0, math.radians(10))
                elif "hen_wing_drum" in anim_tag and cid == "pip":
                    rig["arm_l"].rotation_euler = (math.radians(-55 + 35 * math.sin(phase * 4.0)), 0, math.radians(25))
                    rig["arm_r"].rotation_euler = (math.radians(-55 - 35 * math.sin(phase * 4.0)), 0, math.radians(-25))
                elif "hat_land_wink" in anim_tag and cid == "mia":
                    rig["head"].rotation_euler = (math.radians(6), math.radians(10 * math.sin(phase * 0.5)), math.radians(8))
                elif "royal_wave" in anim_tag and cid == "mia":
                    rig["arm_r"].rotation_euler = (math.radians(-125), 0, math.radians(-25 + 15 * math.sin(phase * 2.0)))
                else:
                    rig["arm_r"].rotation_euler = (math.radians(-28 + 14 * math.sin(phase)), 0, math.radians(-14))
                    rig["arm_l"].rotation_euler = (math.radians(-28 + 14 * math.cos(phase)), 0, math.radians(14))

            # Audio-Driven Lip Sync: LowerJaw X-rotation directly from RMS envelope (0.0 when silent)
            rms = 0.0
            if cid in lipsync and 0 <= gf_tl < total_lip_frames:
                rms = float(lipsync[cid][gf_tl])
            rig["lower_jaw"].rotation_euler = (math.radians(26.0 * rms), 0.0, 0.0)

        # 3) Prop-Pop Physics (0 -> 1.2 -> 1.0 over 10 frames, then curved parabolic Bezier arc)
        for idx, ap in enumerate(active_props):
            p_obj = ap["obj"]
            tgt = ap["target"]
            if lf < pop_beat_frame:
                p_obj.scale = (0.0, 0.0, 0.0)
                p_obj.location = p0
            elif lf < pop_beat_frame + scale_frames:
                u = (lf - pop_beat_frame) / float(scale_frames)
                sc_val = (1.2 * (u / 0.6)) if u < 0.6 else (1.2 - 0.2 * ((u - 0.6) / 0.4))
                p_obj.scale = (sc_val, sc_val, sc_val)
                p_obj.location = p0
            elif lf < pop_beat_frame + scale_frames + fly_frames:
                u = (lf - pop_beat_frame - scale_frames) / float(fly_frames)
                mid = (p0 + tgt) * 0.5 + Vector((0.0, -0.35, 1.35))
                p_obj.location = bezier_point(p0, mid, tgt, u)
                p_obj.scale = (1.0, 1.0, 1.0)
                p_obj.rotation_euler = (0.0, 0.0, u * 2.0 * math.pi)
            else:
                p_obj.scale = (1.0, 1.0, 1.0)
                # Periodic seamless prop motion across loop_len
                u_p = loop_phase
                loc = tgt.copy()
                rot_z = 0.35 * math.sin(u_p + idx)
                if "prop_bounce" in anim_tag:
                    loc.z += abs(0.32 * math.sin(u_p))
                elif "jet_spiral_swoop" in anim_tag:
                    loc.x += 0.42 * math.cos(u_p)
                    loc.y += 0.26 * math.sin(u_p)
                    loc.z += 0.42 + 0.14 * math.sin(u_p * 2.0)
                    rot_z = u_p + math.pi / 2
                elif "kite_bob_wing" in anim_tag:
                    loc.x += 0.22 * math.sin(u_p)
                    loc.z += 0.25 + 0.14 * math.cos(u_p)
                elif "prop_spin_desk" in anim_tag or "star_hover_spin" in anim_tag or "umbrella_twirl" in anim_tag:
                    rot_z = u_p
                    if "star_hover_spin" in anim_tag:
                        loc.z += 0.72 + 0.08 * math.sin(u_p)
                elif "yoyo_bounce" in anim_tag:
                    loc.z += -0.25 + 0.25 * math.cos(u_p)
                elif "fish_swim_loop" in anim_tag:
                    rot_z = u_p
                elif "robot_dance_sync" in anim_tag:
                    loc.z += abs(0.14 * math.sin(u_p * 2.0))
                p_obj.location = loc
                p_obj.rotation_euler = (0.0, 0.0, rot_z)

        # Golden sparkles burst during prop-pop
        for si, sp in enumerate(sparkles):
            if pop_beat_frame <= lf < pop_beat_frame + 10:
                u = (lf - pop_beat_frame) / 10.0
                ang = si * (2.0 * math.pi / len(sparkles))
                r = 0.25 + 0.85 * u
                sp.location = p0 + Vector((r * math.cos(ang), -0.15, r * math.sin(ang)))
                s_sc = 0.12 * (1.0 - u)
                sp.scale = (s_sc, s_sc, s_sc)
            else:
                sp.scale = (0.0, 0.0, 0.0)

        # Finale falling A-Z letters & confetti (periodic over loop)
        for fi in finale_items:
            u_f = (lf - 1) / float(max(1, num_frames))
            z_cur = fi["z0"] - (u_f * 4.8)
            while z_cur < 0.15:
                z_cur += 4.8
            fi["obj"].location = Vector((fi["x0"], fi["y0"], z_cur))
            fi["obj"].rotation_euler = (math.pi / 2, 0.0, 2.0 * math.pi * u_f * (1 if fi["spin"] >= 0 else -1))
            bs = fi["base_scale"]
            fi["obj"].scale = (bs, bs, bs)

        frame_path = os.path.join(scene_frames_dir, f"frame_{lf:04d}.png")
        if args.skip_existing and os.path.exists(frame_path) and os.path.getsize(frame_path) > 10240:
            continue
        scene.render.filepath = frame_path
        bpy.ops.render.render(write_still=True)

    # Build seg_XX.mp4 by playing intro_frames once and looping loop_frames to exact scene duration
    os.makedirs(args.out_dir, exist_ok=True)
    scene_wav = os.path.join(args.audio_dir, f"scene_{sid:02d}.wav")
    seq_txt = os.path.join(scene_frames_dir, "frames_seq.txt")
    frame_dur = 1.0 / float(fps)
    seq_indices = list(range(1, intro_frames + 1))
    while len(seq_indices) < target_frames:
        for k in range(intro_frames + 1, num_frames + 1):
            seq_indices.append(k)
            if len(seq_indices) >= target_frames:
                break
    with open(seq_txt, "w", encoding="utf-8") as sf:
        for f_idx in seq_indices:
            fp = os.path.abspath(os.path.join(scene_frames_dir, f"frame_{f_idx:04d}.png"))
            sf.write(f"file '{fp}'\n")
            sf.write(f"duration {frame_dur:.6f}\n")
        last_fp = os.path.abspath(os.path.join(scene_frames_dir, f"frame_{seq_indices[-1]:04d}.png"))
        sf.write(f"file '{last_fp}'\n")

    ff_cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", seq_txt]
    if os.path.exists(scene_wav):
        ff_cmd.extend(["-i", scene_wav, "-c:a", "aac", "-b:a", "192k"])
    ff_cmd.extend(["-vsync", "cfr", "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-shortest", chunk_mp4])
    subprocess.run(ff_cmd, check=True)
    shutil.rmtree(scene_frames_dir, ignore_errors=True)
    print(f"Rendered {sc['chunk_filename']} ({num_frames} unique -> {len(seq_indices)} looped frames @ {fps}fps) -> {chunk_mp4}")
    return chunk_mp4


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Chunked Blender renderer for Pip & Pop A-Z.")
    parser.add_argument("--data", default=os.path.join(SCRIPT_DIR, "alphabet_data.json"))
    parser.add_argument("--timeline", default=os.path.join(SCRIPT_DIR, "output/audio/timeline.json"))
    parser.add_argument("--scene", required=True, help="Scene key: intro, A..Z, finale, 0..27, or all")
    parser.add_argument("--out-dir", default=os.path.join(SCRIPT_DIR, "output/chunks"))
    parser.add_argument("--frames-dir", default=os.path.join(SCRIPT_DIR, "output/frames"))
    parser.add_argument("--audio-dir", default=os.path.join(SCRIPT_DIR, "output/audio/scenes"))
    parser.add_argument("--width", type=int, default=854)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--chunk-frames", type=int, default=26)
    parser.add_argument("--engine", choices=["eevee", "workbench", "cycles"], default="eevee")
    parser.add_argument("--fast-materials", action="store_true", default=True)
    parser.add_argument("--max-frames", type=int, default=0)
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
