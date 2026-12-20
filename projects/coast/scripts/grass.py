"""Marram grass on the dunes, with a travelling breeze and soft backlighting."""

from math import cos, sin, tau
from random import Random

import bpy
import numpy as np


def _material():
    mat = bpy.data.materials.new("Marram • sun through the leaves")
    mat.diffuse_color = (0.32, 0.36, 0.085, 1)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    pigment = nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Pigment"
    pigment.location = (-520, 80)
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.43
    for index, name in enumerate(("Diffuse", "Translucent"), 1):
        bsdf = nodes.new("ShaderNodeBsdf" + name)
        bsdf.location = (-250, 450 - index * 230)
        links.new(pigment.outputs["Color"], bsdf.inputs["Color"])
        links.new(bsdf.outputs[0], mix.inputs[index])
    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (230, 0)
    links.new(mix.outputs[0], output.inputs["Surface"])
    return mat


def build(ground):
    rng = Random(6324)
    rand = rng.uniform
    vertices, colors, faces, wind = [], [], [], []
    palette = [
        (0.12, 0.19, 0.032), (0.26, 0.31, 0.065),
        (0.38, 0.39, 0.09), (0.53, 0.42, 0.14),
        (0.20, 0.27, 0.078), (0.64, 0.50, 0.21),
    ]

    def shoot(cx, cy, scale, seed):
        angle = rand(0, tau)
        dx, dy = cos(angle), sin(angle)
        radius = rand(0, 0.17) * scale
        x, y = cx + radius * dx, cy + radius * dy
        z = ground(x, y) - 0.045
        if seed:
            height = scale * rand(1.02, 1.38)
            reach = height * rand(0.05, 0.38)
            width = rand(0.002, 0.003)
            tint = (0.57, 0.46, 0.15)
        else:
            height = scale * rand(0.48, 1.05)
            reach = scale * rand(0.12, 0.61) + radius
            width = rand(0.0045, 0.011)
            tint = rng.choice(palette)
        phase = 1.55 * x + 0.8 * y + rand(-0.38, 0.38)
        amplitude = height * rand(0.059, 0.13)
        twist = rand(-2.8, 2.8)
        lean = rand(0.055, 0.22) * height

        def center(t):
            return (x + (dx * reach + lean) * t ** 2,
                    y + dy * reach * t ** 2,
                    z + height * t - reach * (0.06 if seed else 0.42) * t ** 3)

        def point(px, py, pz, color, t):
            vertices.append((px, py, pz))
            colors.append((*color, 1.0))
            wind.append((amplitude * t * t, phase))

        for i in range(10):
            t = i / 9
            px, py, pz = center(t)
            w = width * (1 if seed else 1 - 0.99 * t ** 2.25)
            a = t * twist + (0 if seed else angle + 1.57)
            color = tuple(c * (0.23 + 0.96 * t) for c in tint)
            j = len(vertices)
            for side in (-w, w):
                point(px + side * cos(a), py + side * sin(a), pz, color, t)
            if i:
                faces.append((j - 2, j - 1, j + 1, j))

        if seed:
            # Overlapping, tapered spikelets with fine golden awns.
            for k in range(32):
                t = 0.87 + k * 0.004
                a = k * 2.4
                r = rand(0.009, 0.022) * sin((k + 4) / 38 * 3.14)
                length = rand(0.023, 0.067)
                hue = rand(0.65, 1.0)
                straw = (hue, hue * 0.72, hue * 0.32)
                j = len(vertices)
                for s, w in ((0, 0), (0.31, -0.004), (1, 0), (0.31, 0.004)):
                    u = t + s * length / height
                    ax, ay, az = center(u)
                    point(ax + s * r * cos(a) - w * sin(a),
                          ay + s * r * sin(a) + w * cos(a), az, straw, u)
                faces.extend(((j, j + 1, j + 3), (j + 1, j + 2, j + 3)))

    for side in (-1, 1):
        for row in range(8):
            y = -7.14 + row * 0.5
            inner = (0.82 if side < 0 else 1.12) + 0.20 * row
            for col in range(4):
                if col == 0 and row in (1, 5, 7):
                    continue
                cx = side * (inner + 0.44 * col + rand(-0.18, 0.18))
                cy = y + rand(-0.21, 0.21)
                scale = rand(0.72, 1.13) * (0.74 if col == 0 else 1)
                if row > 4:
                    scale *= 1 - (row - 4) * 0.12
                for n in range(rng.randint(62, 100)):
                    shoot(cx, cy, scale, n < 4)

    mesh = bpy.data.meshes.new("Marram • blades and spikelets")
    mesh.from_pydata(vertices, [], faces)
    attr = mesh.color_attributes.new(name="Pigment", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", np.asarray(colors, dtype="f").ravel())
    mesh.materials.append(_material())
    mesh.update()
    obj = bpy.data.objects.new("Dune grasses • travelling breeze", mesh)
    bpy.context.collection.objects.link(obj)
    obj.shape_key_add(name="Basis")
    # Quadrature blend keeps the tips moving across the dunes in a seamless loop.
    amp, phase = np.asarray(wind, dtype="f").T
    for index, wave in enumerate(("sin", "cos")):
        key = obj.shape_key_add(name="Breeze " + wave)
        key.slider_min = -1.0
        coords = np.asarray(vertices, dtype="f")
        coords[:, 0] += amp * np.cos(phase + index * tau / 4)
        coords[:, 1] += amp * 0.38 * np.sin(phase + index * tau / 4)
        key.data.foreach_set("co", coords.ravel())
        driver = key.driver_add("value").driver
        driver.expression = f"0.72*{wave}((frame-1)*{tau/96}) + 0.27*{wave}((frame-1)*{tau/38.4})"
    return obj
