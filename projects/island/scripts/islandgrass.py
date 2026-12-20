"""Linked, slope-following patches of real grass and tiny coastal wildflowers."""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Quaternion, Vector


def _foliage():
    mat = bpy.data.materials.new("Meadow | two-sided foliage")
    mat.diffuse_color = (.28, .48, .064, 1)
    tree = mat.node_tree
    tree.nodes.clear()
    colors = tree.nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Leaf color"
    colors.location = (-540, 90)
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .32
    for i, name in enumerate(("Diffuse", "Translucent"), 1):
        bsdf = tree.nodes.new("ShaderNodeBsdf" + name)
        bsdf.location = (-270, 430 - i * 225)
        tree.links.new(colors.outputs["Color"], bsdf.inputs["Color"])
        tree.links.new(bsdf.outputs[0], mix.inputs[i])
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (230, 0)
    tree.links.new(mix.outputs[0], output.inputs["Surface"])
    return mat


def _patch(rng, mat, level, step, variant):
    rand = rng.uniform
    verts, colors, faces = [], [], []

    def point(x, y, z, color, value=1.):
        verts.append((x, y, z))
        colors.append((color[0]*value, color[1]*value, color[2]*value, 1.))

    greens = ((.094, .228, .024), (.21, .35, .042), (.35, .48, .053),
              (.38, .44, .069), (.29, .42, .081), (.12, .29, .052))
    petals = ((1, .94, .75), (1, .64, .035), (1, .94, .92),
              (.94, .23, .13), (.84, .46, .75), (.98, .41, .08))
    # Root clusters rather than isolated blades, tapered to let ground show through.
    for _ in range((21, 31, 35)[level]):
        x, y = rand(-.57,.57)*step, rand(-.57,.57)*step
        color = rng.choice(greens)
        size = rand(.65, 1.12)
        for _ in range(7):
            a = rand(0, tau)
            dx, dy = cos(a), sin(a)
            r = rand(.012, .13)
            px, py = x + r*dx, y + r*dy
            z = (-.064, -.085, -.12)[level]
            h = size*rand(.26,.51) - z
            tilt = h*rand(.17,.64)
            w = rand(.013,.032)*(1+.42*level)
            wx, wy = w*dy, -w*dx
            v = rand(.8,1.16)
            j = len(verts)
            point(px-wx, py-wy, z, color, .34*v)
            point(px+wx, py+wy, z, color, .34*v)
            if level == 0:
                qx, qy = px+.29*tilt*dx, py+.29*tilt*dy
                point(qx+wx*.7, qy+wy*.7, z+.62*h, color, .94*v)
                point(qx-wx*.7, qy-wy*.7, z+.62*h, color, .94*v)
                faces.append((j,j+1,j+2,j+3))
                j += 2
            point(px+tilt*dx, py+tilt*dy, z+h, color, 1.43*v)
            faces.append((j,j+1,j+2))

    for i in range(rng.randint(0, (12, 9, 6)[level])):
        x, y = rand(-.42,.42)*step, rand(-.42,.42)*step
        z = rand(.31, .53)
        r = rand(.031, .063)
        color = petals[variant % len(petals)] if i % 3 else rng.choice(petals)
        j = len(verts)
        for h in (-.12,z):
            for side in (-.004,.004):
                point(x+side+.15*(h-z), y, h, greens[1])
        faces.append((j,j+1,j+3,j+2))
        # Each bloom has its own tilt. Cups of five petals around a saffron disc.
        tx, ty = rand(-.58,.58), rand(-.52,.52)
        start = rand(0,tau)
        centers = []
        for p in range(5):
            a = start+tau*p/5
            j = len(verts)
            for d, turn in ((.11,0), (.79,-.56), (1.,-.18), (.94,.46)):
                dx, dy = d*r*cos(a+turn), d*r*sin(a+turn)
                point(x+dx,y+dy,z+dx*tx+dy*ty+d*r*.38,color,.68+.52*d)
            faces.append((j,j+1,j+2,j+3))
            centers.append(len(verts))
            dx, dy = .34*r*cos(a), .34*r*sin(a)
            point(x+dx, y+dy, z+tx*dx+ty*dy+.17*r, (1., .48, .02))
        faces.append(tuple(centers))

    mesh = bpy.data.meshes.new(f"Coastal tuft {level}.{variant:02}")
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new(name="Leaf color", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", [c for color in colors for c in color])
    mesh.materials.append(mat)
    mesh.update()
    return mesh


def build(ground, inland):
    rng = Random(4571)
    rand = rng.uniform
    mat = _foliage()
    zones = ((9, -12, -3, .65), (19, -17, -3, .91), (41, -59, 1, 1.46))
    for level, (width, back, front, step) in enumerate(zones):
        meshes = [_patch(rng, mat, level, step, i) for i in range(18)]
        group = bpy.data.collections.new(("Flowering verge", "Dune meadow", "Island pasture")[level])
        bpy.context.collection.children.link(group)
        for row in range(round((front-back)/step)):
            for col in range(round(2*width/step)):
                x = -width + step*(col+rand(.37,.63))
                y = back + step*(row+rand(.37,.63))
                if level and abs(x)<zones[level-1][0] and zones[level-1][1]<y<zones[level-1][2]:
                    continue
                edge = inland(x,y)-4.3
                if y > -24:
                    edge = min(edge, abs(x-1.4*sin(.55*y))-.8)
                if edge < .08*step:
                    continue
                scale = min(1., .45+edge/step)
                fade = min(1., .17+edge/(1.46*step))
                height = (.89+.17*sin(x*2+y)+.13*cos(3*y-.4*x))*fade
                # Align the local root plane with the terrain normal.
                d = step*.42
                dx = (ground(x+d,y)-ground(x-d,y))/(2*d)
                dy = (ground(x,y+d)-ground(x,y-d))/(2*d)
                ob = bpy.data.objects.new("Meadow", rng.choice(meshes))
                group.objects.link(ob)
                ob.location = (x,y,ground(x,y))
                yaw = Quaternion((0,0,1), rng.randrange(4)*tau/4)
                ob.rotation_mode = 'QUATERNION'
                normal = Vector((-dx,-dy,1)).normalized()
                ob.rotation_quaternion = Vector((0,0,1)).rotation_difference(normal) @ yaw
                ob.scale = (scale,scale,height)
