"""Hand-tinted meadow and tiny wildflowers, designed for the grassland vista."""
from math import sin, cos, tau, sqrt
from random import Random

import bpy
import numpy as np


def _rgb(hex_color):
    return tuple((v / 255) ** 2.2 for v in bytes.fromhex(hex_color))


# Cloud shadows run across the field in bands, with honey light in the gaps.
_ROWS = (
    "e9d698 eed588 e9d68c e7cb79 eebf60 ffdb69 f8d15f e5d17b e5d391 e0d587 f5e6ae",
    "cac582 c9c786 c8be75 d4c376 e5c36b f4d261 e5c966 a8a95d 8d9959 b1b674 e0d79b",
    "a9aa73 9caa61 b0b160 c8bb60 dad166 e8d862 bdb756 465e41 526747 586946 a0ac6e",
    "829960 8f9951 9b9b46 b1a753 c6bc53 dcd363 d3c758 b7b650 9b9c52 b7b568 c6ca76",
    "6f865a 717e4c 8e9649 a6a553 a6ad4e 9a9e40 6c813a 8d9a47 a4b456 b4b660 bcc677",
    "5c7157 546645 697943 7d8b3c 899545 8c9a42 7a8b36 9da847 a4ae53 7c923e a5b866",
    "536950 405745 486145 536736 475c36 4b6836 6c833e 909d49 869442 3b552a 8c9d59",
    "496958 36533a 37482f 344e30 334d28 3b5933 456a40 516c3b 98ab59 6c8745 889859",
    "4c6755 354735 314432 36442b 2f442a 435b39 364c32 3f5b33 90a951 78864a 8c9b60",
)
_TONES = [[_rgb(c) for c in row.split()] for row in _ROWS]


def grass_color(x, y, z):
    """Return a linear RGB wash, shared by turf and blades."""
    depth = max(.1, 10 + y + .13 * (1.6 - z))
    u = .5 + 1.0084*x/depth
    v = .5 + (1.6-z-.13*(10+y))/(.5625*depth)
    u += .023*sin(4*y+2*x) + .014*cos(8*x+3*y)
    v += .013*sin(5*x+y) + .009*sin(x*12-y*5)
    a = min(9.999, max(0., u*10))
    b = min(7.999, max(0., (v-.50)*16))
    i, j = int(a), int(b)
    t, q = a-i, b-j
    low, high = _TONES[j], _TONES[j+1]
    value = 1 + .081*sin(9*x+8*y) + .064*cos(22*x-14*y) + .049*cos(33*x+42*y)
    return tuple(value*((1-q)*((1-t)*low[i][k]+t*low[i+1][k])
                       + q*((1-t)*high[i][k]+t*high[i+1][k])) for k in range(3))


def _object(name, verts, faces, colors):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new(name="Gouache", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", np.asarray(colors, dtype=np.float32).ravel())
    material = bpy.data.materials.new(name)
    material.diffuse_color = colors[0]
    tree = material.node_tree
    tree.nodes.clear()
    pigment = tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = attr.name
    emission = tree.nodes.new("ShaderNodeEmission")
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    pigment.location = (-440, 0)
    emission.location = (-200, 0)
    tree.links.new(pigment.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs[0], output.inputs["Surface"])
    mesh.materials.append(material)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)


def build(ground):
    rng = Random(9001)
    rand = rng.uniform
    verts, faces, colors = [], [], []

    def point(x, y, z, color, gain):
        verts.append((x,y,z))
        colors.append((gain*color[0], gain*color[1], gain*color[2], 1.))

    for _ in range(8400):
        y = rand(-7.65, 3.3)
        x = rand(-.57, .57)*(10+y)
        z = ground(x,y)
        h = rand(.115,.255) * (1+.16*cos(7*x+y)+.095*sin(12*y))
        tone = grass_color(x, y, z+.087)
        light = rand(.79,1.23)
        for i in range(9):
            px, py = x+rand(-.088,.088), y+rand(-.075,.075)
            base = z-.035
            tilt = rand(-.038,.102)
            reach = rand(-.073,.073)
            height = h*rand(.57,1.19)
            w = rand(.009,.027)
            shade = rand(.78,1.17)*light
            top = shade*rand(1.13,1.75)
            j = len(verts)
            point(px-w,py,base,tone,shade*.60)
            point(px+w,py,base,tone,shade*.60)
            point(px+tilt*.53+w*.57,py+reach*.6,base+.68*height,tone,shade)
            point(px+tilt,py+reach,base+height,tone,top)
            point(px+tilt*.53-w*.57,py+reach*.6,base+.68*height,tone,shade)
            faces.extend(((j,j+1,j+2,j+4),(j+2,j+3,j+4)))
    _object("Meadow | brush grass", verts, faces, colors)
    verts, faces, colors = [], [], []
    palette = [_rgb(c) for c in "fffceb fffadc fffef6 fff5d9 ffe17c fffbea f1934d f58972 f5b8ac ecb8cb d8caea".split()]
    pollen = _rgb("ffb042")

    for _ in range(201):
        y = rand(-7.1,-2.1)
        u = rand(.07,.98)
        if rng.random() > (.23 if u < .31 else .65 if u > .78 else 1):
            continue
        x = (u-.50)*(10+y)
        pigment = rng.choice(palette)
        for _ in range(rng.randint(2,8)):
            px, py = rng.gauss(x,.15), rng.gauss(y,.15)
            base = ground(px,py)
            h = rand(.155,.305)
            z = base+h
            r = rand(.009,.025)
            color = pigment if rng.random() < .58 else rng.choice(palette)
            tone = grass_color(px,py,z)
            j = len(verts)
            point(px-.052,py,base,tone,.68)
            point(px-.046,py,base,tone,.68)
            point(px,py,z,tone,1.72)
            faces.append((j,j+1,j+2))
            alpha = rand(0,tau)
            rise = rand(.15,.87)
            back = sqrt(1-rise*rise)
            petals = rng.randint(4,6)
            j = len(verts)
            for i in range(petals):
                a = alpha + tau*i/petals
                k = len(verts)
                length = r*rand(.8,1.16)
                for t, turn in ((.15,0),(.85,-.49),(1.,.08),(.83,.52)):
                    dx,dy = t*length*cos(a+turn), t*length*sin(a+turn)
                    point(px+dx,py+back*dy,z+rise*dy+t*r*.26,color,.81+.23*t)
                faces.append((k,k+1,k+2,k+3))
                point(px+.29*r*cos(a),py+.29*r*back*sin(a)-.001,
                      z+.29*r*rise*sin(a)+.003,pollen,1.)
            faces.append(tuple(j+4+i*5 for i in range(petals)))
    _object("Meadow | wildflowers", verts, faces, colors)

