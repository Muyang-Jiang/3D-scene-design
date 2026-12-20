"""Linked, slope-following patches of real grass and tiny coastal wildflowers."""
from math import cos, sin, tau, exp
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
              (.99, .24, .24), (.84, .46, .75), (.98, .41, .08))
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

    for i in range(rng.randint(0, (16, 15, 9)[level])):
        x, y = rand(-.42,.42)*step, rand(-.42,.42)*step
        z = rand(.31, .53)
        r = rand(.041, .084)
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


def _clump(rng, material, level, variant):
    rand = rng.uniform
    verts, faces, pigments = [], [], []
    up = Vector((0, 0, 1))
    pearl = Vector((1, .95, .81))
    lilac = Vector((.82, .75, .89))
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

    # Thin entire flowering stems, leaving all leaves and the layout RNG unchanged.
    stems = (3, 5, 7)[level]
    remove = (int(variant < 3), 1 + int(variant == 0), 1 + int(variant < 3))[level]
    omitted = Random(371 + 5*level + variant).sample(range(stems), remove)
    for plant in range(stems):
        start_vertex, start_face = len(verts), len(faces)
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
        length = rand(.58,.93)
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
            spread = out*rand(.078,.15)*(1-.57*t)
            reach = direction*min(length*(1-t),rand(.105,.228))
            mid = point+spread*.32+reach*.78
            w = (.038,.024,.015)[level]*rand(.65,1.22)*(1-.38*t)
            blade(point,mid,point+spread+reach,edge,w,tint.lerp(pearl,t),pearl,
                  (2,3,4)[level])
        if plant in omitted:
            del verts[start_vertex:], pigments[start_vertex:], faces[start_face:]
    mesh = bpy.data.meshes.new("Miscanthus • " + ("field","shore","foreground")[level])
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    attr = mesh.color_attributes.new(name="Silvergrass color", type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set("color", [v for col in pigments for v in col])
    mesh.materials.append(material)
    return mesh


def build(ground,shore,margin):
    rng=Random(165)
    rand=rng.uniform
    group=bpy.context.collection
    leaves=_foliage()
    pearl=_pigment()
    heads=[[_clump(rng,pearl,l,i) for i in range(5)] for l in range(3)]
    steps=(.74,1.03,1.45)
    tufts=[[_patch(rng,leaves,l,step,i) for i in range(12)] for l,step in enumerate(steps)]

    def plant(label,mesh,x,y,scale,h,yaw):
        obj=bpy.data.objects.new(label,mesh)
        group.objects.link(obj)
        obj.location=(x,y,ground(x,y))
        normal=Vector((ground(x-.3,y)-ground(x+.3,y),ground(x,y-.3)-ground(x,y+.3),.6)).normalized()
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=Vector((0,0,1)).rotation_difference(normal) @ Quaternion((0,0,1),yaw)
        obj.scale=(scale,scale,h)

    # Patches are distributed along the entire strip, independent of view.
    for level,step in enumerate(steps):
        for i in range(round(100/step)):
            x0=-50+(i+.5)*step
            for j in range(round(20/step)):
                x=x0+rand(-.16,.16)*step
                y=-27+(j+rand(.34,.66))*step
                band=max(abs(x)*.42,-y-6)
                if level != (0 if band<10 else 1 if band<16 else 2):
                    continue
                edge=margin(x,y)
                if edge<.04:
                    continue
                fade=min(1,.26+edge/1.14)
                size=min(1.04,.55+edge/step)
                plant('Flower meadow',rng.choice(tufts[level]),x,y,size,
                      fade*rand(.79,1.18),rand(0,tau))
    def plume(x,y,level,scale):
        if margin(x,y)>.38:
            plant('Silver plumes',rng.choice(heads[level]),x,y,scale,scale*rand(.88,1.14),rand(-.84,.84))
    for i in range(112):
        x=rand(-48,48)
        y=shore(x)-rand(9.3,21)
        if abs(x)<3.5 and y < -12: continue
        for _ in range(rng.randint(3,7)):
            plume(x+rand(-1.5,1.5),y+rand(-1,1),int(abs(x)<25),rand(.52,.88))
    for x,y in [(-4,-12),(-3,-11.3),(-3.4,-12.8),(-2.6,-12.55),
                (4.5,-11),(5.4,-11.6),(-6.1,-13.7)]:
        plume(x,y,2,rand(.89,1.12))
