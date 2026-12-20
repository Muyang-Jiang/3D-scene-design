"""Linked three-dimensional Miscanthus clumps for the island, in three detail levels."""

from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector


def _pigment():
    material = bpy.data.materials.new("Silvergrass • pearl and sage")
    material.diffuse_color = (.49, .53, .19, 1)
    graph = material.node_tree
    graph.nodes.clear()
    color = graph.nodes.new('ShaderNodeVertexColor')
    color.layer_name = "Silvergrass color"
    color.location = (-520, 80)
    mix = graph.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .52
    for idx, kind in enumerate(('Diffuse', 'Translucent'), 1):
        shader = graph.nodes.new('ShaderNodeBsdf' + kind)
        shader.location = (-260, 400-idx*230)
        graph.links.new(color.outputs[0], shader.inputs[0])
        graph.links.new(shader.outputs[0], mix.inputs[idx])
    output = graph.nodes.new('ShaderNodeOutputMaterial')
    output.location = (210, 0)
    graph.links.new(mix.outputs[0], output.inputs[0])
    return material


def _clump(rng, material, level):
    rand = rng.uniform
    verts, faces, pigments = [], [], []
    up = Vector((0, 0, 1))
    pearl = Vector((1, .95, .81))
    lilac = Vector((.65, .56, .67))
    dark = Vector((.045, .092, .023))
    honey = Vector((.62, .46, .134))
    wind = Vector((1, 0, 0))

    def radial(a):
        return Vector((cos(a), sin(a), 0))

    def blade(start, mid, end, axis, radius, root, tip, steps, roll=0):
        # Quadratic, narrowing ribbons. Each clump spreads in all directions.
        for i in range(steps + 1):
            t = i/steps
            center = start.lerp(mid,t).lerp(mid.lerp(end,t),t)
            tint = root.lerp(tip,t)
            k = len(verts)
            if i == steps:
                verts.append(tuple(center))
                pigments.append((*tint, 1))
                faces.append((k-2, k-1, k))
            else:
                side = axis*cos(roll*t) + up*sin(roll*t)
                w = radius*(1-.63*t*t)
                verts.extend([tuple(center-side*w), tuple(center+side*w)])
                pigments.extend([(*tint, 1)]*2)
                if i:
                    faces.append((k-2, k-1, k+1, k))

    for _ in range((18, 32, 53)[level]):
        direction = radial(rand(0, tau))
        root = direction*rand(.02,.27) - up*.13
        height = rand(.72,1.46)
        reach = direction*rand(.21,.81) + wind*.19
        mid = root + up*height + reach*.26
        end = root + reach + up*rand(.25,height*.83)
        shade = Vector((.16,.31,.035)).lerp(honey, rand(0,.65))
        blade(root,mid,end,direction.cross(up),rand(.014,.038),dark,shade,
              (3,5,8)[level],rand(-1.55,1.55))

    for plant in range((3, 5, 7)[level]):
        angle = plant*2.39996 + rand(-.32,.32)
        outward = radial(angle)
        root = outward*rand(.04,.22) - up*.14
        h = rand(1.42, 1.96)
        shoulder = root + up*h + outward*rand(.14,.55) + wind*rand(.17,.43)
        shoulder.z -= .12*abs(shoulder.x)
        control = root + up*h*.67
        rings = (3,4,7)[level]
        for j in range(rings+1):
            t = j/rings
            point = root.lerp(control,t).lerp(control.lerp(shoulder,t),t)
            tint = dark.lerp(honey,t)
            k = len(verts)
            for side in range(3):
                verts.append(tuple(point + radial(side*tau/3)*(.012-.005*t)))
                pigments.append((*tint, 1))
                if j:
                    a, b = k+side, k+(side+1)%3
                    faces.append((a-3,b-3,b,a))

        # The central rachis bows downwind. Radial silky branches spiral around it.
        axis = (wind*rand(.45,.96)+outward*.28+up).normalized()
        length = rand(.51,.81)
        bend = shoulder + axis*length*.54
        end = shoulder + (axis+wind*.24-up*.16)*length
        across = axis.cross(up).normalized()
        front = axis.cross(across).normalized()
        tint = lilac.lerp(pearl,rand(.04,.56))
        for side in (front,across):
            blade(shoulder,bend,end,side,.042,tint,pearl,4)
        count = (12, 23, 52)[level]
        for j in range(count):
            t = j/count*.91
            point = shoulder.lerp(bend,t).lerp(bend.lerp(end,t),t)
            a = 2.39996*j
            out = across*cos(a)+front*sin(a)
            edge = front*cos(a)-across*sin(a)
            direction = (end-bend).lerp(bend-shoulder,1-t).normalized()
            spread = out*rand(.068,.135)*(1-.57*t)
            reach = direction*min(length*(1-t),rand(.105,.228))
            mid = point+spread*.32+reach*.78
            w = (.038,.024,.015)[level]*rand(.65,1.22)*(1-.38*t)
            blade(point,mid,point+spread+reach,edge,w,tint.lerp(pearl,t),pearl,
                  (2,3,4)[level])
    mesh = bpy.data.meshes.new("Miscanthus • " + ("field","shore","foreground")[level])
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    attr = mesh.color_attributes.new(name="Silvergrass color", type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set("color", [v for col in pigments for v in col])
    mesh.materials.append(material)
    return mesh


def build(ground, inland):
    rng = Random(71935)
    rand = rng.uniform
    material = _pigment()
    variants = [[_clump(rng,material,level) for _ in range(5)] for level in range(3)]
    placed = []

    def put(x,y,level,scale):
        if inland(x,y) <= 4.8 or (y >= -24 and abs(x-1.4*sin(y*.55)) < 1.3+.52*scale):
            return
        obj = bpy.data.objects.new("Silvergrass",rng.choice(variants[level]))
        obj.location = x,y,ground(x,y)
        obj.rotation_euler.z = rand(-.82,.82)
        obj.scale = (scale,scale,scale*rand(.95,1.04))
        bpy.context.collection.objects.link(obj)
        placed.append(obj)

    for x,y in [(-4.3,-5.6),(-3.27,-5.8),(-2.6,-5.73),(-3.7,-6.44),
                (-3.17,-6.81),(-2.72,-6.42),(-3.64,-7),(-4.5,-7.45),
                (-2.4,-7.55),(4.2,-6.33),(3.6,-6.1)]:
        put(x,y,2,rand(.86,1.18) if x<0 else .69)
    for _ in range(42):
        x,y = rand(-19,19), rand(-13.3,-5)
        for _ in range(5):
            px,py = x+rand(-1,1),y+rand(-.72,.72)
            if abs(px)<4.1 and py< -7:
                continue
            put(px,py,1,rand(.52,.82))
    for _ in range(97):
        x,y = rand(-37.5,37.5),rand(-55,-5)
        for _ in range(5):
            px, py = x+rand(-1.5,1.5),y+rand(-1.5,1.5)
            if abs(px)<5 and -15<py< -6:
                continue
            put(px,py,0,rand(.47,.79))
    return placed
