#!/usr/bin/env python3
"""Procedural 3D meshes for all 26 A-Z props plus Finale A-Z letters & confetti."""

import math
import random
import bpy
from mathutils import Vector


def make_prop_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.35, metallic: float = 0.0, emission: float = 0.0):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if emission > 0.0:
            for key in ("Emission Color", "Emission"):
                if key in bsdf.inputs:
                    bsdf.inputs[key].default_value = rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def add_part(kind: str, name: str, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), mat=None, parent=None, col=None):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.5, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.5, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.5, radius2=0.12, depth=1.0, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.10, location=loc, rotation=rot)
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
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


ALL_PROP_IDS = [
    "apple_red",
    "ball_striped",
    "cat_kitten",
    "toy_drum",
    "elephant_toy",
    "fish_bowl",
    "grapes_bunch",
    "sun_hat_pink",
    "ice_cream_cone",
    "toy_jet_red",
    "rainbow_kite",
    "lion_plush",
    "mango_gold",
    "twig_nest",
    "orange_fruit",
    "giant_pencil",
    "gold_crown",
    "toy_robot",
    "gold_star",
    "red_train",
    "rainbow_umbrella",
    "mini_violin",
    "watermelon_slice",
    "rainbow_xylophone",
    "yoyo_toy",
    "zebra_toy",
]


def build_prop_mesh(prop_id: str, name_prefix: str, col) -> bpy.types.Object:
    """Create a distinct stylized 3D prop parented to an empty root at local origin."""
    root = bpy.data.objects.new(f"{name_prefix}_{prop_id}", None)
    col.objects.link(root)

    m_red = make_prop_mat("p_red", (0.85, 0.08, 0.08, 1.0), 0.22)
    m_green = make_prop_mat("p_green", (0.12, 0.65, 0.16, 1.0), 0.38)
    m_brown = make_prop_mat("p_brown", (0.35, 0.18, 0.07, 1.0), 0.55)
    m_yellow = make_prop_mat("p_yellow", (0.95, 0.78, 0.08, 1.0), 0.30)
    m_blue = make_prop_mat("p_blue", (0.10, 0.45, 0.90, 1.0), 0.28)
    m_cyan = make_prop_mat("p_cyan", (0.20, 0.80, 0.95, 1.0), 0.20)
    m_orange = make_prop_mat("p_orange", (0.95, 0.42, 0.06, 1.0), 0.35)
    m_purple = make_prop_mat("p_purple", (0.48, 0.12, 0.68, 1.0), 0.30)
    m_pink = make_prop_mat("p_pink", (0.95, 0.32, 0.58, 1.0), 0.35)
    m_white = make_prop_mat("p_white", (0.96, 0.96, 0.96, 1.0), 0.30)
    m_black = make_prop_mat("p_black", (0.02, 0.02, 0.02, 1.0), 0.25)
    m_gray = make_prop_mat("p_gray", (0.50, 0.54, 0.60, 1.0), 0.45)
    m_gold = make_prop_mat("p_gold", (0.96, 0.72, 0.10, 1.0), 0.20, metallic=0.85, emission=0.35)
    m_wood = make_prop_mat("p_wood", (0.55, 0.28, 0.10, 1.0), 0.42)
    m_glass = make_prop_mat("p_glass", (0.72, 0.92, 1.0, 1.0), 0.08)

    p = f"{name_prefix}_{prop_id}"

    if prop_id == "apple_red":
        add_part("sphere", f"{p}_body", (0, 0, 0.14), (0.30, 0.30, 0.28), mat=m_red, parent=root, col=col)
        add_part("cylinder", f"{p}_stem", (0, 0, 0.30), (0.03, 0.03, 0.10), rot=(0, 0.2, 0), mat=m_brown, parent=root, col=col)
        add_part("sphere", f"{p}_leaf", (0.06, 0, 0.31), (0.10, 0.05, 0.02), rot=(0, -0.3, 0.3), mat=m_green, parent=root, col=col)
    elif prop_id == "ball_striped":
        add_part("sphere", f"{p}_main", (0, 0, 0.18), (0.34, 0.34, 0.34), mat=m_blue, parent=root, col=col)
        add_part("torus", f"{p}_band1", (0, 0, 0.18), (0.44, 0.44, 0.36), mat=m_yellow, parent=root, col=col)
        add_part("torus", f"{p}_band2", (0, 0, 0.18), (0.44, 0.44, 0.36), rot=(math.pi / 2, 0, 0), mat=m_red, parent=root, col=col)
    elif prop_id == "cat_kitten":
        add_part("sphere", f"{p}_body", (0, 0.04, 0.13), (0.24, 0.30, 0.22), mat=m_orange, parent=root, col=col)
        add_part("sphere", f"{p}_head", (0, -0.10, 0.25), (0.22, 0.20, 0.20), mat=m_orange, parent=root, col=col)
        add_part("cone", f"{p}_earL", (-0.07, -0.10, 0.37), (0.07, 0.06, 0.09), mat=m_orange, parent=root, col=col)
        add_part("cone", f"{p}_earR", (0.07, -0.10, 0.37), (0.07, 0.06, 0.09), mat=m_orange, parent=root, col=col)
        add_part("cylinder", f"{p}_tail", (0, 0.21, 0.20), (0.045, 0.045, 0.22), rot=(0.6, 0, 0), mat=m_orange, parent=root, col=col)
        add_part("sphere", f"{p}_eyeL", (-0.05, -0.19, 0.27), (0.035, 0.02, 0.035), mat=m_black, parent=root, col=col)
        add_part("sphere", f"{p}_eyeR", (0.05, -0.19, 0.27), (0.035, 0.02, 0.035), mat=m_black, parent=root, col=col)
    elif prop_id == "toy_drum":
        add_part("cylinder", f"{p}_shell", (0, 0, 0.14), (0.34, 0.34, 0.24), mat=m_red, parent=root, col=col)
        add_part("cylinder", f"{p}_head", (0, 0, 0.265), (0.35, 0.35, 0.03), mat=m_white, parent=root, col=col)
        add_part("torus", f"{p}_rim", (0, 0, 0.26), (0.46, 0.46, 0.25), mat=m_gold, parent=root, col=col)
        add_part("cylinder", f"{p}_stick1", (-0.12, -0.10, 0.32), (0.02, 0.02, 0.26), rot=(1.1, 0.3, 0), mat=m_wood, parent=root, col=col)
        add_part("cylinder", f"{p}_stick2", (0.12, -0.10, 0.32), (0.02, 0.02, 0.26), rot=(1.1, -0.3, 0), mat=m_wood, parent=root, col=col)
    elif prop_id == "elephant_toy":
        add_part("sphere", f"{p}_body", (0, 0.04, 0.15), (0.28, 0.34, 0.26), mat=m_gray, parent=root, col=col)
        add_part("sphere", f"{p}_head", (0, -0.14, 0.24), (0.24, 0.22, 0.22), mat=m_gray, parent=root, col=col)
        add_part("sphere", f"{p}_earL", (-0.14, -0.12, 0.26), (0.10, 0.04, 0.18), mat=m_gray, parent=root, col=col)
        add_part("sphere", f"{p}_earR", (0.14, -0.12, 0.26), (0.10, 0.04, 0.18), mat=m_gray, parent=root, col=col)
        add_part("cylinder", f"{p}_trunk", (0, -0.27, 0.18), (0.06, 0.06, 0.18), rot=(0.5, 0, 0), mat=m_gray, parent=root, col=col)
    elif prop_id == "fish_bowl":
        add_part("sphere", f"{p}_bowl", (0, 0, 0.17), (0.34, 0.34, 0.30), mat=m_glass, parent=root, col=col)
        add_part("sphere", f"{p}_fish", (0, 0, 0.17), (0.16, 0.09, 0.10), mat=m_blue, parent=root, col=col)
        add_part("cone", f"{p}_tail", (0.11, 0, 0.17), (0.09, 0.04, 0.10), rot=(0, -math.pi / 2, 0), mat=m_cyan, parent=root, col=col)
    elif prop_id == "grapes_bunch":
        for gx, gy, gz in [(-0.07, 0, 0.24), (0.07, 0, 0.24), (0, -0.05, 0.20), (-0.05, 0.02, 0.14), (0.05, 0.02, 0.14), (0, 0, 0.08)]:
            add_part("sphere", f"{p}_g_{gx}_{gz}", (gx, gy, gz), (0.12, 0.12, 0.12), mat=m_purple, parent=root, col=col)
        add_part("cylinder", f"{p}_stem", (0, 0, 0.33), (0.03, 0.03, 0.10), mat=m_green, parent=root, col=col)
    elif prop_id == "sun_hat_pink":
        add_part("cylinder", f"{p}_brim", (0, 0, 0.04), (0.48, 0.48, 0.03), mat=m_pink, parent=root, col=col)
        add_part("sphere", f"{p}_crown", (0, 0, 0.11), (0.28, 0.28, 0.18), mat=m_pink, parent=root, col=col)
        add_part("torus", f"{p}_ribbon", (0, 0, 0.08), (0.36, 0.36, 0.16), mat=m_yellow, parent=root, col=col)
    elif prop_id == "ice_cream_cone":
        add_part("cone", f"{p}_cone", (0, 0, 0.14), (0.18, 0.18, 0.28), rot=(math.pi, 0, 0), mat=m_orange, parent=root, col=col)
        add_part("sphere", f"{p}_scoop1", (0, 0, 0.29), (0.20, 0.20, 0.18), mat=m_pink, parent=root, col=col)
        add_part("sphere", f"{p}_scoop2", (0, 0, 0.41), (0.16, 0.16, 0.15), mat=m_cyan, parent=root, col=col)
    elif prop_id == "toy_jet_red":
        add_part("cylinder", f"{p}_fuselage", (0, 0, 0.16), (0.13, 0.13, 0.44), rot=(math.pi / 2, 0, 0), mat=m_red, parent=root, col=col)
        add_part("cube", f"{p}_wings", (0, 0.02, 0.15), (0.44, 0.16, 0.03), mat=m_white, parent=root, col=col)
        add_part("cube", f"{p}_fin", (0, 0.18, 0.23), (0.03, 0.12, 0.14), mat=m_red, parent=root, col=col)
        add_part("sphere", f"{p}_canopy", (0, -0.06, 0.22), (0.09, 0.14, 0.08), mat=m_cyan, parent=root, col=col)
    elif prop_id == "rainbow_kite":
        add_part("cube", f"{p}_sail1", (0, 0, 0.26), (0.28, 0.03, 0.28), rot=(0, math.pi / 4, 0), mat=m_red, parent=root, col=col)
        add_part("cube", f"{p}_sail2", (0, -0.01, 0.26), (0.18, 0.03, 0.18), rot=(0, math.pi / 4, 0), mat=m_yellow, parent=root, col=col)
        add_part("cylinder", f"{p}_tail", (0, 0, 0.07), (0.02, 0.02, 0.22), mat=m_blue, parent=root, col=col)
    elif prop_id == "lion_plush":
        add_part("sphere", f"{p}_body", (0, 0.03, 0.13), (0.24, 0.28, 0.22), mat=m_yellow, parent=root, col=col)
        add_part("sphere", f"{p}_mane", (0, -0.10, 0.26), (0.28, 0.14, 0.28), mat=m_orange, parent=root, col=col)
        add_part("sphere", f"{p}_head", (0, -0.13, 0.26), (0.20, 0.18, 0.18), mat=m_yellow, parent=root, col=col)
    elif prop_id == "mango_gold":
        add_part("sphere", f"{p}_body", (0, 0, 0.16), (0.24, 0.34, 0.22), rot=(0.2, 0, 0.2), mat=m_yellow, parent=root, col=col)
        add_part("sphere", f"{p}_leaf", (0.05, -0.12, 0.25), (0.09, 0.05, 0.02), mat=m_green, parent=root, col=col)
    elif prop_id == "twig_nest":
        add_part("torus", f"{p}_rim", (0, 0, 0.08), (0.50, 0.50, 0.35), mat=m_brown, parent=root, col=col)
        add_part("cylinder", f"{p}_base", (0, 0, 0.04), (0.36, 0.36, 0.06), mat=m_wood, parent=root, col=col)
    elif prop_id == "orange_fruit":
        add_part("sphere", f"{p}_body", (0, 0, 0.15), (0.30, 0.30, 0.29), mat=m_orange, parent=root, col=col)
        add_part("sphere", f"{p}_leaf", (0.04, 0, 0.30), (0.09, 0.05, 0.02), mat=m_green, parent=root, col=col)
    elif prop_id == "giant_pencil":
        add_part("cylinder", f"{p}_shaft", (0, 0, 0.24), (0.09, 0.09, 0.38), mat=m_yellow, parent=root, col=col)
        add_part("cone", f"{p}_tip", (0, 0, 0.48), (0.09, 0.09, 0.10), mat=m_wood, parent=root, col=col)
        add_part("cylinder", f"{p}_eraser", (0, 0, 0.03), (0.09, 0.09, 0.06), mat=m_pink, parent=root, col=col)
    elif prop_id == "gold_crown":
        add_part("torus", f"{p}_band", (0, 0, 0.06), (0.38, 0.38, 0.25), mat=m_gold, parent=root, col=col)
        for ang in range(5):
            a = ang * (2.0 * math.pi / 5.0)
            add_part("cone", f"{p}_pt_{ang}", (0.14 * math.cos(a), 0.14 * math.sin(a), 0.14), (0.06, 0.06, 0.12), mat=m_gold, parent=root, col=col)
    elif prop_id == "toy_robot":
        add_part("cube", f"{p}_body", (0, 0, 0.16), (0.24, 0.18, 0.24), mat=m_blue, parent=root, col=col)
        add_part("cube", f"{p}_head", (0, 0, 0.34), (0.18, 0.16, 0.15), mat=m_cyan, parent=root, col=col)
        add_part("cylinder", f"{p}_ant", (0, 0, 0.45), (0.02, 0.02, 0.08), mat=m_red, parent=root, col=col)
        add_part("sphere", f"{p}_eyeL", (-0.04, -0.09, 0.35), (0.04, 0.02, 0.04), mat=m_yellow, parent=root, col=col)
        add_part("sphere", f"{p}_eyeR", (0.04, -0.09, 0.35), (0.04, 0.02, 0.04), mat=m_yellow, parent=root, col=col)
    elif prop_id == "gold_star":
        add_part("cone", f"{p}_c1", (0, 0, 0.24), (0.18, 0.08, 0.22), mat=m_gold, parent=root, col=col)
        add_part("cone", f"{p}_c2", (0, 0, 0.24), (0.18, 0.08, 0.22), rot=(0, 2.51, 0), mat=m_gold, parent=root, col=col)
        add_part("cone", f"{p}_c3", (0, 0, 0.24), (0.18, 0.08, 0.22), rot=(0, -2.51, 0), mat=m_gold, parent=root, col=col)
        add_part("cone", f"{p}_c4", (0, 0, 0.24), (0.18, 0.08, 0.22), rot=(0, 1.26, 0), mat=m_gold, parent=root, col=col)
        add_part("cone", f"{p}_c5", (0, 0, 0.24), (0.18, 0.08, 0.22), rot=(0, -1.26, 0), mat=m_gold, parent=root, col=col)
    elif prop_id == "red_train":
        add_part("cube", f"{p}_boiler", (0, 0.02, 0.14), (0.20, 0.38, 0.18), mat=m_red, parent=root, col=col)
        add_part("cube", f"{p}_cab", (0, 0.13, 0.25), (0.21, 0.16, 0.16), mat=m_red, parent=root, col=col)
        add_part("cylinder", f"{p}_stack", (0, -0.11, 0.27), (0.07, 0.07, 0.12), mat=m_black, parent=root, col=col)
        for wy in (-0.12, 0.0, 0.12):
            add_part("cylinder", f"{p}_wL_{wy}", (-0.11, wy, 0.05), (0.09, 0.09, 0.03), rot=(0, math.pi / 2, 0), mat=m_yellow, parent=root, col=col)
            add_part("cylinder", f"{p}_wR_{wy}", (0.11, wy, 0.05), (0.09, 0.09, 0.03), rot=(0, math.pi / 2, 0), mat=m_yellow, parent=root, col=col)
    elif prop_id == "rainbow_umbrella":
        add_part("cone", f"{p}_canopy", (0, 0, 0.34), (0.52, 0.52, 0.18), mat=m_pink, parent=root, col=col)
        add_part("cylinder", f"{p}_pole", (0, 0, 0.18), (0.03, 0.03, 0.38), mat=m_yellow, parent=root, col=col)
    elif prop_id == "mini_violin":
        add_part("sphere", f"{p}_body1", (0, 0, 0.15), (0.20, 0.07, 0.22), mat=m_wood, parent=root, col=col)
        add_part("sphere", f"{p}_body2", (0, 0, 0.27), (0.16, 0.07, 0.16), mat=m_wood, parent=root, col=col)
        add_part("cube", f"{p}_neck", (0, 0, 0.42), (0.04, 0.04, 0.20), mat=m_brown, parent=root, col=col)
        add_part("cylinder", f"{p}_bow", (0.10, -0.05, 0.24), (0.015, 0.015, 0.40), rot=(0, 0.3, 0), mat=m_gold, parent=root, col=col)
    elif prop_id == "watermelon_slice":
        add_part("cone", f"{p}_slice", (0, 0, 0.15), (0.34, 0.10, 0.28), mat=m_red, parent=root, col=col)
        add_part("cube", f"{p}_rind", (0, 0, 0.02), (0.36, 0.11, 0.05), mat=m_green, parent=root, col=col)
    elif prop_id == "rainbow_xylophone":
        mats = [m_red, m_orange, m_yellow, m_green, m_blue, m_purple]
        add_part("cube", f"{p}_base", (0, 0, 0.05), (0.46, 0.24, 0.05), mat=m_wood, parent=root, col=col)
        for bi, bm in enumerate(mats):
            bx = -0.175 + bi * 0.07
            add_part("cube", f"{p}_bar_{bi}", (bx, 0, 0.09), (0.05, 0.22 - bi * 0.015, 0.025), mat=bm, parent=root, col=col)
    elif prop_id == "yoyo_toy":
        add_part("cylinder", f"{p}_disc1", (-0.04, 0, 0.14), (0.22, 0.22, 0.05), rot=(0, math.pi / 2, 0), mat=m_yellow, parent=root, col=col)
        add_part("cylinder", f"{p}_disc2", (0.04, 0, 0.14), (0.22, 0.22, 0.05), rot=(0, math.pi / 2, 0), mat=m_blue, parent=root, col=col)
        add_part("cylinder", f"{p}_string", (0, 0, 0.30), (0.012, 0.012, 0.32), mat=m_white, parent=root, col=col)
    elif prop_id == "zebra_toy":
        add_part("sphere", f"{p}_body", (0, 0.04, 0.14), (0.22, 0.32, 0.20), mat=m_white, parent=root, col=col)
        add_part("torus", f"{p}_stripe1", (0, 0.04, 0.14), (0.30, 0.30, 0.26), rot=(math.pi / 2, 0, 0), mat=m_black, parent=root, col=col)
        add_part("cylinder", f"{p}_neck", (0, -0.10, 0.24), (0.09, 0.09, 0.18), rot=(0.4, 0, 0), mat=m_white, parent=root, col=col)
        add_part("sphere", f"{p}_head", (0, -0.17, 0.32), (0.14, 0.20, 0.14), mat=m_white, parent=root, col=col)

    return root


def build_finale_confetti_and_letters(col) -> list[dict]:
    """Build colorful falling 3D A-Z letters and confetti pieces for Scene 27 Finale."""
    rng = random.Random(27)
    palette = [
        (0.95, 0.25, 0.32, 1.0),
        (0.25, 0.85, 0.45, 1.0),
        (0.22, 0.68, 0.98, 1.0),
        (0.98, 0.82, 0.16, 1.0),
        (0.75, 0.35, 0.95, 1.0),
    ]
    mats = [make_prop_mat(f"fin_mat_{i}", c, 0.25, emission=0.25) for i, c in enumerate(palette)]
    items = []
    for i in range(26):
        ch = chr(ord("A") + i)
        bpy.ops.object.text_add(location=(0, 0, 0))
        obj = bpy.context.active_object
        obj.name = f"finale_letter_{ch}"
        obj.data.body = ch
        obj.data.extrude = 0.05
        obj.data.align_x = "CENTER"
        obj.rotation_euler = (math.pi / 2, 0, 0)
        obj.data.materials.append(mats[i % len(mats)])
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.scale = (0.0, 0.0, 0.0)
        items.append(
            {
                "obj": obj,
                "x0": rng.uniform(-3.6, 3.6),
                "y0": rng.uniform(-1.5, 1.6),
                "z0": rng.uniform(3.2, 6.4),
                "speed": rng.uniform(0.35, 0.70),
                "spin": rng.uniform(-2.0, 2.0),
                "base_scale": 0.42,
            }
        )
    for i in range(24):
        obj = add_part("cube", f"finale_confetti_{i}", (0, 0, 0), (0.0, 0.0, 0.0), mat=mats[i % len(mats)], col=col)
        items.append(
            {
                "obj": obj,
                "x0": rng.uniform(-3.8, 3.8),
                "y0": rng.uniform(-1.8, 1.8),
                "z0": rng.uniform(3.0, 6.0),
                "speed": rng.uniform(0.45, 0.85),
                "spin": rng.uniform(-4.0, 4.0),
                "base_scale": 0.09,
            }
        )
    return items
